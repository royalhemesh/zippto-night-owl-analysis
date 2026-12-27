from pathlib import Path
import altair as alt
import duckdb
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "ziptto_owl_dataset"
BANDS = ["Night (00-03)", "Shoulder (04-05, 22-23)", "Core day (06-21)"]
GROUPS = {
    "All": "All customers",
    "control": "Paid delivery (₹25)",
    "free_delivery": "Free delivery (₹0)",
}

st.set_page_config(page_title="Zippto Night Owl", layout="wide")


@st.cache_data(show_spinner="Cleaning 340k orders...")
def load():
    """Run the project's own cleaning SQL so dashboard numbers match the report."""
    con = duckdb.connect()
    con.execute("SET TimeZone = 'Asia/Kolkata'")

    m1_sql = (ROOT / "sql/m1_clean.sql").read_text(encoding="utf-8")
    m1_sql = m1_sql.replace("'ziptto_owl_dataset/", f"'{DATA_DIR.as_posix()}/")
    m1_sql = m1_sql.replace('"ziptto_owl_dataset/', f'"{DATA_DIR.as_posix()}/')
    con.execute(m1_sql)

    orders = con.execute("""
        WITH r AS (
            SELECT parent_order_id, SUM(refund_gmv) AS refund
            FROM orders_refunds_clean
            GROUP BY 1
        )
        SELECT
            o.order_id,
            o.customer_id,
            o.store_id,
            o.city_clean AS city,
            o.created_at_ist AS ts,
            o.gmv,
            COALESCE(r.refund, 0) AS refund,
            o.delivered_minutes,
            o.promised_minutes,
            0.22 * (o.gmv - o.discount) + o.delivery_fee
                - o.rider_cost_per_order - 7.0
                - 0.22 * COALESCE(r.refund, 0) AS cm1,
            e.experiment_group AS grp
        FROM orders_delivered_clean o
        LEFT JOIN r ON r.parent_order_id = o.order_id
        LEFT JOIN experiment_assignment e ON o.customer_id = e.customer_id
    """).df()

    # Pull directly from stores so zero-order store-nights are never dropped
    night_stores = con.execute("""
        SELECT store_id, city
        FROM stores
        WHERE night_enabled = TRUE
    """).df()

    users = con.execute(f"""
        SELECT e.customer_id, e.experiment_group, c.city
        FROM experiment_assignment e
        JOIN read_csv_auto('{(DATA_DIR / "customers.csv").as_posix()}') c
          ON e.customer_id = c.customer_id
    """).df()

    con.close()

    hour = orders.ts.dt.hour
    orders["band"] = BANDS[2]
    orders.loc[hour.isin([4, 5, 22, 23]), "band"] = BANDS[1]
    orders.loc[hour < 4, "band"] = BANDS[0]
    orders["week"] = (orders.ts - pd.Timestamp("2026-08-03")).dt.days // 7 + 1
    orders["on_time"] = orders.delivered_minutes <= orders.promised_minutes
    orders["on_time_10m"] = orders.delivered_minutes <= 10
    return orders, night_stores, users


def money(x):
    if x >= 1e7:
        return f"₹{x / 1e7:.2f} cr"
    if x >= 1e5:
        return f"₹{x / 1e5:.1f} L"
    return f"₹{x:,.0f}"


def metrics(df):
    per_customer = df.groupby("customer_id").size()
    return [
        ("Orders", f"{len(df):,}"),
        ("Sales (GMV)", money(df.gmv.sum())),
        ("Average basket", f"₹{df.gmv.mean():,.2f}"),
        ("Margin before store cost, per order", f"₹{df.cm1.mean():,.2f}"),
        ("Repeat rate", f"{(per_customer >= 2).mean():.2%}"),
        ("On time (promised)", f"{df.on_time.mean():.2%}"),
    ]


def breakdown(frame, by):
    out = frame.groupby(by).agg(
        orders=("order_id", "size"),
        gmv=("gmv", "sum"),
        aov=("gmv", "mean"),
        cm1_per_order=("cm1", "mean"),
        on_time_pct=("on_time", lambda s: s.mean() * 100),
        on_time_10m_pct=("on_time_10m", lambda s: s.mean() * 100),
    ).round(2).reset_index()
    return out.rename(columns={
        "gmv": "sales (₹)",
        "aov": "average basket (₹)",
        "cm1_per_order": "margin before store cost (₹)",
        "on_time_pct": "on time, promised (%)",
        "on_time_10m_pct": "within 10 min (%)",
    })


def decision(orders, users):
    """Manager view: always post-launch, independent of the sidebar."""
    night = orders[(orders.week >= 9) & (orders.band == BANDS[0])]
    paid = night[night.grp == "control"]
    ctl_share = users.experiment_group.eq("control").groupby(users.city).mean()
    city = pd.DataFrame({
        "margin": paid.groupby("city").cm1.mean(),
        "orders": paid.groupby("city").size() / ctl_share,
    })

    st.header("Keep night delivery, cut spare night stores, charge the fee again")
    st.write(
        "A paid night order earns money until you pay to keep the store open. "
        "The figures below are for paying customers, per night order, since launch."
    )

    st.subheader("1. Which cities lose money at night, and what would fix it?")
    full_loss = st.checkbox("Treat refunds as a 100% write-off")
    if full_loss:  # base case already deducts 22% of the refund
        paid = paid.assign(cm1=paid.cm1 - 0.78 * paid.refund)
        city["margin"] = paid.groupby("city").cm1.mean()

    st.write(
        "Move the sliders to test fewer night stores. This assumes every "
        "order moves to a remaining store at the same rider cost."
    )
    for col, name in zip(st.columns(len(city)), city.index):
        city.loc[name, "stores"] = col.slider(f"{name} night stores", 1, 4, 4)

    city["store cost"] = 2300 * 56 * city.stores / city.orders
    city["profit"] = city.margin - city["store cost"]

    for col, (name, row) in zip(st.columns(len(city)), city.iterrows()):
        col.metric(name, f"₹{row.profit:+.2f}")
        col.write("✅ Makes money" if row.profit >= 0 else "🔴 Loses money")

    share = users.experiment_group.eq("control").mean()
    margin = paid.cm1.mean()
    cost = 2300 * 56 * city.stores.sum() * share / len(paid)
    day = orders[(orders.week >= 9) & (orders.band != BANDS[0])]
    day_margin = day.cm1.mean() - (0.78 * day.refund.mean() if full_loss else 0.0)

    a, b, c, d = st.columns(4)
    a.metric("Paid night margin (before store cost)", f"₹{margin:.2f}")
    b.metric("Store cost per order", f"₹{cost:.2f}")
    c.metric("Paid night profit", f"₹{margin - cost:+.2f}")
    d.metric("Daytime profit (for scale)", f"₹{day_margin:+.2f}")
    st.caption("Day is 4 AM to midnight, all customers. It carries no night store cost.")

    bars = city.reset_index(names="city")
    st.altair_chart(
        alt.Chart(bars).mark_bar().encode(
            x=alt.X(
                "city:N",
                title=None,
                sort=list(city.index),
                axis=alt.Axis(labelAngle=0, labelOverlap=False, labelLimit=200),
            ),
            y=alt.Y("profit:Q", title="Profit per night order (₹)"),
            color=alt.condition(
                "datum.profit >= 0", alt.value("#2e7d32"), alt.value("#c62828")
            ),
        ),
        width="stretch",
    )

    st.subheader("2. Should night delivery stay free?")
    size = users.experiment_group.value_counts()
    arm_cm1 = night.groupby("grp").cm1.sum()
    per_user = arm_cm1 / size
    burned = arm_cm1["control"] - arm_cm1["free_delivery"]

    n = night.groupby(["week", "grp"]).size().unstack() / size
    lift = ((n.free_delivery / n.control - 1) * 100).reset_index(name="lift")
    first, last = lift.lift.iloc[0], lift.lift.iloc[-1]

    a, b, c = st.columns(3)
    a.metric("Night profit per user, paid", f"₹{per_user['control']:.2f}")
    b.metric(
        "Night profit per user, free",
        f"₹{per_user['free_delivery']:.2f}",
        f"{per_user['free_delivery'] / per_user['control'] - 1:.1%}",
    )
    c.metric(
        "Extra orders in the last week",
        f"{last:.2f}%",
        f"{last - first:.1f} points vs week 9",
    )

    all_day = orders[orders.week >= 9].groupby("grp").cm1.sum() / size
    st.metric(
        "All-hours profit per user, free delivery vs paid",
        f"₹{all_day['free_delivery'] - all_day['control']:+.2f}",
    )
    st.caption(
        "Daytime orders didn't grow enough to pay back the "
        f"₹{per_user['control'] - per_user['free_delivery']:.2f} night loss."
    )

    basket = night.groupby("grp").gmv.mean()
    tried = night.groupby("grp").customer_id.nunique() / size
    st.write(
        f"**No.** Free delivery burned **₹{burned / 1e5:.2f} lakh**. "
        f"Baskets barely moved (₹{basket['free_delivery']:.0f} free vs "
        f"₹{basket['control']:.0f} paid), it didn't bring in new night shoppers "
        f"({tried['free_delivery']:.1%} vs {tried['control']:.1%} tried night delivery, "
        "not a statistically significant gap), and the extra orders faded away:"
    )

    st.altair_chart(
        alt.Chart(lift).mark_line(point=True).encode(
            x=alt.X("week:O", title="Week"),
            y=alt.Y("lift:Q", title="Extra night orders from free delivery (%)"),
        ),
        width="stretch",
    )

    st.subheader("3. What should happen next?")
    st.markdown(
        "- **Now:** end free night delivery.\n"
        "- **Next 4 weeks:** trial 2 night stores instead of 4 in Hyderabad.\n"
        "- **Stop the trial if:** on-time delivery (15-minute promise) drops "
        f"(night is already {night.on_time_10m.mean():.0%} on a 10-minute clock).\n"
        "- **Check first:** how much of the refunded stock can be resold "
        "(tick the write-off box in section 1)."
    )


orders, night_stores, users = load()

st.sidebar.header("Filters")
st.sidebar.caption("Filters apply to the Explore the data tab.")
cities = st.sidebar.multiselect(
    "City", sorted(orders.city.unique()), default=sorted(orders.city.unique())
)
bands = st.sidebar.multiselect("Hour band (IST)", BANDS, default=BANDS)
weeks = st.sidebar.slider("Week (launch is week 9)", 1, 16, (9, 16))
group = st.sidebar.radio("Experiment group", list(GROUPS), format_func=GROUPS.get)

st.title("Zippto Night Owl")
tab_decide, tab_explore = st.tabs(["Decision", "Explore the data"])

with tab_decide:
    decision(orders, users)

with tab_explore:
    df = orders[
        orders.city.isin(cities)
        & orders.band.isin(bands)
        & orders.week.between(*weeks)
    ]
    if group != "All":
        df = df[df.grp == group]
    if df.empty:
        st.info("No orders match these filters. Widen the city, hour or week.")
        st.stop()

    cards = metrics(df)
    for row in (cards[:3], cards[3:]):
        for col, (label, value) in zip(st.columns(3), row):
            col.metric(label, value)

    # CM2: night store cost is charged for every store-night, even empty ones.
    post_weeks = max(0, weeks[1] - max(weeks[0], 9) + 1)
    stores = night_stores.city.isin(cities).sum()
    fixed = 2300 * stores * 7 * post_weeks if BANDS[0] in bands else 0
    if group != "All":  # one group carries only its share of store cost
        fixed *= users[users.city.isin(cities)].experiment_group.eq(group).mean()

    left, right = st.columns(2)
    left.metric(
        "Profit per order, after night store cost",
        f"₹{(df.cm1.sum() - fixed) / len(df):,.2f}",
    )
    right.metric("On time within 10 minutes", f"{df.on_time_10m.mean():.2%}")
    if group != "All":
        st.caption("Store cost is split by the group's share of assigned users.")

    st.write("Night promises 15 minutes and day promises 10, so compare both:")
    sla = df.assign(
        period=df.band.eq(BANDS[0]).map({True: "Night", False: "Day"})
    )
    st.dataframe(
        sla.groupby("period").agg(
            promised_minutes=("promised_minutes", "mean"),
            on_time_promised=("on_time", "mean"),
            on_time_10_min=("on_time_10m", "mean"),
        ).style.format({
            "promised_minutes": "{:.0f}",
            "on_time_promised": "{:.2%}",
            "on_time_10_min": "{:.2%}",
        }),
        width="stretch",
    )

    st.subheader("Weekly trend")
    weekly = df.groupby("week").agg(
        orders=("order_id", "size"),
        gmv=("gmv", "sum"),
        aov=("gmv", "mean"),
        cm1=("cm1", "mean"),
        on_time=("on_time", "mean"),
    )
    names = {
        "Orders": "orders",
        "Sales (GMV)": "gmv",
        "Average basket": "aov",
        "Margin before store cost": "cm1",
        "On-time share": "on_time",
    }
    choice = st.selectbox("Measure", list(names))
    st.line_chart(weekly[names[choice]])

    st.subheader("Drill down: city, then store, then orders")
    st.dataframe(breakdown(df, "city"), hide_index=True, width="stretch")
    st.write("City by hour band (margin per order, before store cost):")
    st.dataframe(
        df.pivot_table(index="city", columns="band", values="cm1").round(2),
        width="stretch",
    )

    city = st.selectbox("City to open", sorted(df.city.unique()))
    in_city = df[df.city == city]
    st.dataframe(breakdown(in_city, "store_id"), hide_index=True, width="stretch")

    store = st.selectbox("Store to open", sorted(in_city.store_id.unique()))
    cols = [
        "order_id", "ts", "band", "gmv", "refund", "cm1",
        "delivered_minutes", "promised_minutes", "grp",
    ]
    st.caption("Latest 500 orders for this store under the current filters.")
    st.dataframe(
        in_city[in_city.store_id == store]
        .nlargest(500, "ts")[cols]
        .rename(columns={"cm1": "margin before store cost", "grp": "delivery offer"})
        .replace({"delivery offer": GROUPS}),
        hide_index=True,
        width="stretch",
    )
