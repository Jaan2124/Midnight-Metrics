
from pathlib import Path
import json
import sys
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Midnight Metrics",
    page_icon="🌙",
    layout="wide",
    initial_sidebar_state="expanded"
)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"

COLORS = {
    "Day": "#38BDF8",
    "Night": "#A78BFA",
    "control": "#38BDF8",
    "free_delivery": "#F59E0B"
}

st.markdown("""
<style>
.stApp {
    background-color: #0B1120;
    color: #E2E8F0;
}
[data-testid="stSidebar"] {
    background-color: #111827;
}
[data-testid="stMetric"] {
    background-color: #172033;
    border: 1px solid #293548;
    border-radius: 12px;
    padding: 18px;
}
[data-testid="stMetricValue"] {
    font-size: 22px !important;
}

[data-testid="stMetricValue"] > div {
    font-size: 22px !important;
    overflow: visible !important;
    text-overflow: clip !important;
}

[data-testid="stMetricLabel"] p {
    font-size: 12px !important;
    white-space: normal !important;
}

[data-testid="stMetric"] {
    padding: 12px !important;
}

.block-container {
    padding-left: 1.5rem !important;
    padding-right: 1.5rem !important;
    max-width: 100% !important;
}
h1, h2, h3 {
    color: #F1F5F9;
}
.block-container {
    padding-top: 2rem;
}
</style>
""", unsafe_allow_html=True)

# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

@st.cache_data
def load_data():
    orders = pd.read_parquet(
        DATA / "order_economics.parquet"
    )

    stores = pd.read_parquet(
        DATA / "store_night_economics.parquet"
    )

    experiment = pd.read_csv(
        REPORTS / "experiment_group_summary.csv"
    )

    tests = pd.read_csv(
        REPORTS / "experiment_statistical_tests.csv"
    )

    answers = pd.read_csv(
        REPORTS / "business_answers.csv"
    )

    with open(
        REPORTS / "experiment_analysis.json",
        encoding="utf-8"
    ) as f:
        audit = json.load(f)

    orders["date"] = pd.to_datetime(
        orders["date"]
    ).dt.normalize()

    stores["date"] = pd.to_datetime(
        stores["date"]
    ).dt.normalize()

    orders["period"] = (
        orders["period"].str.title()
    )

    return orders, stores, experiment, tests, answers, audit


try:
    orders, stores, experiment, tests, answers, audit = load_data()

except FileNotFoundError as e:
    st.error(f"Required data file missing: {e}")
    st.stop()


def money(value):
    if pd.isna(value):
        return "N/A"
    sign = "-" if value < 0 else ""
    return f"{sign}₹{abs(value):,.2f}"


def money_lakh(value):
    sign = "-" if value < 0 else ""
    return f"{sign}₹{abs(value)/100000:,.2f}L"


def chart(fig):
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#111827",
        plot_bgcolor="#111827",
        font_color="#E2E8F0",
        margin=dict(l=25, r=25, t=55, b=25),
        legend_title_text=""
    )

    st.plotly_chart(
        fig,
        width="stretch"
    )


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

st.sidebar.title("🌙 Midnight Metrics")
st.sidebar.caption("Zippto Night Commerce Intelligence")

page = st.sidebar.radio(
    "Navigation",
    [
        "Executive Overview",
        "Unit Economics",
        "City Intelligence",
        "Demand & Operations",
        "Experiment Analysis",
        "Business Decisions",
        "Customer Intelligence",
        "Demand Forecasting",
        "Ask Your Data AI"
    ]
)

st.sidebar.divider()

cities = st.sidebar.multiselect(
    "Select cities",
    sorted(orders["city"].unique()),
    default=sorted(orders["city"].unique())
)

launch = orders[
    orders["since_launch"]
].copy()

date_range = st.sidebar.date_input(
    "Analysis period",
    value=(
        launch["date"].min().date(),
        launch["date"].max().date()
    ),
    min_value=launch["date"].min().date(),
    max_value=launch["date"].max().date()
)

if len(date_range) != 2:
    if page in ["Executive Overview", "Unit Economics", "City Intelligence", "Demand & Operations"]:
        st.info("Select both start and end dates.")
        st.stop()
    date_range = (launch["date"].min().date(), launch["date"].max().date())

start = pd.Timestamp(date_range[0])
end = pd.Timestamp(date_range[1])

filtered = launch[
    launch["city"].isin(cities)
    & launch["date"].between(start, end)
].copy()

fixed = stores[
    stores["city"].isin(cities)
    & stores["date"].between(start, end)
].copy()

st.sidebar.divider()
st.sidebar.caption("Night: 00:00–04:00 IST")
st.sidebar.caption("Day: 04:00–24:00 IST")
st.sidebar.caption("Launch: 28 September 2026")
st.sidebar.caption("India AI Open | Round 2")

if page in [
    "Executive Overview",
    "Unit Economics",
    "City Intelligence",
    "Demand & Operations"
] and filtered.empty:
    st.warning("No orders match the selected filters.")
    st.stop()

night = filtered[
    filtered["period"].eq("Night")
]

day = filtered[
    filtered["period"].eq("Day")
]

unallocated = fixed[
    "unallocated_fixed_cost"
].sum()

total_cm = (
    filtered["contribution_margin"].sum()
    - unallocated
)

night_cm = (
    night["contribution_margin"].sum()
    - unallocated
)

day_cm = day["contribution_margin"].sum()

night_share = (
    len(night) / len(filtered) * 100
    if len(filtered) else 0
)

night_cm_order = (
    night_cm / len(night)
    if len(night) else float("nan")
)

day_cm_order = (
    day_cm / len(day)
    if len(day) else float("nan")
)


# --------------------------------------------------
# AGGREGATION
# --------------------------------------------------

def profitability(group_columns):

    result = (
        filtered.groupby(group_columns)
        .agg(
            orders=("order_id", "count"),
            gmv=("gmv", "sum"),
            net_gmv=("net_gmv", "sum"),
            revenue=("net_revenue", "sum"),
            contribution=("contribution_margin", "sum")
        )
        .reset_index()
    )

    zero_costs = fixed[
        fixed["unallocated_fixed_cost"] > 0
    ].copy()

    zero_costs["period"] = "Night"

    adjustment = (
        zero_costs.groupby(group_columns)[
            "unallocated_fixed_cost"
        ]
        .sum()
        .reset_index()
    )

    result = result.merge(
        adjustment,
        on=group_columns,
        how="outer"
    )

    numeric = [
        "orders", "gmv", "net_gmv",
        "revenue", "contribution",
        "unallocated_fixed_cost"
    ]

    result[numeric] = result[numeric].fillna(0)

    result["contribution"] -= (
        result["unallocated_fixed_cost"]
    )

    result["cm_per_order"] = (
        result["contribution"]
        / result["orders"].replace(0, float("nan"))
    )

    return result


# --------------------------------------------------
# EXECUTIVE OVERVIEW
# --------------------------------------------------

if page == "Executive Overview":

    st.title("🌙 Midnight Metrics")
    st.subheader("Are late-night orders making or losing money?")

    st.caption(
        "Executive performance overview | "
        "Delivered orders since launch"
    )

    a, b, c, d = st.columns(4)

    a.metric(
        "Delivered Orders",
        f"{len(filtered):,}"
    )

    b.metric(
        "Net GMV",
        money_lakh(filtered["net_gmv"].sum())
    )

    c.metric(
        "Night Order Share",
        f"{night_share:.2f}%"
    )

    d.metric(
        "Total Contribution",
        money_lakh(total_cm)
    )

    a, b, c, d = st.columns(4)

    a.metric("Night Orders", f"{len(night):,}")
    b.metric("Night Contribution", money_lakh(night_cm))
    c.metric("Day CM / Order", money(day_cm_order))
    d.metric("Night CM / Order", money(night_cm_order))

    if night_cm < 0:
        st.warning(
            "Night operations are loss-making "
            "within the selected scope."
        )
    elif night_cm > 0:
        st.success(
            "Night operations are profitable "
            "within the selected scope."
        )

    summary = profitability(["period"])

    left, right = st.columns(2)

    with left:
        fig = px.pie(
            summary,
            names="period",
            values="orders",
            hole=0.65,
            title="Day vs Night Order Share",
            color="period",
            color_discrete_map=COLORS
        )
        chart(fig)

    with right:
        fig = px.bar(
            summary,
            x="period",
            y="contribution",
            color="period",
            title="Total Contribution Margin",
            color_discrete_map=COLORS,
            labels={"contribution": "Contribution (₹)"}
        )
        chart(fig)

    daily = profitability(["date", "period"])

    fig = px.line(
        daily,
        x="date",
        y="contribution",
        color="period",
        color_discrete_map=COLORS,
        title="Daily Contribution Margin",
        labels={"contribution": "Contribution (₹)"}
    )

    fig.add_hline(y=0, line_dash="dash")
    chart(fig)


# --------------------------------------------------
# UNIT ECONOMICS
# --------------------------------------------------

elif page == "Unit Economics":

    st.title("Unit Economics")
    st.caption("Revenue, cost structure and profitability")

    summary = profitability(["period"])

    fig = px.bar(
        summary,
        x="period",
        y="cm_per_order",
        color="period",
        color_discrete_map=COLORS,
        title="Contribution Margin per Order",
        labels={"cm_per_order": "CM per order (₹)"}
    )

    fig.add_hline(y=0, line_dash="dash")
    chart(fig)

    selected_period = st.radio(
        "Waterfall analysis",
        ["Night", "Day"],
        horizontal=True
    )

    subset = filtered[
        filtered["period"].eq(selected_period)
    ]

    revenue = subset["net_revenue"].sum()
    rider = subset["rider_cost_per_order"].sum()
    packaging = subset["packaging_cost"].sum()
    store_cost = subset["night_store_cost"].sum()

    if selected_period == "Night":
        store_cost += unallocated

    fig = go.Figure(
        go.Waterfall(
            measure=[
                "absolute",
                "relative",
                "relative",
                "relative",
                "total"
            ],
            x=[
                "Net Revenue",
                "Rider Cost",
                "Packaging",
                "Store Cost",
                "Contribution"
            ],
            y=[
                revenue,
                -rider,
                -packaging,
                -store_cost,
                0
            ],
            increasing={
                "marker": {"color": "#22C55E"}
            },
            decreasing={
                "marker": {"color": "#EF4444"}
            },
            totals={
                "marker": {"color": "#A78BFA"}
            }
        )
    )

    fig.update_layout(
        title=f"{selected_period} Revenue-to-Profit Waterfall",
        yaxis_title="Amount (₹)"
    )

    chart(fig)

    st.subheader("Fixed Cost Reconciliation")

    a, b, c = st.columns(3)

    a.metric(
        "Store Nights",
        f"{len(fixed):,}"
    )

    b.metric(
        "Total Fixed Costs",
        money_lakh(fixed["fixed_cost"].sum())
    )

    c.metric(
        "Zero-order Store Nights",
        int(fixed["zero_order_night"].sum())
    )

    st.dataframe(
        summary.round(2),
        width="stretch",
        hide_index=True
    )

    st.caption(
        "Net revenue follows the supplied cost sheet. "
        "Refunds are reported separately in net GMV."
    )


# --------------------------------------------------
# CITY INTELLIGENCE
# --------------------------------------------------

elif page == "City Intelligence":

    st.title("City Intelligence")

    city_summary = profitability(
        ["city", "period"]
    )

    night_city = city_summary[
        city_summary["period"].eq("Night")
    ].sort_values("cm_per_order")

    if night_city.empty:
        st.info("No night orders or night costs in scope.")
    else:
        ranked = night_city.dropna(
            subset=["cm_per_order"]
        )

        if not ranked.empty:
            worst = ranked.iloc[0]

            a, b = st.columns(2)

            a.metric(
                "Lowest Night CM / Order",
                worst["city"]
            )

            b.metric(
                "Contribution per Order",
                money(worst["cm_per_order"])
            )

        fig = px.bar(
            night_city,
            x="city",
            y="cm_per_order",
            color="cm_per_order",
            color_continuous_scale="RdYlGn",
            title="Night Profitability by City",
            labels={"cm_per_order": "CM per order (₹)"}
        )

        fig.add_hline(y=0, line_dash="dash")
        chart(fig)

    fig = px.bar(
        city_summary,
        x="city",
        y="contribution",
        color="period",
        barmode="group",
        color_discrete_map=COLORS,
        title="City-wise Day and Night Contribution",
        labels={"contribution": "Contribution (₹)"}
    )

    chart(fig)

    st.dataframe(
        city_summary.round(2),
        width="stretch",
        hide_index=True
    )

    st.download_button(
        "Download City Profitability",
        city_summary.to_csv(index=False),
        "city_profitability_filtered.csv",
        "text/csv"
    )


# --------------------------------------------------
# DEMAND AND OPERATIONS
# --------------------------------------------------

elif page == "Demand & Operations":

    st.title("Demand & Operations")

    a, b, c = st.columns(3)

    a.metric(
        "Average Order Value",
        money(filtered["gmv"].mean())
    )

    b.metric(
        "On-time Delivery",
        f'{filtered["on_time"].mean()*100:.2f}%'
    )

    refund_rate = (
        filtered["refund_amount"].sum()
        / filtered["gmv"].sum() * 100
        if filtered["gmv"].sum() else 0
    )

    c.metric(
        "Refunded GMV",
        f"{refund_rate:.2f}%"
    )

    hourly = (
        filtered.groupby("hour")
        .size()
        .reindex(range(24), fill_value=0)
        .reset_index(name="orders")
    )

    hourly["period"] = hourly["hour"].apply(
        lambda h: "Night" if h < 4 else "Day"
    )

    fig = px.bar(
        hourly,
        x="hour",
        y="orders",
        color="period",
        color_discrete_map=COLORS,
        title="Hourly Order Demand"
    )

    fig.update_xaxes(dtick=1)
    chart(fig)

    daily = (
        filtered.groupby(["date", "period"])
        .size()
        .reset_index(name="orders")
    )

    fig = px.line(
        daily,
        x="date",
        y="orders",
        color="period",
        color_discrete_map=COLORS,
        title="Daily Demand Trends"
    )

    chart(fig)

    operations = (
        filtered.groupby("period")
        .agg(
            orders=("order_id", "count"),
            aov=("gmv", "mean"),
            gmv=("gmv", "sum"),
            refunds=("refund_amount", "sum"),
            on_time=("on_time", "mean")
        )
        .reset_index()
    )

    operations["on_time_pct"] = (
        operations["on_time"] * 100
    )

    operations["refund_rate_pct"] = (
        operations["refunds"]
        / operations["gmv"] * 100
    )

    left, right = st.columns(2)

    with left:
        fig = px.bar(
            operations,
            x="period",
            y="on_time_pct",
            color="period",
            color_discrete_map=COLORS,
            title="On-time Delivery Rate (%)"
        )
        chart(fig)

    with right:
        fig = px.bar(
            operations,
            x="period",
            y="refund_rate_pct",
            color="period",
            color_discrete_map=COLORS,
            title="Refund Rate (%)"
        )
        chart(fig)


# --------------------------------------------------
# EXPERIMENT ANALYSIS
# --------------------------------------------------

elif page == "Experiment Analysis":

    st.title("A/B Experiment Analysis")

    st.info(
        "Full experiment population: 42,000 assigned "
        "customers. City and date filters do not "
        "change these experiment results."
    )

    a, b, c, d = st.columns(4)

    a.metric(
        "Demand Lift",
        f'{audit["night_demand_lift_pct"]:.2f}%'
    )

    b.metric(
        "Incremental Orders",
        f'{audit["incremental_night_orders"]:,.0f}'
    )

    c.metric(
        "Incremental Night Variable CM",
        money_lakh(
            audit["estimated_incremental_variable_night_cm"]
        )
    )

    d.metric(
        "SRM p-value",
        f'{audit["srm_p_value"]:.4f}'
    )

    left, right = st.columns(2)

    with left:
        fig = px.bar(
            experiment,
            x="experiment_group",
            y="night_orders_per_user",
            color="experiment_group",
            color_discrete_map=COLORS,
            title="Night Orders per Assigned User"
        )

        chart(fig)

    with right:
        fig = px.bar(
            experiment,
            x="experiment_group",
            y="night_cm_per_user",
            color="experiment_group",
            color_discrete_map=COLORS,
            title="Night CM per Assigned User"
        )

        chart(fig)

    st.subheader("Treatment Effect and 95% Confidence Intervals")

    selected_metrics = st.multiselect(
        "Select metrics",
        tests["metric"].tolist(),
        default=["night_orders"]
    )

    effects = tests[
        tests["metric"].isin(selected_metrics)
    ].copy()

    if not effects.empty:

        effects["upper_error"] = (
            effects["ci_95_upper"]
            - effects["absolute_difference"]
        )

        effects["lower_error"] = (
            effects["absolute_difference"]
            - effects["ci_95_lower"]
        )

        fig = px.scatter(
            effects,
            x="absolute_difference",
            y="metric",
            error_x="upper_error",
            error_x_minus="lower_error",
            title="Treatment minus Control"
        )

        fig.add_vline(
            x=0,
            line_dash="dash"
        )

        chart(fig)

        st.caption(
            "Metrics have different units. "
            "Select one metric at a time for "
            "the clearest comparison."
        )

    st.subheader("Statistical Test Results")

    st.dataframe(
        tests,
        width="stretch",
        hide_index=True
    )

    st.caption(
        "SRM assumes 50:50 allocation. "
        "Secondary tests are exploratory and "
        "not adjusted for multiple comparisons."
    )

    st.warning(audit["recommendation"])

elif page == "Business Decisions":

    st.title("Business Decisions")

    st.caption(
        "Full experiment and business-question results; "
        "sidebar filters do not apply to this page."
    )

    st.error(
        "Recommendation: Do not expand "
        "blanket free delivery."
    )

    a, b, c = st.columns(3)

    a.metric(
        "Night Network Contribution",
        money_lakh(audit["network_night_cm"])
    )

    b.metric(
        "Experiment Demand Lift",
        f'{audit["night_demand_lift_pct"]:.2f}%'
    )

    c.metric(
        "Incremental Total CM",
        money_lakh(
            audit["estimated_incremental_total_cm"]
        )
    )

    st.subheader("Recommended Actions")

    st.markdown("""
    1. Replace blanket free delivery with targeted offers.
    2. Test minimum basket-value requirements.
    3. Review operating costs in Hyderabad and Gurugram.
    4. Test city-specific delivery pricing.
    5. Monitor contribution margin per assigned customer.
    6. Validate profitability before expanding night operations.
    """)

    st.subheader("12 Business Questions")

    for _, row in answers.iterrows():

        with st.expander(
            f'Q{row["question_number"]}: '
            f'{row["question"]}'
        ):

            st.write(row["answer"])

            st.code(
                str(row["sql_query"]),
                language="sql"
            )

    st.download_button(
        "Download Business Answers",
        answers.to_csv(index=False),
        "business_answers.csv",
        "text/csv"
    )

    st.download_button(
        "Download Experiment Results",
        tests.to_csv(index=False),
        "experiment_statistical_tests.csv",
        "text/csv"
    )



# --------------------------------------------------
# BONUS 1: CUSTOMER INTELLIGENCE
# --------------------------------------------------

elif page == "Customer Intelligence":
    st.title("Customer Intelligence")
    st.info("Full post-launch assigned population (28 Sep–22 Nov 2026). Sidebar filters do not apply.")
    try:
        segments = pd.read_csv(REPORTS / "customer_segments.csv")
        daytime = pd.read_csv(REPORTS / "daytime_experiment_summary.csv")
        daytime_tests = pd.read_csv(REPORTS / "daytime_statistical_tests.csv")
        city_day = pd.read_csv(REPORTS / "daytime_city_summary.csv")
    except FileNotFoundError:
        st.error("Run python src/daytime_analysis.py to generate the required reports.")
        st.stop()

    counts = segments.set_index("segment")["customer_count"]
    dual = counts.get("Day and Night", 0)
    night_customers = dual + counts.get("Night Only", 0)
    a, b, c, d = st.columns(4)
    a.metric("Assigned Customers", f"{counts.sum():,}")
    b.metric("Day & Night Customers", f"{dual:,}")
    c.metric("Night Customers Also Active by Day", f"{dual/night_customers:.2%}" if night_customers else "N/A")
    d.metric("Day Contribution", money_lakh(segments["day_cm"].sum()))
    left, right = st.columns(2)
    with left:
        chart(px.pie(segments, names="segment", values="customer_count", hole=.55, title="Customer Segments"))
    with right:
        chart(px.bar(segments, x="segment", y=["day_cm", "night_cm"], barmode="group", title="Contribution by Customer Segment", labels={"value":"Contribution (₹)", "variable":"Period"}))
    st.dataframe(segments.round(2), hide_index=True, width="stretch")
    st.subheader("Daytime Experiment Spillover")
    left, right = st.columns(2)
    with left:
        chart(px.bar(daytime, x="experiment_group", y="day_orders_per_customer", color="experiment_group", color_discrete_map=COLORS, title="Day Orders per Assigned Customer"))
    with right:
        chart(px.bar(daytime, x="experiment_group", y="day_cm_per_customer", color="experiment_group", color_discrete_map=COLORS, title="Day CM per Assigned Customer (₹)"))
    st.dataframe(daytime_tests, hide_index=True, width="stretch")
    st.caption("Exploratory tests; non-significance does not establish absence of an effect. Post-launch segments are descriptive, not causal targeting groups.")
    st.subheader("Daytime City Performance")
    chart(px.bar(city_day, x="city", y="total_cm", title="Daytime Contribution by City", labels={"total_cm":"Contribution (₹)"}))
    st.dataframe(city_day.round(2), hide_index=True, width="stretch")
    st.download_button("Download Customer Segments", segments.to_csv(index=False), "customer_segments.csv", "text/csv")

# --------------------------------------------------
# BONUS 2: DEMAND FORECASTING
# --------------------------------------------------

elif page == "Demand Forecasting":
    st.title("Night Demand Forecasting")
    st.info("Network-wide forecast after the dataset cutoff (22 Nov 2026). Sidebar filters do not apply. Forecast values are estimates, not observed demand.")
    try:
        historical = pd.read_csv(REPORTS / "historical_night_demand.csv", parse_dates=["date"])
        future = pd.read_csv(REPORTS / "night_demand_forecast.csv", parse_dates=["date"])
        weekly = pd.read_csv(REPORTS / "weekly_demand_forecast.csv")
        evaluation = pd.read_csv(REPORTS / "forecast_model_evaluation.csv")
        forecast = json.loads((REPORTS / "forecast_summary.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        st.error("Run python src/demand_forecasting.py to generate the required reports.")
        st.stop()
    a, b, c, d = st.columns(4)
    a.metric("Selected Model", forecast["selected_model"])
    b.metric("28-day Forecast Orders", f'{forecast["forecast_total_orders"]:,}')
    c.metric("Estimated Contribution", money_lakh(forecast["estimated_total_contribution"]))
    d.metric("Daily Night Break-even", f'{forecast["daily_break_even_orders"]:,}')
    fig = go.Figure()
    fig.add_scatter(x=historical["date"], y=historical["orders"], name="Historical", line=dict(color="#38BDF8"))
    fig.add_scatter(x=future["date"], y=future["forecast_orders"], name="Forecast", line=dict(color="#A78BFA", dash="dash"))
    fig.add_hline(y=forecast["daily_break_even_orders"], line_dash="dot", annotation_text="Break-even target")
    fig.update_layout(title="Historical and Forecast Night Demand", yaxis_title="Orders per night")
    chart(fig)
    left, right = st.columns(2)
    with left:
        chart(px.bar(weekly, x="forecast_week", y="forecast_orders", title="Weekly Forecast Orders"))
    with right:
        chart(px.bar(weekly, x="forecast_week", y="estimated_contribution", title="Estimated Weekly Contribution (₹)"))
    st.dataframe(weekly, hide_index=True, width="stretch")
    st.subheader("Model Validation")
    st.dataframe(evaluation, hide_index=True, width="stretch")
    st.caption("42 training days, 14 recursive validation days; selected by lowest validation MAE. No calibrated prediction intervals or independent test period.")
    st.subheader("Break-even Scenario")
    fixed_cost = st.number_input("Daily night fixed cost (₹)", min_value=0.0, value=float(forecast["daily_fixed_cost"]))
    variable_cm = st.number_input("Variable CM per night order (₹)", min_value=0.01, value=float(forecast["variable_cm_per_order"]))
    import math
    target = math.ceil(fixed_cost / variable_cm)
    projected = forecast["forecast_total_orders"] * variable_cm - forecast["forecast_days"] * fixed_cost
    a, b = st.columns(2)
    a.metric("Scenario Break-even Orders / Night", f"{target:,}")
    b.metric("Scenario 28-day Contribution", money_lakh(projected))
    st.caption("Sensitivity scenario only; demand is held constant and costs are assumed unchanged within each scenario.")
    st.download_button("Download Daily Forecast", future.to_csv(index=False), "night_demand_forecast.csv", "text/csv")

# --------------------------------------------------
# BONUS 3: ASK YOUR DATA AI
# --------------------------------------------------

elif page == "Ask Your Data AI":
    st.title("Ask Your Data AI")
    st.info("Answers use project reports, not live raw-data queries. Sidebar filters do not apply. Verify financial and statistical interpretations against the cited reports.")
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    try:
        from src.ai_chatbot import ask_data
    except ImportError:
        st.error("Chatbot dependencies are missing. Install requirements.txt and check src/ai_chatbot.py.")
        st.stop()
    st.caption("Groq-powered report retrieval. Questions and selected report excerpts are sent to Groq for generative answers. Do not enter private information or credentials.")
    if "mm_chat_history" not in st.session_state:
        st.session_state.mm_chat_history = []
    if st.button("Clear conversation"):
        st.session_state.mm_chat_history = []
        st.rerun()
    for message in st.session_state.mm_chat_history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
    examples = ["How many delivered orders are in the dataset?", "Which city has the worst night CM per order?", "Did free delivery improve profitability?", "How many night orders per day are needed to break even?"]
    example = st.selectbox("Example questions", ["Choose a question"] + examples)
    clicked = st.button("Ask selected question", disabled=example == "Choose a question")
    typed = st.chat_input("Ask a standalone business question", max_chars=2000)
    question = typed or (example if clicked else None)
    if question:
        st.session_state.mm_chat_history.append({"role":"user", "content":question})
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            with st.spinner("Retrieving analytical evidence..."):
                try:
                    answer = ask_data(question)
                except Exception as exc:
                    status = getattr(exc, "status_code", None)
                    if status in (413, 429):
                        answer = "Groq token or rate limit reached. Wait before retrying."
                    else:
                        answer = "Unable to answer. Check the local API configuration, reports and connectivity."
                st.markdown(answer)
        st.session_state.mm_chat_history.append({"role":"assistant", "content":answer})
    st.caption("Conversation history is displayed locally; each question is answered independently. AI outputs may contain errors.")


st.divider()

st.caption(
    "MIDNIGHT METRICS | India AI Open 2026 | "
    "Developed by Janani G"
)
