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
CITY_ORDER = ["Bengaluru", "Mumbai", "Hyderabad", "Gurugram"]
CURRENT_STORES = {"Bengaluru": 4, "Mumbai": 4, "Hyderabad": 4, "Gurugram": 4}
RECOMMENDED_STORES = {"Bengaluru": 4, "Mumbai": 3, "Hyderabad": 2, "Gurugram": 2}

st.set_page_config(
    page_title="Zippto Night Owl | Unit Economics & Experiment Readout",
    layout="wide",
)

# Theme-safe executive styling (works cleanly in both dark and light modes)
st.markdown(
    """
    <style>
    .verdict-banner {
        border-left: 4px solid #f59e0b;
        background: rgba(245, 158, 11, 0.08);
        padding: 1rem 1.25rem;
        border-radius: 0.4rem;
        margin-bottom: 1.1rem;
    }
    .verdict-kicker {
        font-size: 0.78rem;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: #f59e0b;
        margin-bottom: 0.25rem;
    }
    .verdict-headline {
        font-size: 1.35rem;
        font-weight: 700;
        margin: 0 0 0.35rem 0;
    }
    .verdict-sub {
        font-size: 0.94rem;
        opacity: 0.9;
        margin: 0;
    }
    .pill-ok {
        display: inline-block;
        font-size: 0.74rem;
        font-weight: 700;
        letter-spacing: 0.04em;
        padding: 0.15rem 0.55rem;
        border-radius: 999px;
        color: #22c55e;
        background: rgba(34, 197, 94, 0.14);
        border: 1px solid rgba(34, 197, 94, 0.35);
    }
    .pill-warn {
        display: inline-block;
        font-size: 0.74rem;
        font-weight: 700;
        letter-spacing: 0.04em;
        padding: 0.15rem 0.55rem;
        border-radius: 999px;
        color: #ef4444;
        background: rgba(239, 68, 68, 0.14);
        border: 1px solid rgba(239, 68, 68, 0.35);
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner="Running M1 cleaning pipeline on 340k orders...")
def load():
    """Execute sql/m1_clean.sql directly so dashboard figures reconcile 1-to-1 with SQL."""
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


def fmt_inr_scale(x):
    if abs(x) >= 1e7:
        return f"₹{x / 1e7:.2f} cr"
    if abs(x) >= 1e5:
        return f"₹{x / 1e5:.2f} L"
    return f"₹{x:,.0f}"


def set_store_preset(preset: dict):
    for city_name, count in preset.items():
        st.session_state[f"stores_{city_name}"] = count


def explore_metrics(df):
    per_customer = df.groupby("customer_id").size()
    return [
        ("Delivered Orders", f"{len(df):,}"),
        ("Gross GMV", fmt_inr_scale(df.gmv.sum())),
        ("AOV (Avg Basket)", f"₹{df.gmv.mean():,.2f}"),
        ("CM1 / Order (Unit Margin)", f"₹{df.cm1.mean():,.2f}"),
        ("Repeat Rate (≥2 Orders)", f"{(per_customer >= 2).mean():.2%}"),
        ("On-Time (Promised SLA)", f"{df.on_time.mean():.2%}"),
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
        "orders": "Orders",
        "gmv": "Gross GMV (₹)",
        "aov": "AOV (₹)",
        "cm1_per_order": "CM1 / Order (₹)",
        "on_time_pct": "On-Time, Promised (%)",
        "on_time_10m_pct": "On-Time, 10-Min (%)",
    })


def render_decision_tab(orders, users):
    """Executive Decision Brief: post-launch Weeks 9–16, independent of sidebar."""
    for city_name, default_val in CURRENT_STORES.items():
        st.session_state.setdefault(f"stores_{city_name}", default_val)

    night = orders[(orders.week >= 9) & (orders.band == BANDS[0])]
    paid = night[night.grp == "control"]
    ctl_share = users.experiment_group.eq("control").groupby(users.city).mean()

    city = pd.DataFrame({
        "cm1": paid.groupby("city").cm1.mean(),
        "scaled_orders": paid.groupby("city").size() / ctl_share,
    }).reindex(CITY_ORDER)

    # Executive Verdict Banner
    st.markdown(
        """
        <div class="verdict-banner">
            <div class="verdict-kicker">Executive Recommendation · Pre-Registered Decision Framework (Weeks 9–16)</div>
            <div class="verdict-headline">MODIFY Night Store Footprint (16 → 11 Stores) &amp; Sunset ₹0 Night Delivery</div>
            <p class="verdict-sub">
                Paid night orders earn healthy unit margin (<strong>+₹59.13 CM1/order</strong>), ruling out a shutdown.
                Losses come from fixed overhead on half-empty night stores and a ₹0 delivery subsidy whose order lift faded to zero by Week 16.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # --- SECTION 1: UNIT ECONOMICS & STORE FOOTPRINT SIMULATOR ---
    st.subheader("1. Night Unit Economics & Store Footprint Simulator")
    st.caption(
        "Evaluated on paid control orders scaled to full population demand (56 post-launch nights) so 100% of fixed store overhead "
        "(₹2,300/store/night) is not loaded onto half the customer base. "
        "CM1 = unit margin before store cost; CM2 = net profit after fixed night store overhead."
    )

    ctrl_col1, ctrl_col2, ctrl_col3 = st.columns([1.2, 1.2, 1.8])
    ctrl_col1.button(
        "Current Footprint (16 stores: 4-4-4-4)",
        on_click=set_store_preset,
        args=(CURRENT_STORES,),
        width="stretch",
    )
    ctrl_col2.button(
        "Recommended Plan (11 stores: 4-3-2-2)",
        type="primary",
        on_click=set_store_preset,
        args=(RECOMMENDED_STORES,),
        width="stretch",
    )
    full_loss = ctrl_col3.toggle(
        "Stress test: treat refunded goods as 100% spoilage write-off (vs. 22% margin loss)",
        value=False,
    )

    if full_loss:  # Base CM1 already deducts 22% of refund GMV
        paid = paid.assign(cm1=paid.cm1 - 0.78 * paid.refund)
        city["cm1"] = paid.groupby("city").cm1.mean().reindex(CITY_ORDER)

    slider_cols = st.columns(len(CITY_ORDER))
    for col, name in zip(slider_cols, CITY_ORDER):
        city.loc[name, "stores"] = col.slider(
            f"{name} night stores",
            min_value=1,
            max_value=4,
            key=f"stores_{name}",
        )

    city["fixed_per_order"] = 2300 * 56 * city["stores"] / city["scaled_orders"]
    city["cm2"] = city["cm1"] - city["fixed_per_order"]

    # City Scorecard Row
    card_cols = st.columns(len(CITY_ORDER))
    for col, name in zip(card_cols, CITY_ORDER):
        row = city.loc[name]
        with col.container(border=True):
            st.metric(
                f"{name} ({int(row.stores)} stores)",
                f"₹{row.cm2:+.2f} / ord",
                delta=f"CM1 ₹{row.cm1:.2f} − Store ₹{row.fixed_per_order:.2f}",
                delta_color="off",
            )
            badge = (
                '<span class="pill-ok">PROFITABLE · CONTINUE</span>'
                if row.cm2 >= 0
                else '<span class="pill-warn">LOSS-MAKING · MODIFY</span>'
            )
            st.markdown(badge, unsafe_allow_html=True)

    # Overall P&L Strip + Daytime Benchmark
    share = users.experiment_group.eq("control").mean()
    overall_cm1 = paid.cm1.mean()
    total_stores = int(city["stores"].sum())
    overall_fixed = 2300 * 56 * total_stores * share / len(paid)
    overall_cm2 = overall_cm1 - overall_fixed
    fixed_saved = (16 - total_stores) * 56 * 2300

    day = orders[(orders.week >= 9) & (orders.band != BANDS[0])]
    day_cm2 = day.cm1.mean() - (0.78 * day.refund.mean() if full_loss else 0.0)

    k1, k2, k3, k4 = st.columns(4)
    with k1.container(border=True):
        st.metric("Paid Night CM1 (Unit Margin)", f"₹{overall_cm1:+.2f}")
    with k2.container(border=True):
        st.metric(
            f"Night Store Overhead ({total_stores} stores)",
            f"₹{overall_fixed:.2f}",
            delta=(
                f"-{fmt_inr_scale(fixed_saved)} / 8 wks"
                if fixed_saved > 0
                else "Current 16-store run rate"
            ),
            delta_color="inverse" if fixed_saved > 0 else "off",
        )
    with k3.container(border=True):
        st.metric("Net Night CM2 / Order", f"₹{overall_cm2:+.2f}")
    with k4.container(border=True):
        st.metric("Daytime Benchmark (04:00–23:59)", f"₹{day_cm2:+.2f}")

    st.caption(
        "Store consolidation assumes demand shifts to remaining city stores at constant ₹58 rider cost. "
        "Daytime orders carry zero overnight store overhead."
    )

    # Paired Executive Charts: (Left) Where the Loss Comes From | (Right) Net Night CM2
    ch_left, ch_right = st.columns(2)
    bars = city.reset_index(names="city")

    with ch_left:
        st.markdown("**Where the loss comes from: Unit Margin (CM1) vs. Fixed Store Cost**")
        decomp = bars.melt(
            id_vars="city",
            value_vars=["cm1", "fixed_per_order"],
            var_name="Component",
            value_name="inr",
        )
        decomp["Component"] = decomp["Component"].map({
            "cm1": "Unit Margin (CM1)",
            "fixed_per_order": "Fixed Store Cost",
        })
        decomp_chart = (
            alt.Chart(decomp)
            .mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3)
            .encode(
                x=alt.X(
                    "city:N",
                    title=None,
                    sort=CITY_ORDER,
                    axis=alt.Axis(labelAngle=0),
                ),
                xOffset=alt.XOffset(
                    "Component:N",
                    sort=["Unit Margin (CM1)", "Fixed Store Cost"],
                ),
                y=alt.Y("inr:Q", title="₹ per Paid Night Order"),
                color=alt.Color(
                    "Component:N",
                    scale=alt.Scale(
                        domain=["Unit Margin (CM1)", "Fixed Store Cost"],
                        range=["#3b82f6", "#f59e0b"],
                    ),
                    legend=alt.Legend(orient="top", title=None),
                ),
                tooltip=[
                    alt.Tooltip("city:N", title="City"),
                    alt.Tooltip("Component:N", title="Component"),
                    alt.Tooltip("inr:Q", title="₹ / Order", format=".2f"),
                ],
            )
            .properties(height=300)
        )
        st.altair_chart(decomp_chart, width="stretch")

    with ch_right:
        st.markdown("**Net Night Profit (CM2) per Order by City**")
        bars["label"] = bars["cm2"].map(lambda v: f"₹{v:+.2f}")
        cm2_bars = (
            alt.Chart(bars)
            .mark_bar(cornerRadius=3)
            .encode(
                x=alt.X(
                    "city:N",
                    title=None,
                    sort=CITY_ORDER,
                    axis=alt.Axis(labelAngle=0),
                ),
                y=alt.Y("cm2:Q", title="Net Night CM2 (₹ / Order)"),
                color=alt.condition(
                    "datum.cm2 >= 0", alt.value("#22c55e"), alt.value("#ef4444")
                ),
                tooltip=[
                    alt.Tooltip("city:N", title="City"),
                    alt.Tooltip("cm1:Q", title="Paid CM1 (₹)", format=".2f"),
                    alt.Tooltip("fixed_per_order:Q", title="Fixed Cost (₹)", format=".2f"),
                    alt.Tooltip("cm2:Q", title="Net CM2 (₹)", format="+.2f"),
                ],
            )
        )
        zero_rule = alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(
            strokeDash=[4, 4], color="#94a3b8"
        ).encode(y="y:Q")

        layers = [cm2_bars, zero_rule]
        pos_df = bars[bars["cm2"] >= 0]
        neg_df = bars[bars["cm2"] < 0]
        if not pos_df.empty:
            layers.append(
                alt.Chart(pos_df)
                .mark_text(dy=-8, fontWeight="bold", color="#22c55e")
                .encode(x=alt.X("city:N", sort=CITY_ORDER), y="cm2:Q", text="label:N")
            )
        if not neg_df.empty:
            layers.append(
                alt.Chart(neg_df)
                .mark_text(dy=12, fontWeight="bold", color="#ef4444")
                .encode(x=alt.X("city:N", sort=CITY_ORDER), y="cm2:Q", text="label:N")
            )
        st.altair_chart(
            alt.layer(*layers).properties(height=300),
            width="stretch",
        )

    st.divider()

    # --- SECTION 2: FREE DELIVERY EXPERIMENT READOUT ---
    st.subheader("2. Free Night Delivery Experiment (42,000 Assigned Users, ITT)")

    size = users.experiment_group.value_counts()
    arm_cm1 = night.groupby("grp").cm1.sum()
    per_user = arm_cm1 / size
    burned = arm_cm1["control"] - arm_cm1["free_delivery"]

    n_wk = night.groupby(["week", "grp"]).size().unstack() / size
    lift = pd.DataFrame({
        "week": n_wk.index,
        "ctl_ord": n_wk["control"].values,
        "trt_ord": n_wk["free_delivery"].values,
        "lift": ((n_wk["free_delivery"] / n_wk["control"] - 1) * 100).values,
    })
    lift["label"] = lift["lift"].map(lambda v: f"{v:+.1f}%")
    first, last = lift["lift"].iloc[0], lift["lift"].iloc[-1]

    all_day = orders[orders.week >= 9].groupby("grp").cm1.sum() / size
    all_day_diff = all_day["free_delivery"] - all_day["control"]

    e1, e2, e3, e4 = st.columns(4)
    with e1.container(border=True):
        st.metric("Night CM1 / User (Paid)", f"₹{per_user['control']:.2f}")
    with e2.container(border=True):
        st.metric(
            "Night CM1 / User (Free)",
            f"₹{per_user['free_delivery']:.2f}",
            delta=f"{per_user['free_delivery'] / per_user['control'] - 1:.1%} (−₹{burned / 1e5:.2f} L burn)",
        )
    with e3.container(border=True):
        st.metric(
            "All-Hours CM1 / User (Free)",
            f"₹{all_day['free_delivery']:.2f}",
            delta=f"₹{all_day_diff:+.2f} vs paid (₹{all_day['control']:.2f})",
        )
    with e4.container(border=True):
        st.metric(
            "Week 16 Order Lift",
            f"{last:+.2f}%",
            delta=f"{last - first:.1f} pp from Wk 9 (+36.6%)",
        )

    basket = night.groupby("grp").gmv.mean()
    tried = night.groupby("grp").customer_id.nunique() / size
    st.markdown(
        f"**Verdict: Sunset ₹0 night delivery.** Waiving the ₹25 fee burned **₹{burned / 1e5:.2f} lakh** across the "
        f"treatment arm and dragged down full-day profit per customer (**₹{all_day_diff:+.2f}**, guardrail breached). "
        f"Average baskets stayed flat (**₹{basket['free_delivery']:.0f}** free vs. **₹{basket['control']:.0f}** paid), "
        f"night trial conversion never moved (**{tried['free_delivery']:.1%}** vs. **{tried['control']:.1%}**, p = 0.38), "
        f"and the launch-week order surge decayed **87.9%** to zero by Week 16:"
    )

    zero_lift = alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(
        strokeDash=[4, 4], color="#94a3b8"
    ).encode(y="y:Q")
    lift_area = alt.Chart(lift).mark_area(
        color="#3b82f6", opacity=0.14
    ).encode(
        x=alt.X("week:O", title="Experiment Week (Launch = Week 9)", axis=alt.Axis(labelAngle=0)),
        y=alt.Y("lift:Q", title="Weekly Night Order Lift vs. Paid Control (%)"),
    )
    lift_line = alt.Chart(lift).mark_line(
        color="#3b82f6", strokeWidth=2.5, point=alt.OverlayMarkDef(size=70, filled=True)
    ).encode(
        x=alt.X("week:O", axis=alt.Axis(labelAngle=0)),
        y="lift:Q",
        tooltip=[
            alt.Tooltip("week:O", title="Week"),
            alt.Tooltip("ctl_ord:Q", title="Paid Orders / User", format=".4f"),
            alt.Tooltip("trt_ord:Q", title="Free Orders / User", format=".4f"),
            alt.Tooltip("lift:Q", title="Order Lift (%)", format="+.2f"),
        ],
    )
    lift_text = alt.Chart(lift).mark_text(
        dy=-12, fontSize=11, fontWeight="bold", color="#60a5fa"
    ).encode(
        x="week:O", y="lift:Q", text="label:N"
    )
    st.altair_chart(
        (zero_lift + lift_area + lift_line + lift_text).properties(height=280),
        width="stretch",
    )

    with st.expander("Statistical Audit & Methodology (SRM, 95% CIs, Guardrails, MOV Feasibility)"):
        st.markdown(
            """
            * **Randomization Integrity (PASS):** 42,000 assigned users (`20,902` Control / `21,098` Free Delivery; SRM $\\chi^2 = 0.9147$, $p = 0.3389$). Zero pre-launch night orders; Weeks 1–8 balance clean on orders/user ($p = 0.83$), GMV/user ($p = 0.53$), and city mix ($p = 0.49$).
            * **Primary Metric — Night CM1/User (FAIL):** Dropped **−₹12.73 (−33.1%)**, Welch $t = -15.48, p < 0.0001$, 95% CI `[−₹14.35, −₹11.12]` (5,000-resample bootstrap `[−₹14.30, −₹11.15]`). Statistically negative in all four cities ($p < 0.0001$).
            * **Guardrail — All-Hours CM1/User (FAIL):** Dropped **−₹7.75** (`₹362.12 → ₹354.37`, $p = 0.0140$, 95% CI `[−₹13.93, −₹1.57]`). Daytime orders/user stayed flat ($p = 0.28$).
            * **Novelty Decay (TRIGGERED):** Weekly order lift dropped **87.9%** from Early (Wks 9–10) to Late (Wks 15–16) ($t = -7.63, p < 0.0001$; trend slope `−0.00337/wk`, $p = 0.0018$).
            * **Why MOV-Gated Free Delivery Is Secondary:** Covering a ₹25 waiver at 22% margin requires ~₹588+ baskets, yet paid night median GMV is **₹428.68**, P75 is **₹582.42**, and only **23.1%** of orders reach ₹599+. Store consolidation captures far more value.
            """
        )

    st.divider()

    # --- SECTION 3: EXECUTION ROADMAP ---
    st.subheader("3. Recommended Execution Plan & Operational Guardrails")
    r1, r2, r3 = st.columns(3)
    with r1.container(border=True):
        st.markdown("**Immediate (Week 1)**")
        st.markdown(
            "Sunset ₹0 night delivery and restore the ₹25 fee. Because Week 16 order lift was already **−0.03%**, "
            "organic demand risk is minimal while stopping ₹2.61 L / 8-week subsidy burn."
        )
    with r2.container(border=True):
        st.markdown("**4-Week Pilot (Hyderabad First)**")
        st.markdown(
            "Consolidate Hyderabad from **4 → 2 night stores** before touching Gurugram (4 → 2) or Mumbai (4 → 3). "
            f"**Hard stop-loss:** abort if 15-min on-time SLA drops (night is already **{night.on_time_10m.mean():.1%}** on a 10-min clock)."
        )
    with r3.container(border=True):
        st.markdown("**Finance Audit (Before Locking Bengaluru)**")
        st.markdown(
            "Verify actual salvage recovery on night refunds (**2.72%** vs. **1.81%** daytime). "
            "Toggle the 100% write-off switch above to see Bengaluru flip from **+₹4.88** to **−₹5.80**."
        )


orders, night_stores, users = load()

st.sidebar.header("Data Explorer Filters")
st.sidebar.caption("Filters below apply strictly to the **Data Explorer** tab.")
cities = st.sidebar.multiselect("City", CITY_ORDER, default=CITY_ORDER)
bands = st.sidebar.multiselect("Hour band (IST)", BANDS, default=BANDS)
weeks = st.sidebar.slider("Week (Night Owl launch = Week 9)", 1, 16, (9, 16))
group = st.sidebar.radio("Experiment arm", list(GROUPS), format_func=GROUPS.get)

st.title("Zippto Night Owl — Operations & Experiment Dashboard")
tab_decide, tab_explore = st.tabs(["Executive Decision", "Data Explorer"])

with tab_decide:
    render_decision_tab(orders, users)

with tab_explore:
    df = orders[
        orders.city.isin(cities)
        & orders.band.isin(bands)
        & orders.week.between(*weeks)
    ]
    if group != "All":
        df = df[df.grp == group]
    if df.empty:
        st.info("No orders match these filters. Broaden the city, hour band, or week range.")
        st.stop()

    cards = explore_metrics(df)
    for row in (cards[:3], cards[3:]):
        for col, (label, value) in zip(st.columns(3), row):
            with col.container(border=True):
                st.metric(label, value)

    # CM2: night store cost is charged for every store-night, including zero-order store-nights.
    post_weeks = max(0, weeks[1] - max(weeks[0], 9) + 1)
    stores = night_stores.city.isin(cities).sum()
    fixed = 2300 * stores * 7 * post_weeks if BANDS[0] in bands else 0
    if group != "All":
        fixed *= users[users.city.isin(cities)].experiment_group.eq(group).mean()

    left, right = st.columns(2)
    with left.container(border=True):
        st.metric(
            "CM2 / Order (Net After Night Store Overhead)",
            f"₹{(df.cm1.sum() - fixed) / len(df):,.2f}",
        )
    with right.container(border=True):
        st.metric("Like-for-Like 10-Min On-Time SLA", f"{df.on_time_10m.mean():.2%}")

    if group != "All":
        st.caption("Fixed night store cost is allocated by the selected arm's share of assigned users.")

    st.subheader("SLA Reality Check: Promised Clock vs. 10-Minute Benchmark")
    st.caption(
        "Night carries a 15-minute promise while Day carries a 10-minute promise; "
        "comparing only promised % hides the speed gap."
    )
    sla = df.assign(
        Period=df.band.eq(BANDS[0]).map({True: "Night (00–03)", False: "Day (04–23)"})
    )
    st.dataframe(
        sla.groupby("Period").agg(
            promised_minutes=("promised_minutes", "mean"),
            on_time_promised=("on_time", "mean"),
            on_time_10_min=("on_time_10m", "mean"),
        ).rename(columns={
            "promised_minutes": "Avg Promised (min)",
            "on_time_promised": "On-Time, Promised SLA",
            "on_time_10_min": "On-Time, 10-Min Clock",
        }).style.format({
            "Avg Promised (min)": "{:.1f}",
            "On-Time, Promised SLA": "{:.2%}",
            "On-Time, 10-Min Clock": "{:.2%}",
        }),
        width="stretch",
    )

    st.subheader("Weekly Trend")
    weekly = df.groupby("week").agg(
        orders=("order_id", "size"),
        gmv=("gmv", "sum"),
        aov=("gmv", "mean"),
        cm1=("cm1", "mean"),
        on_time=("on_time", lambda s: s.mean() * 100),
    ).reset_index()
    trend_map = {
        "Delivered Orders": ("orders", "Orders", ",.0f"),
        "Gross GMV (₹)": ("gmv", "Gross GMV (₹)", ",.0f"),
        "AOV (₹)": ("aov", "AOV (₹)", ",.2f"),
        "CM1 / Order (₹)": ("cm1", "CM1 / Order (₹)", ".2f"),
        "On-Time, Promised (%)": ("on_time", "On-Time (%)", ".2f"),
    }
    choice = st.selectbox("Select metric", list(trend_map))
    col_key, y_label, fmt = trend_map[choice]
    trend_chart = (
        alt.Chart(weekly)
        .mark_line(color="#3b82f6", strokeWidth=2.5, point=alt.OverlayMarkDef(size=60, filled=True))
        .encode(
            x=alt.X("week:O", title="Week", axis=alt.Axis(labelAngle=0)),
            y=alt.Y(f"{col_key}:Q", title=y_label),
            tooltip=[
                alt.Tooltip("week:O", title="Week"),
                alt.Tooltip(f"{col_key}:Q", title=y_label, format=fmt),
            ],
        )
        .properties(height=280)
    )
    st.altair_chart(trend_chart, width="stretch")

    st.subheader("Drill-Down: City → Store → Order Ledger")
    st.dataframe(breakdown(df, "city"), hide_index=True, width="stretch")

    st.markdown("**City × Hour-Band Matrix (CM1 / Order, ₹)**")
    active_cities = [c for c in CITY_ORDER if c in df.city.unique()]
    piv = df.pivot_table(index="city", columns="band", values="cm1").reindex(active_cities).round(2)
    st.dataframe(piv, width="stretch")

    d1, d2 = st.columns(2)
    city_sel = d1.selectbox("Inspect city stores", active_cities)
    in_city = df[df.city == city_sel]
    store_sel = d2.selectbox("Inspect store orders", sorted(in_city.store_id.unique()))

    st.dataframe(breakdown(in_city, "store_id"), hide_index=True, width="stretch")

    cols = [
        "order_id", "ts", "band", "gmv", "refund", "cm1",
        "delivered_minutes", "promised_minutes", "grp",
    ]
    st.caption(f"Latest 500 delivered orders for {store_sel} under active filters.")
    st.dataframe(
        in_city[in_city.store_id == store_sel]
        .nlargest(500, "ts")[cols]
        .rename(columns={
            "ts": "timestamp_ist",
            "cm1": "cm1_inr",
            "grp": "experiment_arm",
        })
        .replace({"experiment_arm": GROUPS}),
        hide_index=True,
        width="stretch",
    )
