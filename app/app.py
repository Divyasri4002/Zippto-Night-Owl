from pathlib import Path
import altair as alt
import numpy as np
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
full_night = df[df.night & (df.week >= 9)]
night, day = base[base.night & (base.week >= 9)], base[~base.night]
if len(night) and len(day):
    n_cm, d_cm = night.cm.mean(), day.cm.mean()
    msg = f"**Night orders {'lose' if n_cm < 0 else 'earn'} ₹{abs(n_cm):,.2f} each; day orders earn ₹{d_cm:,.2f}.** "
    text = msg.replace("**", "") + "Recommendation from the full 8 weeks: end the free-delivery waiver and fix Gurugram and Hyderabad nights."
    st.markdown("<div style='background:linear-gradient(90deg,#312E81,#0E7490);color:white;padding:18px 22px;"
                f"border-radius:12px;font-size:18px;font-weight:600;margin-bottom:16px'>{text}</div>", unsafe_allow_html=True)
COLORS = ["#4F46E5", "#0E7490", "#7C3AED", "#B45309", "#BE185D", "#047857"]
for col, color, (k, v) in zip(st.columns(6), COLORS, m.items()):
    val = f"{v/1e7:,.2f} Cr" if k.startswith("GMV") else f"{v:,.0f}" if k == "Orders" else f"{v:,.2f}"
    col.markdown(f"<div style='background:{color};color:white;padding:14px;border-radius:12px;margin-bottom:8px'>"
                 f"<div style='font-size:13px'>{k}</div><div style='font-size:26px;font-weight:700'>{val}</div></div>",
                 unsafe_allow_html=True)
st.caption(f"Cards and charts show weeks {w1}-{w2}. Official answers use weeks 9-16.")

def bars(data, x, y, title, fmt=".1f"):
    c = alt.Chart(data).encode(x=alt.X(x, sort=None, title=None), y=alt.Y(y, title=title))
    color = alt.condition(alt.datum[y] < 0, alt.value("#E5484D"), alt.value("#30A46C"))
    return c.mark_bar().encode(color=color, tooltip=list(data.columns)) + c.mark_text(dy=-8, color="gray").encode(text=alt.Text(y, format=fmt))

t0, q, t1, t2, t3, t4, t5 = st.tabs(["Summary", "12 answers", "Unit economics", "What would fix it?", "Free-delivery experiment", "Trends", "Drill down"])
with t0:
    for col, box, title, body in zip(st.columns(3), [st.info, st.info, st.success],
        ["Do nights make money?", "Does free delivery build a habit?", "What should we do?"],
        ["**No.** Each night order lost ₹21.52, about ₹6.3 lakh over 8 weeks. Day orders earned ₹97.17 each.",
         "**Not a lasting one.** The extra night ordering fell from about 32% to about 4%. Day ordering did not change detectably.",
         "**End the free delivery.** Keep nights in Bengaluru and Mumbai. Test fewer night stores in Gurugram and Hyderabad."]):
        col.subheader(title)
        box(body)
    st.subheader("Why nights lose money, in one line")
    st.info("A night order makes ₹48.71 before the store's night cost. A store needs about 47 such orders a night to cover ₹2,300, but gets about 33.")
    st.subheader("Risks to keep in mind")
    st.write("The city fix is a projection. Closing stores was not tested. Eight weeks cannot show long-term habit.")

with q:
    st.write("Official answers: cleaned, delivered orders; since launch means weeks 9-16. Filters do not change these.")
    st.dataframe(pd.DataFrame([
        ["1. Delivered orders, 16 weeks", "316,981", "Size of the clean data"],
        ["2. Net GMV by city (₹ Cr)", "Bengaluru 3.21, Mumbai 2.92, Gurugram 1.70, Hyderabad 1.68", "Two cities lead on sales"],
        ["3. Night share of orders", "16.89%", "About 1 order in 6"],
        ["4. AOV night / day", "₹475.08 / ₹575.30", "Night baskets are smaller"],
        ["5. On-time night / day", "80.31% / 66.58%", "Nights are more punctual"],
        ["6. Margin per order night / day", "-₹21.52 / ₹97.17", "Nights lose money"],
        ["7. Worst city per night order", "Hyderabad (-₹52.14)", "Fix here first"],
        ["8. Night repeat rate", "85.72%", "Night users come back, which alone does not prove the launch caused a habit"],
        ["9. Refund rate night / day", "2.72% / 1.81%", "Nights refund more"],
        ["10. Duplicate rows removed", "3,702", "Same order from two systems"],
        ["11. Raw rows in UTC", "102,224", "Converted to IST first"],
        ["12. Night orders per user, free / control", "0.7467 / 0.6501 (+14.85%)", "Lift faded over time"]],
        columns=["Question", "Answer", "What it means"]), hide_index=True, width="stretch", height=460)

with t1:
    if len(night):
        worst = night.groupby("city").cm.mean()
        st.info(f"**How to read:** green earns money, red loses it. In this selection {worst.idxmin()} has the lowest night margin (₹{worst.min():,.2f} per order).")
    left, right = st.columns(2)
    if len(night):
        left.subheader("Night margin per order by city")
        left.altair_chart(bars(night.groupby("city", as_index=False).cm.mean(), "city:N", "cm", "₹ per order"), width="stretch")
    right.subheader("Margin per order by hour")
    right.altair_chart(bars(f.groupby("hour", as_index=False).cm.mean(), "hour:O", "cm", "₹ per order", ".0f"), width="stretch")
    st.subheader("Night against day")
    st.dataframe(table(f, f.night.map({True: "Night", False: "Day"})), width="stretch")
    st.subheader("Hour band by city (₹ per order)")
    st.dataframe(f.pivot_table(index="band", columns="city", values="cm", aggfunc="mean").round(2), width="stretch")

with t2:
    st.info("**How to read:** move the sliders. A green bar means that city would make money at night; red means it would still lose.")
    st.write("A projection from the control group (who paid the fee) in weeks 15-16. It ignores the sidebar filters.")
    a, b, c = st.columns(3)
    stores = a.slider("Night stores per city", 1, 4, 4)
    growth = b.slider("Night order volume change (%)", -50, 100, 0, 5)
    kept = c.slider("Orders kept after changing store count (%)", 50, 100, 100, 5,
                    help="An assumption: the experiment did not test closing stores.")
    cost_week = 4 * 7 * 2300  # 4 night stores per city today
    n_orders = full_night.groupby(["city", "week"]).size()
    ctl = full_night[(full_night.grp == "control") & (full_night.week >= 15)].copy()
    ctl["pre"] = ctl.cm + cost_week / n_orders.reindex(pd.MultiIndex.from_frame(ctl[["city", "week"]])).to_numpy()
    sim = ctl.groupby("city").pre.agg(["size", "mean"])
    orders = sim["size"] / 2 * 42000 / 20902 * (1 + growth / 100) * (kept / 100 if stores < 4 else 1)
    out = pd.DataFrame({"city": sim.index,
                        "cm": (sim["mean"] - stores * 7 * 2300 / orders).to_numpy(),
                        "Orders per store-night": (orders / (stores * 7)).to_numpy(),
                        "Needed to break even": (2300 / sim["mean"]).to_numpy(),
                        "Profit per week (₹)": (orders * sim["mean"] - stores * 7 * 2300).to_numpy()})
    st.metric("Projected night profit per week, all cities", f"₹{out['Profit per week (₹)'].sum():,.0f}", border=True)
    st.altair_chart(bars(out[["city", "cm"]], "city:N", "cm", "Projected margin per night order (₹)"), width="stretch")
    st.dataframe(out.rename(columns={"cm": "Margin per order (₹)"}).round(1), hide_index=True, width="stretch")

with t3:
    st.write("Night orders per assigned user, including users who never ordered. Full data, weeks 9-16; sidebar filters do not apply.")
    size = {"control": 20902, "free_delivery": 21098}
    per = full_night.groupby(["week", "grp", "cust"]).size()
    g = per.groupby(["week", "grp"]).agg(total="sum", sq=lambda x: (x ** 2).sum()).reset_index()
    g["n"] = g.grp.map(size)
    g["mean"] = g.total / g.n
    g["var"] = (g.sq / g.n - g["mean"] ** 2) / g.n
    w = g.pivot(index="week", columns="grp", values=["mean", "var"])
    mt, mc = w["mean"].free_delivery, w["mean"].control
    ratio = mt / mc
    se = ratio * np.sqrt(w["var"].free_delivery / mt ** 2 + w["var"].control / mc ** 2)
    lift = pd.DataFrame({"Week": w.index, "Lift (%)": 100 * (ratio - 1),
                         "Low": 100 * (ratio - 1 - 1.96 * se), "High": 100 * (ratio - 1 + 1.96 * se)}).round(1)
    st.subheader("The free-delivery lift fades")
    st.info("**How to read:** the line is how many more night orders free-delivery users placed. The shaded band is the uncertainty; where it includes zero, we cannot be sure of any effect.")
    x = alt.Chart(lift).encode(x="Week:O")
    st.altair_chart(x.mark_area(opacity=0.25).encode(y=alt.Y("Low:Q", title="Lift (%), 95% interval"), y2="High:Q")
                    + x.mark_line(point=True).encode(y="Lift (%):Q", tooltip=list(lift.columns))
                    + alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(strokeDash=[4, 4], color="gray").encode(y="y:Q"), width="stretch")
    st.subheader("Readout since launch")
    st.dataframe(pd.DataFrame([
        ["Ordered at night at least once (%)", "21.53", "21.18", "-0.43 to +1.14 pts"],
        ["Night orders per user", "0.747", "0.650", "+0.067 to +0.126"],
        ["Night AOV (₹)", "475.54", "474.54", "-3.91 to +6.09"],
        ["Night contribution per user, before store cost (₹)", "27.82", "40.30", "-14.16 to -10.80"],
        ["All contribution per user, before store cost (₹)", "364.37", "371.84", "-13.77 to -1.16"]],
        columns=["Measure", "Free delivery", "Control", "95% CI of difference"]), hide_index=True, width="stretch")
    st.caption("Balance checks: group size p=0.34, city mix p=0.49, pre-launch orders p=0.83, pre-launch GMV p=0.53.")

with t4:
    w = table(f, "week")
    for col, name in zip(st.columns(2) * 3, w.columns):
        col.write(f"**{name}**")
        col.line_chart(w[name], x_label="Week", height=220)

with t5:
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
