-- DuckDB. Run from the folder holding the CSVs.
CREATE OR REPLACE TABLE raw AS SELECT * FROM read_csv('orders.csv', header=true,
  types={'created_at':'VARCHAR','is_test':'BOOLEAN'});
-- 'Z' suffix = UTC (legacy_pos): shift +05:30. Others are already IST.
CREATE OR REPLACE TABLE std AS
SELECT * EXCLUDE (city, created_at),
  CASE lower(trim(city)) WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru' WHEN 'bengaluru' THEN 'Bengaluru'
    WHEN 'bombay' THEN 'Mumbai' WHEN 'mumbai' THEN 'Mumbai' WHEN 'gurgaon' THEN 'Gurugram' WHEN 'gurugram' THEN 'Gurugram'
    WHEN 'hyd' THEN 'Hyderabad' WHEN 'hyderabad' THEN 'Hyderabad' END AS city,
  CAST(replace(replace(created_at,'T',' '),'Z','') AS TIMESTAMP)
    + CASE WHEN created_at LIKE '%Z' THEN INTERVAL '330 minutes' ELSE INTERVAL '0 minutes' END AS ts
FROM raw;
-- one row per order_id (refund ids end in -R, so they survive), prefer the app copy
CREATE OR REPLACE TABLE dedup AS
SELECT * FROM std QUALIFY row_number() OVER (PARTITION BY order_id ORDER BY source_system, ts)=1;
CREATE OR REPLACE TABLE refunds AS
SELECT regexp_replace(order_id,'-R$','') AS order_id, -sum(gmv) AS refund FROM dedup
WHERE status='REFUNDED' AND NOT is_test GROUP BY 1;
CREATE OR REPLACE TABLE orders AS
SELECT d.*, coalesce(r.refund,0) AS refund, hour(ts) AS hr,
  CASE WHEN hour(ts)<4 THEN 'night' ELSE 'day' END AS period,
  ts >= TIMESTAMP '2026-09-28' AS since_launch
FROM dedup d LEFT JOIN refunds r USING(order_id)
WHERE status='DELIVERED' AND NOT is_test;
