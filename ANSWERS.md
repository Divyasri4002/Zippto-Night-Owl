# Zippto Night Owl: answers
Queries run after `sql/01_clean.sql` and the table setup at the top of `sql/02_questions.sql`.
Run: copy the CSVs and JSON into `analysis/`, then `cd analysis && python run.py && python 03_analysis.py && python 04_bonus.py && python build_app_data.py`.

| # | Question | Answer | Query |
|---|---|---|---|
|1|Delivered orders, cleaned, 16 weeks|316,981| `SELECT count(*) FROM orders` |
|2|Net GMV since launch (INR)|1. Bengaluru 32,123,771.74; 2. Mumbai 29,164,027.49; 3. Gurugram 17,017,372.66; 4. Hyderabad 16,815,852.52| `SELECT city, round(sum(gmv-refund),2) FROM m GROUP BY 1 ORDER BY 2 DESC` |
|3|Night share of orders|16.89%| `SELECT 100.0*avg((period='night')::INT) FROM m` |
|4|AOV night / day (INR)|475.08 / 575.30| `SELECT period, avg(gmv) FROM m GROUP BY 1` |
|5|On-time night / day|80.31% / 66.58%| `SELECT period, 100*avg((delivered_minutes<=promised_minutes)::INT) FROM m GROUP BY 1` |
|6|Contribution margin per order night / day (INR)|-21.52 / 97.17| `SELECT period, (sum(cm_pre_store) - CASE WHEN period='night' THEN (SELECT sum(store_cost) FROM store_nights) ELSE 0 END)/count(*) FROM m GROUP BY period` |
|7|Most negative night margin per order|Hyderabad (-52.14)| `SELECT city, (sum(cm_pre_store) - (SELECT sum(store_cost) FROM store_nights s WHERE s.city=m.city))/count(*) AS cm FROM m WHERE period='night' GROUP BY city ORDER BY cm` |
|8|Night repeat rate|85.72%| `SELECT 100*avg((n>=2)::INT) FROM (SELECT customer_id, count(*) n FROM m WHERE period='night' GROUP BY 1)` |
|9|Refund rate night / day|2.72% / 1.81%| `SELECT period, 100*sum(refund)/sum(gmv) FROM m GROUP BY 1` |
|10|Duplicate rows removed|3,702| `SELECT (SELECT count(*) FROM raw) - (SELECT count(*) FROM dedup)` |
|11|Raw rows stamped in UTC|102,224| `SELECT count(*) FROM raw WHERE created_at LIKE '%Z'` |
|12|Night orders per user, free / control; lift|0.7467 / 0.6501; +14.85%| `SELECT experiment_group, avg(coalesce(n,0)) FROM ex LEFT JOIN (SELECT customer_id, count(*) n FROM m WHERE period='night' GROUP BY 1) x USING(customer_id) GROUP BY 1` |

## Cleaning log
| Step | Rows affected | Fix |
|---|---|---|---|
|Raw|340,249|-|
|UTC timestamps (`Z`, legacy_pos)|102,224|+05:30, before any date or hour filter|
|Non-standard city spellings|102,359|Mapped to 4 cities|
|Duplicate order_id across systems|3,702 removed, 336,547 left|Kept the app copy; pairs match on time, amount, customer, store, city, status|
|Test orders (C_TEST_QA)|900 removed after dedup (917 raw), 335,647 left|Excluded|
|Cancelled|8,661 removed, 326,986 left|Excluded|
|Refund rows|10,005 removed, 316,981 left|Joined to the original order (all match)|

## Judgment calls
- Margin follows `cost_sheet.json`, which does not deduct refunds. Deducting 22% of refunds gives night -24.36 / day 94.88; deducting the full refund gives -34.44 / 86.76.
- Refunds are assigned to the original order's time and city.
- 17 of the duplicates are test orders. If test rows were removed first, Q10 would be 3,685.
