-- 01 · Congela uma foto da base pública no meu dataset.
-- Por quê: o thelook_ecommerce é sintético e é regerado todo dia; sem a foto,
-- nenhum número do README seria reproduzível.
-- Corte da foto: pedidos criados antes de 2026-12-01.

CREATE SCHEMA IF NOT EXISTS `${PROJECT}.thelook_ml` OPTIONS (location = 'US');

CREATE OR REPLACE TABLE `${PROJECT}.thelook_ml.order_items` AS
SELECT id, order_id, user_id, product_id, status,
       created_at, shipped_at, delivered_at, returned_at, sale_price
FROM `bigquery-public-data.thelook_ecommerce.order_items`
WHERE created_at < TIMESTAMP('2026-12-01');

CREATE OR REPLACE TABLE `${PROJECT}.thelook_ml.users` AS
SELECT id, age, gender, state, country, traffic_source, created_at
FROM `bigquery-public-data.thelook_ecommerce.users`
WHERE created_at < TIMESTAMP('2026-12-01');

CREATE OR REPLACE TABLE `${PROJECT}.thelook_ml.products` AS
SELECT id, cost, category, brand, retail_price, department
FROM `bigquery-public-data.thelook_ecommerce.products`;
