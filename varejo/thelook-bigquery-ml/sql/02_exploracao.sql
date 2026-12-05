-- 02 · Exploração: três tabelas pequenas que alimentam o Tableau e o README.
-- Receita líquida = itens que não foram cancelados nem devolvidos.

-- Receita e pedidos por mês
CREATE OR REPLACE TABLE `${PROJECT}.thelook_ml.exp_receita_mensal` AS
SELECT
  DATE_TRUNC(DATE(created_at), MONTH)                         AS mes,
  COUNT(DISTINCT IF(status != 'Cancelled', order_id, NULL))   AS pedidos,
  COUNT(DISTINCT IF(status != 'Cancelled', user_id, NULL))    AS clientes_ativos,
  ROUND(SUM(IF(status NOT IN ('Cancelled','Returned'), sale_price, 0)), 2) AS receita_liquida,
  ROUND(SUM(IF(status = 'Returned', sale_price, 0)), 2)       AS receita_devolvida,
  ROUND(SUM(IF(status = 'Cancelled', sale_price, 0)), 2)      AS receita_cancelada
FROM `${PROJECT}.thelook_ml.order_items`
GROUP BY mes;

-- Funil de status dos itens
CREATE OR REPLACE TABLE `${PROJECT}.thelook_ml.exp_status_itens` AS
SELECT status, COUNT(*) AS itens,
       ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS pct
FROM `${PROJECT}.thelook_ml.order_items`
GROUP BY status;

-- Categorias: receita, margem e devolução
CREATE OR REPLACE TABLE `${PROJECT}.thelook_ml.exp_categorias` AS
SELECT
  p.department, p.category,
  COUNT(*)                                                         AS itens_vendidos,
  ROUND(SUM(oi.sale_price), 2)                                     AS receita_liquida,
  ROUND(SUM(oi.sale_price - p.cost), 2)                            AS margem_bruta,
  ROUND(SAFE_DIVIDE(SUM(oi.sale_price - p.cost), SUM(oi.sale_price)), 4) AS margem_pct
FROM `${PROJECT}.thelook_ml.order_items` oi
JOIN `${PROJECT}.thelook_ml.products` p ON p.id = oi.product_id
WHERE oi.status NOT IN ('Cancelled','Returned')
GROUP BY p.department, p.category;

CREATE OR REPLACE TABLE `${PROJECT}.thelook_ml.exp_devolucao_categoria` AS
SELECT
  p.category,
  COUNTIF(oi.status IN ('Complete','Returned'))                    AS itens_entregues,
  COUNTIF(oi.status = 'Returned')                                  AS itens_devolvidos,
  ROUND(SAFE_DIVIDE(COUNTIF(oi.status = 'Returned'),
                    COUNTIF(oi.status IN ('Complete','Returned'))), 4) AS taxa_devolucao
FROM `${PROJECT}.thelook_ml.order_items` oi
JOIN `${PROJECT}.thelook_ml.products` p ON p.id = oi.product_id
GROUP BY p.category;
