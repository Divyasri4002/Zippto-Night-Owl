"""Build the dashboard extract from z.db (run run.py first).
Night store cost: each city-week's cost (incl. empty store-nights) is spread over its night orders."""
import duckdb
c=duckdb.connect('z.db')
c.execute("""copy (
with o as (select o.*, 1+date_diff('day',date '2026-08-03',ts::date)//7 as week,
   0.22*(gmv-discount)+delivery_fee-rider_cost_per_order-7 as cm0, experiment_group as grp
   from orders o join cost on o.hr=cost.hour join ex using(customer_id)),
 sc as (select city, 1+date_diff('day',date '2026-08-03',night)//7 as week, sum(store_cost) sc from store_nights group by all),
 n as (select city, week, count(*) n from o where since_launch and period='night' group by all)
select order_id, substr(customer_id,2)::int as cust, ts::date as date, week::tinyint as week, o.city, store_id,
 hr::tinyint as hour, grp, gmv::float as gmv, refund::float as refund,
 (delivered_minutes<=promised_minutes) as ontime,
 (cm0 - case when since_launch and period='night' then sc.sc/n.n else 0 end)::float as cm
from o left join sc using(city,week) left join n using(city,week) order by date, o.city
) to '../app/data/orders.parquet' (format parquet, compression zstd)""")
