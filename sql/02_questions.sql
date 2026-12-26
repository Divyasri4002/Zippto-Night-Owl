CREATE OR REPLACE TABLE cost AS SELECT * FROM read_csv('cost_rider_by_hour.csv');
CREATE OR REPLACE TABLE stores AS SELECT * FROM read_csv('stores.csv');
CREATE OR REPLACE TABLE ex AS SELECT * FROM read_csv('experiment_assignment.csv');
CREATE OR REPLACE TABLE m AS SELECT o.*, 0.22*(gmv-discount)+delivery_fee AS net_rev,
  0.22*(gmv-discount)+delivery_fee-rider_cost_per_order-7 AS cm_pre_store
FROM orders o JOIN cost c ON o.hr=c.hour WHERE since_launch;
-- every night-enabled store x every night since launch, including empty ones
CREATE OR REPLACE TABLE store_nights AS
SELECT store_id, city, d::DATE AS night, 2300.0 AS store_cost FROM stores,
 generate_series(DATE '2026-09-28', (SELECT max(ts)::DATE FROM orders), INTERVAL 1 DAY) t(d)
WHERE night_enabled;
--Q1
SELECT count(*) AS q1 FROM orders;
--Q2
SELECT city, round(sum(gmv-refund),2) net_gmv FROM m GROUP BY 1 ORDER BY 2 DESC;
--Q3
SELECT round(100.0*avg((period='night')::INT),4) q3 FROM m;
--Q4 Q5 Q9
SELECT period, count(*) n, avg(gmv) q4_aov, 100*avg((delivered_minutes<=promised_minutes)::INT) q5_ontime,
  100*sum(refund)/sum(gmv) q9_refund_rate FROM m GROUP BY 1;
--Q6
SELECT period, (sum(cm_pre_store) - CASE WHEN period='night' THEN (SELECT sum(store_cost) FROM store_nights) ELSE 0 END)/count(*) q6_cm,
  (sum(cm_pre_store-0.22*refund) - CASE WHEN period='night' THEN (SELECT sum(store_cost) FROM store_nights) ELSE 0 END)/count(*) sens_refund_margin,
  (sum(cm_pre_store-refund) - CASE WHEN period='night' THEN (SELECT sum(store_cost) FROM store_nights) ELSE 0 END)/count(*) sens_refund_full,
  avg(cm_pre_store) before_store_cost FROM m GROUP BY period;
--Q7
WITH a AS (SELECT city, sum(cm_pre_store) cm, count(*) n FROM m WHERE period='night' GROUP BY 1),
     b AS (SELECT city, sum(store_cost) sc FROM store_nights GROUP BY 1)
SELECT city, n, (cm-sc)/n q7_cm_per_night_order FROM a JOIN b USING(city) ORDER BY 3;
--Q8
SELECT count(*) night_customers, 100*avg((n>=2)::INT) q8 FROM (SELECT customer_id, count(*) n FROM m WHERE period='night' GROUP BY 1);
--Q10
SELECT (SELECT count(*) FROM raw)-(SELECT count(*) FROM dedup) q10;
--Q11
SELECT count(*) q11 FROM raw WHERE created_at LIKE '%Z';
--Q12
SELECT experiment_group, count(*) users, sum(coalesce(n,0)) night_orders, avg(coalesce(n,0)) q12
FROM ex LEFT JOIN (SELECT customer_id, count(*) n FROM m WHERE period='night' GROUP BY 1) x USING(customer_id) GROUP BY 1;
