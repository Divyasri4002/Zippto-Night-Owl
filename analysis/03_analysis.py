import duckdb, numpy as np, pandas as pd
from scipy import stats
c=duckdb.connect('z.db')   # built by 01_clean.sql + 02_questions.sql
q=lambda s:c.execute(s).df()
print(q("""with a as (select case when hr<4 then '00-04' when hr<11 then '04-11' when hr<17 then '11-17' when hr<22 then '17-22' else '22-24' end band, city, sum(cm_pre_store) cm, count(*) n from m group by all),
 s as (select city, '00-04' band, sum(store_cost) sc from store_nights group by city)
 select band,city,n,round((cm-coalesce(sc,0))/n,2) cm from a left join s using(band,city) order by 1,2""").pivot(index='band',columns='city',values='cm'))
print(q("select experiment_group g, count(*) night_orders, avg(cm_pre_store) cm_pre_store, avg(gmv) aov, avg((delivered_minutes<=promised_minutes)::int) ontime from m join ex using(customer_id) where period='night' group by 1"))
u=q("""with p as (select customer_id, count(*) pre_orders, sum(gmv) pre_gmv from orders where not since_launch group by 1),
 s as (select customer_id, count(*) filter(where period='night') n_night, count(*) filter(where period='day') n_day,
  coalesce(sum(gmv) filter(where period='night'),0) gmv_night,
  coalesce(sum(cm_pre_store) filter(where period='night'),0) cm_night, sum(cm_pre_store) cm_all, sum(cm_pre_store-0.22*refund) cm_ref from m group by 1)
 select ex.*, city, coalesce(pre_orders,0) pre_orders, coalesce(pre_gmv,0) pre_gmv, coalesce(n_night,0) n_night, coalesce(n_day,0) n_day,
 coalesce(gmv_night,0) gmv_night, coalesce(cm_night,0) cm_night, coalesce(cm_all,0) cm_all, coalesce(cm_ref,0) cm_ref
 from ex join read_csv('customers.csv') using(customer_id) left join p using(customer_id) left join s using(customer_id)""")
u['converted']=(u.n_night>0).astype(float); u['repeat']=np.where(u.n_night>0,(u.n_night>1).astype(float),np.nan)
T=u[u.experiment_group=='free_delivery']; C=u[u.experiment_group=='control']
print('SRM p',stats.chisquare([len(T),len(C)]).pvalue,'city p',stats.chi2_contingency(pd.crosstab(u.city,u.experiment_group)).pvalue)
for k in ['pre_orders','pre_gmv','converted','n_night','n_day','cm_night','cm_all','cm_ref','repeat']:
    a,b=T[k].dropna(),C[k].dropna(); d=a.mean()-b.mean(); se=np.sqrt(a.var()/len(a)+b.var()/len(b))
    print(f'{k:10} T={a.mean():.4f} C={b.mean():.4f} diff={d:.4f} CI=[{d-1.96*se:.4f},{d+1.96*se:.4f}] lift={100*d/b.mean():.2f}% p={stats.ttest_ind(a,b,equal_var=False).pvalue:.2g}')
# night AOV: ratio metric, bootstrap by user
rng=np.random.default_rng(1)
def boot(g):
    x=g[['gmv_night','n_night']].to_numpy(); 
    return np.array([(lambda s:s[0]/s[1])(x[rng.integers(0,len(x),len(x))].sum(0)) for _ in range(2000)])
d=boot(T)-boot(C); print('night AOV diff', T.gmv_night.sum()/T.n_night.sum()-C.gmv_night.sum()/C.n_night.sum(), np.percentile(d,[2.5,97.5]))
w=q("""select experiment_group g, 1+date_diff('day',date '2026-09-28',ts::date)//7 wk, count(*) n from m join ex using(customer_id) where period='night' group by all""").pivot(index='wk',columns='g',values='n')
for k,g in [('free_delivery',T),('control',C)]: w[k]=w[k]/len(g)
w['lift%']=100*(w.free_delivery/w.control-1); print(w)
print('store cost',q("select count(*) nights,sum(store_cost) cost from store_nights"))

# novelty: per-user lift in weeks 1-2 vs 7-8
p=q("select customer_id, 1+date_diff('day',date '2026-09-28',ts::date)//7 wk from m where period='night'")
def per(ws): 
    x=u.customer_id.map(p[p.wk.isin(ws)].customer_id.value_counts()).fillna(0)
    a,b=x[u.experiment_group=='free_delivery'],x[u.experiment_group=='control']
    d=a.mean()-b.mean(); se=np.sqrt(a.var()/len(a)+b.var()/len(b)); return x,d,se,b.mean()
for ws in ([1,2],[7,8]):
    x,d,se,base=per(ws); print('weeks',ws,'lift%',100*d/base,'CI',100*(d-1.96*se)/base,100*(d+1.96*se)/base)
diff=per([1,2])[0]-per([7,8])[0]
a,b=diff[u.experiment_group=='free_delivery'],diff[u.experiment_group=='control']
print('decay p',stats.ttest_ind(a,b,equal_var=False).pvalue)
# scenario: every night user charged (control economics and control order rate), weeks 7-8
print(q("""with n as (select m.city, count(*)*42000.0/(select count(*) from ex where experiment_group='control') orders, avg(cm_pre_store) cm
 from m join ex using(customer_id) where period='night' and experiment_group='control' and ts>=date '2026-11-09' group by 1),
 s as (select city, count(*) sn, sum(store_cost) sc from store_nights where night>=date '2026-11-09' group by 1)
 select city, orders/sn orders_per_store_night, 2300/cm breakeven, cm-sc/orders cm_per_order from n join s using(city) order by 1"""))
