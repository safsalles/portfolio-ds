-- 05 · Modelos de recompra em 90 dias: regressão logística (base) x árvores com boosting.
-- Treino: cortes até 2025-10-01. Teste: cortes de 2026-01-01, 2026-04-01 e 2026-07-01
-- (todos posteriores ao treino; os rótulos do treino terminam antes de 2026-01-01).

CREATE OR REPLACE MODEL `${PROJECT}.thelook_ml.recompra_logit`
OPTIONS (model_type = 'logistic_reg', input_label_cols = ['recomprou_90d'],
         auto_class_weights = TRUE, max_iterations = 30)
AS SELECT * EXCEPT (corte, user_id, conjunto)
FROM `${PROJECT}.thelook_ml.recompra_features` WHERE conjunto = 'treino';

CREATE OR REPLACE MODEL `${PROJECT}.thelook_ml.recompra_xgb`
OPTIONS (model_type = 'boosted_tree_classifier', input_label_cols = ['recomprou_90d'],
         num_parallel_tree = 1, max_iterations = 60, max_tree_depth = 5, learn_rate = 0.1,
         early_stop = TRUE, data_split_method = 'NO_SPLIT')
AS SELECT * EXCEPT (corte, user_id, conjunto)
FROM `${PROJECT}.thelook_ml.recompra_features` WHERE conjunto = 'treino';

-- Métricas no teste (limiar 0,5 do BigQuery ML; o AUC não depende de limiar)
CREATE OR REPLACE TABLE `${PROJECT}.thelook_ml.recompra_metricas` AS
SELECT 'regressao_logistica' AS modelo, * FROM ML.EVALUATE(MODEL `${PROJECT}.thelook_ml.recompra_logit`,
  (SELECT * EXCEPT (corte, user_id, conjunto) FROM `${PROJECT}.thelook_ml.recompra_features` WHERE conjunto = 'teste'))
UNION ALL
SELECT 'boosted_tree', * FROM ML.EVALUATE(MODEL `${PROJECT}.thelook_ml.recompra_xgb`,
  (SELECT * EXCEPT (corte, user_id, conjunto) FROM `${PROJECT}.thelook_ml.recompra_features` WHERE conjunto = 'teste'));

-- Importância das variáveis
CREATE OR REPLACE TABLE `${PROJECT}.thelook_ml.recompra_importancia` AS
SELECT feature, ROUND(importance_gain, 2) AS ganho, ROUND(importance_weight, 2) AS peso
FROM ML.FEATURE_IMPORTANCE(MODEL `${PROJECT}.thelook_ml.recompra_xgb`)
ORDER BY importance_gain DESC;

-- Pontuação do conjunto de teste (para lift por decil)
CREATE OR REPLACE TABLE `${PROJECT}.thelook_ml.recompra_teste_pred` AS
SELECT user_id, corte, recomprou_90d,
       (SELECT p.prob FROM UNNEST(predicted_recomprou_90d_probs) p WHERE p.label = 1) AS prob
FROM ML.PREDICT(MODEL `${PROJECT}.thelook_ml.recompra_xgb`,
  (SELECT * FROM `${PROJECT}.thelook_ml.recompra_features` WHERE conjunto = 'teste'));

-- Lift por decil: quanto da recompra real cai nos 10% de clientes com maior probabilidade
CREATE OR REPLACE TABLE `${PROJECT}.thelook_ml.recompra_lift` AS
WITH d AS (
  SELECT recomprou_90d, NTILE(10) OVER (ORDER BY prob DESC, user_id, corte) AS decil FROM `${PROJECT}.thelook_ml.recompra_teste_pred`
),
t AS (SELECT AVG(recomprou_90d) AS base, SUM(recomprou_90d) AS total FROM d)
SELECT decil, COUNT(*) AS clientes, SUM(recomprou_90d) AS recompras,
       ROUND(AVG(recomprou_90d), 4) AS taxa,
       ROUND(AVG(recomprou_90d) / ANY_VALUE(t.base), 2) AS lift,
       ROUND(SUM(SUM(recomprou_90d)) OVER (ORDER BY decil) / ANY_VALUE(t.total), 4) AS captura_acumulada
FROM d, t GROUP BY decil ORDER BY decil;

-- Quem pontuar hoje: probabilidade de recompra nos próximos 90 dias
CREATE OR REPLACE TABLE `${PROJECT}.thelook_ml.recompra_scores` AS
SELECT f.user_id, s.segmento, f.recencia_dias, f.frequencia, f.monetario,
       (SELECT p.prob FROM UNNEST(predicted_recomprou_90d_probs) p WHERE p.label = 1) AS prob_recompra_90d
FROM ML.PREDICT(MODEL `${PROJECT}.thelook_ml.recompra_xgb`,
  (SELECT * FROM `${PROJECT}.thelook_ml.recompra_features` WHERE conjunto = 'pontuar')) f
LEFT JOIN `${PROJECT}.thelook_ml.rfm_segmentos` s USING (user_id);
