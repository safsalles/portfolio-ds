-- 04 · Base de treino para prever recompra em 90 dias.
-- Linha = (cliente, data de corte). Para cada corte olho só o passado (created_at < corte)
-- e o rótulo é "comprou de novo nos 90 dias seguintes".
-- Cortes trimestrais de 2023-01-01 a 2026-07-01 (rótulo completo) + 2026-12-01 (para pontuar hoje, sem rótulo).
-- Limitação: a base não guarda a data do cancelamento, então "compra" = item que NÃO está cancelado
-- hoje; um pedido cancelado depois do corte some do histórico daquele corte.

CREATE OR REPLACE TABLE `${PROJECT}.thelook_ml.recompra_features` AS
WITH cortes AS (
  SELECT c AS corte FROM UNNEST(GENERATE_DATE_ARRAY('2023-01-01', '2026-07-01', INTERVAL 3 MONTH)) c
  UNION ALL SELECT DATE '2026-12-01'
),
itens AS (
  SELECT oi.user_id, oi.order_id, DATE(oi.created_at) AS dia, oi.sale_price,
         oi.status, DATE(oi.returned_at) AS dia_devolucao, p.category
  FROM `${PROJECT}.thelook_ml.order_items` oi
  JOIN `${PROJECT}.thelook_ml.products` p ON p.id = oi.product_id
  WHERE oi.status != 'Cancelled'
),
hist AS (
  SELECT c.corte, i.user_id,
    DATE_DIFF(c.corte, MAX(i.dia), DAY)                                AS recencia_dias,
    COUNT(DISTINCT i.order_id)                                         AS frequencia,
    ROUND(SUM(i.sale_price), 2)                                        AS monetario,
    ROUND(SUM(i.sale_price) / COUNT(DISTINCT i.order_id), 2)           AS ticket_medio,
    ROUND(COUNT(*) / COUNT(DISTINCT i.order_id), 2)                    AS itens_por_pedido,
    COUNT(DISTINCT IF(i.dia >= DATE_SUB(c.corte, INTERVAL 90 DAY), i.order_id, NULL)) AS pedidos_ult_90d,
    COUNT(DISTINCT i.category)                                         AS categorias_distintas,
    SAFE_DIVIDE(COUNTIF(i.dia_devolucao < c.corte), COUNT(*))          AS taxa_devolucao
  FROM cortes c
  JOIN itens i ON i.dia < c.corte
  GROUP BY c.corte, i.user_id
),
futuro AS (
  SELECT c.corte, i.user_id, COUNT(DISTINCT i.order_id) AS pedidos_prox_90d
  FROM cortes c
  JOIN itens i ON i.dia >= c.corte AND i.dia < DATE_ADD(c.corte, INTERVAL 90 DAY)
  GROUP BY c.corte, i.user_id
)
SELECT
  h.corte, h.user_id,
  h.recencia_dias, h.frequencia, h.monetario, h.ticket_medio, h.itens_por_pedido,
  h.pedidos_ult_90d, h.categorias_distintas, h.taxa_devolucao,
  DATE_DIFF(h.corte, DATE(u.created_at), DAY) AS dias_desde_cadastro,
  u.age AS idade, u.gender AS genero, u.country AS pais, u.traffic_source AS origem_trafego,
  IF(DATE_ADD(h.corte, INTERVAL 90 DAY) > DATE '2026-12-01', NULL,
     IF(COALESCE(f.pedidos_prox_90d, 0) > 0, 1, 0)) AS recomprou_90d,
  IF(h.corte < DATE '2026-01-01', 'treino', IF(h.corte < DATE '2026-12-01', 'teste', 'pontuar')) AS conjunto
FROM hist h
JOIN `${PROJECT}.thelook_ml.users` u ON u.id = h.user_id
LEFT JOIN futuro f USING (corte, user_id);
