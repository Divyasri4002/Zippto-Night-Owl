from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl", page_icon="🌙", layout="wide")
BANDS = {"Night 00-04": range(0, 4), "Morning 04-11": range(4, 11), "Midday 11-17": range(11, 17),
         "Evening 17-22": range(17, 22), "Late 22-24": range(22, 24)}
GROUPS = ["control", "free_delivery"]

@st.cache_data
def load():
    d = pd.read_parquet(Path(__file__).parent / "data" / "orders.parquet")
    d["date"] = pd.to_datetime(d["date"])
    d["band"] = d.hour.map({h: b for b, hs in BANDS.items() for h in hs})
    d["night"] = d.hour < 4
    return d

df = load()
st.title("Are late-night orders making or losing money?")
st.caption("Cleaned, delivered orders, 3 Aug to 22 Nov 2026 (IST). Night delivery launched 28 Sep (week 9).")

s = st.sidebar
s.header("Filters")
city = s.multiselect("City", sorted(df.city.unique()), placeholder="All cities")
band = s.multiselect("Hour band", list(BANDS), placeholder="All hours")
w1, w2 = s.slider("Week", 1, 16, (9, 16))
grp = s.multiselect("Experiment group", GROUPS, placeholder="Both groups")

base = df[df.week.between(w1, w2)]
if city: base = base[base.city.isin(city)]
if grp: base = base[base.grp.isin(grp)]
f = base[base.band.isin(band)] if band else base
if f.empty:
    st.info("No orders match these filters. Widen the week range or add an hour band.")
    st.stop()

def metrics(x):
    n = len(x)
    per_cust = x.groupby("cust").size()
    return {"Orders": n, "GMV (₹)": x.gmv.sum(), "AOV (₹)": x.gmv.mean(), "Margin per order (₹)": x.cm.sum() / n,
            "Repeat rate (%)": 100 * (per_cust >= 2).mean(), "On-time (%)": 100 * x.ontime.mean()}

def table(x, by):
    return pd.DataFrame({k: metrics(g) for k, g in x.groupby(by)}).T.round(2)

m = metrics(f)
for col, (k, v) in zip(st.columns(3) + st.columns(3), m.items()):
    col.metric(k, f"{v:,.0f}" if k in ("Orders", "GMV (₹)") else f"{v:,.2f}")

st.subheader("Night against day")
st.dataframe(table(f, f.night.map({True: "Night", False: "Day"})), width="stretch")

t1, t2, t3, t4 = st.tabs(["Margin", "Weekly trend", "Experiment", "Drill down"])
with t1:
    st.write("Contribution margin per order (₹), after rider, packaging and night store cost.")
    st.dataframe(f.pivot_table(index="band", columns="city", values="cm", aggfunc="mean").round(2), width="stretch")
    st.bar_chart(f.groupby("hour").cm.mean(), x_label="Hour (IST)", y_label="Margin per order (₹)")
with t2:
    w = table(f, "week")
    pick = st.selectbox("Measure", list(w.columns), index=3)
    st.line_chart(w[pick], x_label="Week", y_label=pick)
with t3:
    st.write("Night orders per assigned user, by week. Users with no orders are counted. "
             "City and week filters apply; group and hour filters do not.")
    e = df[df.night & df.week.between(max(w1, 9), w2)]
    if city: e = e[e.city.isin(city)]
    if e.empty:
        st.info("Choose a week range that includes week 9 or later.")
    else:
        users = pd.Series({"control": 20902, "free_delivery": 21098})
        x = e.groupby(["week", "grp"]).size().unstack()
        if city:
            st.caption("With a city filter these are raw order counts, not per-user rates.")
        else:
            x = x / users
        st.line_chart(x, x_label="Week")
        st.dataframe(pd.DataFrame({"Lift (%)": 100 * (x.free_delivery / x.control - 1)}).round(1))
    st.write("Since launch: +14.85% overall, +31.9% in weeks 9-10, +3.7% in weeks 15-16 "
             "(95% CI −2.3 to +9.6). The effect faded.")
with t4:
    st.write("Pick a city, then a store, to go from totals to single orders.")
    c = st.selectbox("Drill into city", ["All"] + sorted(f.city.unique()))
    if c == "All":
        st.dataframe(table(f, "city"), width="stretch")
    else:
        x = f[f.city == c]
        store = st.selectbox("Store", ["All"] + sorted(x.store_id.unique()))
        if store == "All":
            st.dataframe(table(x, "store_id"), width="stretch")
        else:
            x = x[x.store_id == store]
            st.dataframe(table(x, x.date.dt.date), width="stretch")
            day = st.selectbox("Orders on", sorted(x.date.dt.date.unique()))
            st.dataframe(x[x.date.dt.date == day][["hour", "gmv", "refund", "cm", "ontime", "grp"]], hide_index=True)

st.caption("Repeat rate = customers with 2+ orders within the current selection. Set Hour band to Night and "
           "weeks 9-16 for the night repeat rate (85.72%). Night store cost, including empty store-nights, is "
           "spread over each city-week's night orders. Refunds are not deducted from margin.")
