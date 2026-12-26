import duckdb, pandas as pd, numpy as np
c=duckdb.connect('z.db'); q=lambda s:c.execute(s).df()
print(q("""with nu as (select distinct customer_id from orders where since_launch and period='night'),
g as (select ex.customer_id, nu.customer_id is not null night_user from ex left join nu using(customer_id))
select night_user, count(distinct customer_id) users,
 count(*) filter(where not since_launch)/8.0/count(distinct customer_id) pre_day_per_week,
 count(*) filter(where since_launch)/8.0/count(distinct customer_id) post_day_per_week
from g left join (select customer_id, since_launch from orders where period='day') o using(customer_id) group by 1 order by 1"""))
d=q("select ts::date d, count(*) n from orders where since_launch and period='night' group by 1 order by 1").set_index('d').n
def fc(train,h):  # day-of-week mean of the last 4 weeks
    last=train.iloc[-28:]; prof=last.groupby(pd.to_datetime(last.index).dayofweek).mean()
    days=pd.date_range(pd.to_datetime(train.index[-1])+pd.Timedelta(days=1),periods=h)
    return pd.Series([prof[x.dayofweek] for x in days],index=days)
p=fc(d.iloc[:-14],14); a=d.iloc[-14:]
print('backtest MAPE',np.mean(np.abs(a.values-p.values)/a.values)*100)
f=fc(d,28); print('forecast weekly',f.resample('7D').sum().round().tolist())
ctl=q("select count(*)/2.0/(select count(*) from ex where experiment_group='control')*42000 w from m join ex using(customer_id) where period='night' and experiment_group='control' and ts>=date '2026-11-09'")
print('weekly if waiver ends',ctl.w[0])
