-- 06 · Previsão semanal de receita líquida por categoria (ARIMA_PLUS).
-- Séries: as 8 categorias de maior receita + o total, semanas de segunda a domingo, de 2023-01-02
-- até a última semana completa da foto (começa em 2026-11-23).
-- Validação: treina até 2026-08-24 e prevê as 13 semanas seguintes (2026-08-31 a 2026-11-23).

CREATE OR REPLACE TABLE `${PROJECT}.thelook_ml.serie_semanal` AS
WITH base AS (
  SELECT DATE_TRUNC(DATE(oi.created_at), WEEK(MONDAY)) AS semana, p.category AS categoria, oi.sale_price
  FROM `${PROJECT}.thelook_ml.order_items` oi
  JOIN `${PROJECT}.thelook_ml.products` p ON p.id = oi.product_id
  WHERE oi.status NOT IN ('Cancelled', 'Returned')
),
top AS (
  SELECT categoria FROM base GROUP BY categoria ORDER BY SUM(sale_price) DESC LIMIT 8
),
grade AS (
  SELECT s AS semana, c.categoria AS categoria
  FROM UNNEST(GENERATE_DATE_ARRAY('2023-01-02', '2026-11-23', INTERVAL 7 DAY)) s
  CROSS JOIN (SELECT categoria FROM top UNION ALL SELECT 'TOTAL') c
)
SELECT g.semana, g.categoria,
       ROUND(COALESCE(SUM(b.sale_price), 0), 2) AS receita
FROM grade g
LEFT JOIN base b ON b.semana = g.semana AND (g.categoria = 'TOTAL' OR b.categoria = g.categoria)
GROUP BY g.semana, g.categoria;

-- Validação
CREATE OR REPLACE MODEL `${PROJECT}.thelook_ml.previsao_validacao`
OPTIONS (model_type = 'ARIMA_PLUS', time_series_timestamp_col = 'semana', time_series_data_col = 'receita',
         time_series_id_col = 'categoria', data_frequency = 'WEEKLY', auto_arima = TRUE, horizon = 13)
AS SELECT semana, categoria, receita FROM `${PROJECT}.thelook_ml.serie_semanal` WHERE semana < DATE '2026-08-31';

-- Erro no período não visto pelo modelo: ARIMA_PLUS x ingênuo (média das últimas 4 semanas de treino)
CREATE OR REPLACE TABLE `${PROJECT}.thelook_ml.previsao_erro` AS
WITH prev AS (
  SELECT categoria, DATE(forecast_timestamp) AS semana, forecast_value AS previsto
  FROM ML.FORECAST(MODEL `${PROJECT}.thelook_ml.previsao_validacao`, STRUCT(13 AS horizon, 0.9 AS confidence_level))
),
ingenuo AS (
  SELECT categoria, AVG(receita) AS media4
  FROM (SELECT *, ROW_NUMBER() OVER (PARTITION BY categoria ORDER BY semana DESC) AS rn
        FROM `${PROJECT}.thelook_ml.serie_semanal` WHERE semana < DATE '2026-08-31')
  WHERE rn <= 4 GROUP BY categoria
)
SELECT s.categoria,
  ROUND(SUM(ABS(s.receita - p.previsto)) / SUM(s.receita), 4) AS wape_arima,
  ROUND(SUM(ABS(s.receita - i.media4)) / SUM(s.receita), 4)   AS wape_ingenuo,
  ROUND(SUM(s.receita), 0) AS receita_periodo
FROM `${PROJECT}.thelook_ml.serie_semanal` s
JOIN prev p ON p.categoria = s.categoria AND p.semana = s.semana
JOIN ingenuo i ON i.categoria = s.categoria
WHERE s.semana >= DATE '2026-08-31'
GROUP BY s.categoria;

-- Modelo final: treina com tudo e prevê as próximas 13 semanas (2026-11-30 a 2027-02-22)
CREATE OR REPLACE MODEL `${PROJECT}.thelook_ml.previsao_final`
OPTIONS (model_type = 'ARIMA_PLUS', time_series_timestamp_col = 'semana', time_series_data_col = 'receita',
         time_series_id_col = 'categoria', data_frequency = 'WEEKLY', auto_arima = TRUE, horizon = 13)
AS SELECT semana, categoria, receita FROM `${PROJECT}.thelook_ml.serie_semanal`;

CREATE OR REPLACE TABLE `${PROJECT}.thelook_ml.previsao_tableau` AS
SELECT semana, categoria, 'real' AS tipo, receita, CAST(NULL AS FLOAT64) AS limite_inf, CAST(NULL AS FLOAT64) AS limite_sup
FROM `${PROJECT}.thelook_ml.serie_semanal`
UNION ALL
SELECT DATE(forecast_timestamp), categoria, 'previsto', ROUND(forecast_value, 2),
       ROUND(prediction_interval_lower_bound, 2), ROUND(prediction_interval_upper_bound, 2)
FROM ML.FORECAST(MODEL `${PROJECT}.thelook_ml.previsao_final`, STRUCT(13 AS horizon, 0.9 AS confidence_level));
