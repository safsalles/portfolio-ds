-- 03 · Segmentação RFM com k-means (BigQuery ML).
-- Data de referência = dia seguinte ao fim da foto (2026-12-01).
-- Cliente = quem tem ao menos um item não cancelado.

CREATE OR REPLACE TABLE `${PROJECT}.thelook_ml.rfm_base` AS
SELECT
  user_id,
  DATE_DIFF(DATE '2026-12-01', MAX(DATE(created_at)), DAY)  AS recencia_dias,
  COUNT(DISTINCT order_id)                                  AS frequencia,
  ROUND(SUM(IF(status = 'Returned', 0, sale_price)), 2)     AS monetario
FROM `${PROJECT}.thelook_ml.order_items`
WHERE status != 'Cancelled'
GROUP BY user_id
HAVING monetario > 0;

-- O BigQuery ML não tem semente aleatória no k-means. Para o resultado ser o mesmo a cada
-- execução, as sementes iniciais são fixas (KMEANS_INIT_METHOD = 'CUSTOM').

-- Escolha do k: sementes = os k primeiros clientes numa ordem embaralhada de forma determinística.
-- Treina de 3 a 7 grupos e compara o índice Davies-Bouldin (menor = melhor).
-- (O sandbox do BigQuery não aceita INSERT/DML, por isso a tabela sai de um CREATE TABLE AS.)
CREATE OR REPLACE TABLE `${PROJECT}.thelook_ml.rfm_ordem` AS
SELECT user_id, ROW_NUMBER() OVER (ORDER BY FARM_FINGERPRINT(CAST(user_id AS STRING))) AS ordem
FROM `${PROJECT}.thelook_ml.rfm_base`;

FOR i IN (SELECT n FROM UNNEST(GENERATE_ARRAY(3, 7)) AS n) DO
  EXECUTE IMMEDIATE FORMAT("""
    CREATE OR REPLACE MODEL `${PROJECT}.thelook_ml.rfm_kmeans_k%d`
    OPTIONS (model_type = 'kmeans', num_clusters = %d, standardize_features = TRUE,
             kmeans_init_method = 'CUSTOM', kmeans_init_col = 'semente', max_iterations = 50)
    AS SELECT b.recencia_dias, b.frequencia, b.monetario, o.ordem <= %d AS semente
       FROM `${PROJECT}.thelook_ml.rfm_base` b JOIN `${PROJECT}.thelook_ml.rfm_ordem` o USING (user_id)
  """, i.n, i.n, i.n);
END FOR;

CREATE OR REPLACE TABLE `${PROJECT}.thelook_ml.rfm_selecao_k` AS
SELECT 3 AS k, davies_bouldin_index, mean_squared_distance FROM ML.EVALUATE(MODEL `${PROJECT}.thelook_ml.rfm_kmeans_k3`)
UNION ALL SELECT 4, davies_bouldin_index, mean_squared_distance FROM ML.EVALUATE(MODEL `${PROJECT}.thelook_ml.rfm_kmeans_k4`)
UNION ALL SELECT 5, davies_bouldin_index, mean_squared_distance FROM ML.EVALUATE(MODEL `${PROJECT}.thelook_ml.rfm_kmeans_k5`)
UNION ALL SELECT 6, davies_bouldin_index, mean_squared_distance FROM ML.EVALUATE(MODEL `${PROJECT}.thelook_ml.rfm_kmeans_k6`)
UNION ALL SELECT 7, davies_bouldin_index, mean_squared_distance FROM ML.EVALUATE(MODEL `${PROJECT}.thelook_ml.rfm_kmeans_k7`);

-- Modelo final (k = 4, escolhido pela leitura de negócio; ver README).
-- Sementes: o primeiro cliente (menor user_id) de cada perfil de partida.
CREATE OR REPLACE MODEL `${PROJECT}.thelook_ml.rfm_kmeans`
OPTIONS (model_type = 'kmeans', num_clusters = 4, standardize_features = TRUE,
         kmeans_init_method = 'CUSTOM', kmeans_init_col = 'semente', max_iterations = 50)
AS
WITH perfil AS (
  SELECT *,
    CASE WHEN frequencia >= 2 AND monetario >= 300 THEN 1
         WHEN frequencia = 1 AND recencia_dias <= 365 THEN 2
         WHEN recencia_dias BETWEEN 700 AND 1400 THEN 3
         WHEN recencia_dias > 1800 THEN 4 END AS grupo
  FROM `${PROJECT}.thelook_ml.rfm_base`
),
sementes AS (SELECT MIN(user_id) AS user_id FROM perfil WHERE grupo IS NOT NULL GROUP BY grupo)
SELECT p.recencia_dias, p.frequencia, p.monetario, p.user_id IN (SELECT user_id FROM sementes) AS semente
FROM perfil p;

CREATE OR REPLACE TABLE `${PROJECT}.thelook_ml.rfm_clusters` AS
SELECT user_id, CENTROID_ID AS cluster, recencia_dias, frequencia, monetario
FROM ML.PREDICT(MODEL `${PROJECT}.thelook_ml.rfm_kmeans`,
                (SELECT * FROM `${PROJECT}.thelook_ml.rfm_base`));

-- Os números dos clusters mudam a cada treino; o nome do segmento sai do perfil médio.
CREATE OR REPLACE TABLE `${PROJECT}.thelook_ml.rfm_perfil` AS
WITH p AS (
  SELECT cluster, COUNT(*) AS clientes,
         ROUND(AVG(recencia_dias)) AS recencia_media, ROUND(AVG(frequencia), 2) AS frequencia_media,
         ROUND(AVG(monetario), 2) AS monetario_medio, ROUND(SUM(monetario)) AS receita_total
  FROM `${PROJECT}.thelook_ml.rfm_clusters` GROUP BY cluster
)
SELECT *,
  CASE WHEN frequencia_media >= 2 THEN 'Fiéis de alto valor'
       WHEN recencia_media <= 600  THEN 'Recentes de 1 compra'
       WHEN recencia_media <= 1500 THEN 'Em risco'
       ELSE 'Perdidos' END AS segmento
FROM p;

CREATE OR REPLACE TABLE `${PROJECT}.thelook_ml.rfm_segmentos` AS
SELECT c.user_id, f.segmento, c.recencia_dias, c.frequencia, c.monetario
FROM `${PROJECT}.thelook_ml.rfm_clusters` c
JOIN `${PROJECT}.thelook_ml.rfm_perfil` f USING (cluster);
