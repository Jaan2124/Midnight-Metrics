
from pathlib import Path
import json
import math
import base64
import sys
import html
import subprocess
import tempfile
import zipfile
import shutil
import urllib.request
import traceback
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


# Cloud deployment: derive the same data from the official competition archive.
RAW = ROOT / "data" / "raw"
DATASET_URL = (
    "https://d2ufls9ug2ki79.cloudfront.net/uploaded/"
    "1797833337810-zippto_night_owl_v1.1.zip"
)
REQUIRED_RAW = (
    "orders.csv",
    "customers.csv",
    "stores.csv",
    "riders.csv",
    "experiment_assignment.csv",
    "cost_sheet.json",
    "cost_rider_by_hour.csv",
)
REQUIRED_PROCESSED = (
    "order_economics.parquet",
    "store_night_economics.parquet",
)
MAX_DOWNLOAD_BYTES = 128 * 1024 * 1024
MAX_EXTRACT_BYTES = 512 * 1024 * 1024


def _data_file_ready(path):
    return path.is_file() and path.stat().st_size > 0


def ensure_dashboard_data():
    """Prepare the same local files on a fresh deployment; never publish raw data."""
    processed = [DATA / name for name in REQUIRED_PROCESSED]
    assignment = RAW / "experiment_assignment.csv"

    # Local runs with data already prepared need neither network nor subprocesses.
    if all(_data_file_ready(p) for p in [*processed, assignment]):
        return

    RAW.mkdir(parents=True, exist_ok=True)
    DATA.mkdir(parents=True, exist_ok=True)

    if not all(_data_file_ready(RAW / name) for name in REQUIRED_RAW):
        # Stage the archive and all required members before installing them.
        # Copy only known basenames; do not extract arbitrary ZIP paths.
        with tempfile.TemporaryDirectory(prefix="midnight-data-", dir=RAW) as temp:
            staging = Path(temp)
            archive_path = staging / "dataset.zip"
            request = urllib.request.Request(
                DATASET_URL, headers={"User-Agent": "Midnight-Metrics/1.0"}
            )
            downloaded = 0
            with urllib.request.urlopen(request, timeout=120) as response:
                with archive_path.open("wb") as output:
                    while chunk := response.read(1024 * 1024):
                        downloaded += len(chunk)
                        if downloaded > MAX_DOWNLOAD_BYTES:
                            raise RuntimeError("Official dataset archive exceeds the download limit.")
                        output.write(chunk)

            with zipfile.ZipFile(archive_path) as archive:
                selected = {}
                for filename in REQUIRED_RAW:
                    members = [
                        member for member in archive.infolist()
                        if not member.is_dir()
                        and member.filename.replace("\\", "/").rsplit("/", 1)[-1] == filename
                    ]
                    if len(members) != 1 or members[0].file_size <= 0:
                        raise RuntimeError(f"Unexpected official dataset member: {filename}")
                    selected[filename] = members[0]
                if sum(member.file_size for member in selected.values()) > MAX_EXTRACT_BYTES:
                    raise RuntimeError("Official dataset exceeds the extraction limit.")

                for filename, member in selected.items():
                    with archive.open(member) as source, (staging / filename).open("wb") as output:
                        shutil.copyfileobj(source, output)

            # Leave any existing nonempty local input files untouched.
            for filename in REQUIRED_RAW:
                target = RAW / filename
                if not _data_file_ready(target):
                    (staging / filename).replace(target)

    # Execute the committed, tested transformations in dependency order.
    # Do not run the entire analytical pipeline or require the Groq API here.
    missing_before = [path for path in processed if not _data_file_ready(path)]
    try:
        for script in ("data_cleaning.py", "unit_economics.py"):
            subprocess.run(
                [sys.executable, str(ROOT / "src" / script)],
                cwd=ROOT,
                check=True,
                timeout=300,
            )
        if not all(_data_file_ready(path) for path in processed):
            raise RuntimeError("The analytical pipeline did not produce the required dashboard files.")
    except Exception:
        # Avoid using partially created new outputs if preparation failed.
        for path in missing_before:
            path.unlink(missing_ok=True)
        raise


COLORS = {
    "Day": "#60DCC5",
    "Night": "#A78BFA",
    "control": "#60DCC5",
    "free_delivery": "#A78BFA"
}

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600;700&family=Inter:wght@400;500;600;700&family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap');
.stApp {background:#111318;color:#F1F5F9;font-family:Inter,sans-serif;}
[data-testid="stHeader"] {background:#111318;}
[data-testid="stSidebar"] {background:#171922;border-right:1px solid #2C303C;}
[data-testid="stSidebar"] [role="radiogroup"] {gap:5px;}
[data-testid="stSidebar"] [role="radiogroup"] label {padding:7px 8px;border-radius:7px;}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {background:#30264D;}
h1,h2,h3 {font-family:'Plus Jakarta Sans',Inter,sans-serif!important;letter-spacing:-.035em;color:#F1F5F9;}
[data-testid="stMetric"] {background:#1B1E27;border:1px solid #2C303C;border-radius:12px;padding:13px;min-height:92px;}
[data-testid="stMetricValue"] > div {font-family:Geist,Inter,sans-serif!important;font-size:clamp(17px,1.7vw,27px)!important;white-space:normal;overflow-wrap:anywhere;}
[data-testid="stMetricLabel"] p {font-size:12px!important;white-space:normal!important;color:#AAB5C8;}
.block-container {padding:2.8rem 1.5rem 1rem;max-width:1600px;}
[data-testid="stVerticalBlock"] {gap:.75rem;}
[data-testid="stPlotlyChart"] {background:#1B1E27;border:1px solid #2C303C;border-radius:12px;padding:5px;}
.mm-brand {display:flex;align-items:center;gap:10px;margin:8px 0 16px;}
.mm-brand strong {font-family:'Plus Jakarta Sans',sans-serif;font-size:19px;letter-spacing:-.8px;}
.mm-brand small {display:block;color:#94A3B8;font-size:9px;letter-spacing:1px;}
.mm-kicker {font:600 11px Inter,sans-serif;color:#A78BFA;letter-spacing:2px;text-transform:uppercase;}
.mm-hero {padding:16px 20px;background:linear-gradient(115deg,#24203A,#1B1E27 70%);border:1px solid #38304F;border-radius:12px;margin-bottom:8px;}
.mm-hero h2 {font-size:25px;margin:4px 0;}
.mm-hero p {color:#AAB5C8;font-size:13px;margin:0;}

.st-key-mm_floating_copilot {position:fixed!important;bottom:24px;right:24px;width:64px!important;z-index:999;}
.st-key-mm_floating_copilot [data-testid="stPopoverButton"] {width:64px;height:64px;border-radius:50%;background:#242037 url("data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCA0OCA0OCI+PHBhdGggZD0iTTI1IDMgQTIxIDIxIDAgMSAwIDQ1IDMxIEExOCAxOCAwIDAgMSAyNSAzWiIgZmlsbD0iI0E3OEJGQSIvPjxwYXRoIGQ9Ik0yMiAzMFYyMyBNMzAgMzBWMTcgTTM4IDMwVjEwIiBzdHJva2U9IiM2MERDQzUiIHN0cm9rZS13aWR0aD0iNCIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIi8+PC9zdmc+") center/42px no-repeat;border:1px solid #A78BFA;box-shadow:0 6px 24px #0008;}
.st-key-mm_floating_copilot [data-testid="stPopoverButton"] > * {opacity:0;}
.st-key-mm_floating_copilot [data-testid="stPopoverButton"]:focus-visible {outline:3px solid #60DCC5;}
[data-testid="stPopoverBody"]:has(.st-key-mm_chat_panel) {width:min(420px,calc(100vw - 32px))!important;min-width:min(380px,calc(100vw - 32px))!important;max-width:calc(100vw - 32px)!important;max-height:78vh;overflow:auto;}
 .block-container {padding-bottom:6rem;}
.mm-insight {border-left:3px solid #A78BFA;background:#1B1E27;padding:12px 16px;border-radius:8px;margin:6px 0;color:#E2E8F0;}
.mm-insight strong {color:#A78BFA;}
.st-key-mm_chat_panel [data-testid="stChatMessage"] {background:#1B1E27;border-radius:10px;padding:9px;}
.st-key-mm_chat_panel [data-testid="stChatMessage"] p {font-size:13px;line-height:1.5;}
.st-key-mm_chat_panel [data-testid="stCaptionContainer"] {font-size:11px;}

</style>
""", unsafe_allow_html=True)

# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

# Share one read-only base dataset across sessions. Do not mutate cached frames
# after this loader returns; user filters operate on separate selections.
@st.cache_resource
def load_data():
    ensure_dashboard_data()

    # All interactive order metrics use post-launch delivered orders.
    # Full 16-week Q1 remains in the independently generated answer table.
    # Project only columns used by the dashboard; preserve monetary precision.
    order_columns = [
        "order_id", "customer_id", "store_id", "city", "date", "hour",
        "period", "since_launch", "gmv", "net_gmv", "refund_amount",
        "on_time", "net_revenue", "rider_cost_per_order", "packaging_cost",
        "night_store_cost", "cm_before_fixed", "contribution_margin",
    ]
    orders = pd.read_parquet(
        DATA / "order_economics.parquet",
        columns=order_columns,
        filters=[("since_launch", "==", True)],
    )

    stores = pd.read_parquet(
        DATA / "store_night_economics.parquet",
        columns=["store_id", "city", "date", "fixed_cost",
                 "zero_order_night", "unallocated_fixed_cost"],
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

    # Arrow-backed strings avoid one Python object per repeated identifier.
    for col in ("order_id", "customer_id", "store_id", "city", "period"):
        orders[col] = orders[col].astype("string[pyarrow]")
    for col in ("store_id", "city"):
        stores[col] = stores[col].astype("string[pyarrow]")

    assignments = pd.read_csv(
        ROOT / "data" / "raw" / "experiment_assignment.csv",
        usecols=["customer_id", "experiment_group"],
        dtype={"customer_id": "string[pyarrow]", "experiment_group": "string[pyarrow]"},
    )
    # Mapping is equivalent to the original validated many-to-one left join
    # but avoids building a second wide order table.
    if not assignments["customer_id"].is_unique:
        raise ValueError("Duplicate experiment assignments")
    orders["experiment_group"] = orders["customer_id"].map(
        assignments.set_index("customer_id")["experiment_group"]
    ).astype("string[pyarrow]")
    orders["hour_band"] = pd.cut(
        orders.hour, [0, 4, 6, 22, 24], right=False,
        labels=["Midnight (00-04)", "Early Morning (04-06)",
                "Daytime (06-22)", "Late Evening (22-24)"],
    ).astype("string[pyarrow]")
    orders["experiment_week"] = (orders.date - pd.Timestamp("2026-09-28")).dt.days // 7 + 1
    return orders, stores, experiment, tests, answers, audit


try:
    orders, stores, experiment, tests, answers, audit = load_data()

except Exception:
    # Keep the full diagnostic in deployment logs, not in the public interface.
    traceback.print_exc()
    st.error("Dashboard data could not be prepared or loaded. Please retry or check the deployment logs.")
    st.stop()


def money(value):
    if pd.isna(value):
        return "N/A"
    sign = "-" if value < 0 else ""
    return f"{sign}₹{abs(value):,.2f}"


def money_lakh(value):
    sign = "-" if value < 0 else ""
    return f"{sign}₹{abs(value)/100000:,.2f}L"


def money_compact(value):
    if pd.isna(value): return "N/A"
    sign = "−" if value < 0 else ""
    if abs(value) >= 1e7: return f"{sign}₹{abs(value)/1e7:.2f} Cr"
    return money_lakh(value)


LABELS = {"period":"Period", "city":"City", "hour":"Hour (IST)", "date":"Date", "orders":"Orders", "forecast_week":"Forecast week", "forecast_orders":"Orders", "estimated_contribution":"Contribution (₹)", "night_orders_per_user":"Night orders / assigned user", "night_cm_per_user":"Night CM / assigned user (₹)", "experiment_group":"Experiment group", "absolute_difference":"Treatment − control (metric units)", "metric":"Metric", "on_time_pct":"On-time delivery (%)", "refund_rate_pct":"Refunded GMV (%)", "day_cm":"Day CM (₹)", "night_cm":"Night CM (₹)"}

def insight(title, message):
    st.markdown(f'<div class="mm-insight"><strong>{html.escape(title)}</strong><br>{html.escape(message)}</div>', unsafe_allow_html=True)

def table(frame, **kwargs):
    config = {}
    for c in frame.columns:
        label = LABELS.get(c, c.replace("_", " ").capitalize())
        if pd.api.types.is_numeric_dtype(frame[c]) and not pd.api.types.is_bool_dtype(frame[c]):
            fmt = "%.4g" if "p_value" in c else ("%d" if pd.api.types.is_integer_dtype(frame[c]) else "%.2f")
            config[c] = st.column_config.NumberColumn(label, format=fmt)
        else:
            config[c] = st.column_config.Column(label)
    st.dataframe(frame, column_config=config, **kwargs)

def chart(fig):
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="#1B1E27",
        plot_bgcolor="#1B1E27",
        font=dict(family="Inter, Arial", color="#CBD5E1", size=11),
        colorway=["#A78BFA", "#60DCC5", "#60A5FA", "#F87191"],
        height=fig.layout.height or 285,
        margin=dict(l=35, r=20, t=48, b=35),
        legend_title_text=""
    )

    for axis in ("xaxis", "yaxis"):
        obj = getattr(fig.layout, axis)
        if obj.title.text in LABELS:
            obj.title.text = LABELS[obj.title.text]
    for trace in fig.data:
        if trace.name in LABELS:
            trace.name = LABELS[trace.name]
    fig.update_xaxes(automargin=True, gridcolor="#2C303C")
    fig.update_yaxes(automargin=True, gridcolor="#2C303C")
    st.plotly_chart(
        fig,
        width="stretch"
    )


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

st.sidebar.markdown('''<div class="mm-brand"><svg width="40" height="40" viewBox="0 0 48 48"><path d="M25 3 A21 21 0 1 0 45 31 A18 18 0 0 1 25 3Z" fill="#A78BFA"/><path d="M22 30V23 M30 30V17 M38 30V10" stroke="#60DCC5" stroke-width="4" stroke-linecap="round"/></svg><div><strong>Midnight <span style="color:#A78BFA">Metrics</span></strong><small>NIGHT INTELLIGENCE</small></div></div>''', unsafe_allow_html=True)
st.sidebar.caption("Beyond Demand. Into Profitability.")

NAV = {"Executive Overview":"◈  Executive Overview", "Unit Economics":"◫  Profit DNA", "City Intelligence":"⌖  City Intelligence", "Demand & Operations":"◷  Demand & Operations", "Experiment Analysis":"⚗  Experiment Verdict", "Business Decisions":"▤  Business Decisions", "Customer Intelligence":"◎  Customer Intelligence", "Demand Forecasting":"↗  Demand Forecasting"}
page = st.sidebar.radio(
    "Workspace",
    [
        "Executive Overview",
        "Unit Economics",
        "City Intelligence",
        "Demand & Operations",
        "Experiment Analysis",
        "Business Decisions",
        "Customer Intelligence",
        "Demand Forecasting"
    ], format_func=lambda value: NAV[value]
)

st.sidebar.divider()

def reset_filters():
    # A new generation creates fresh widgets with their original defaults.
    # Clearing a widget state alone can leave its old browser value intact.
    st.session_state.mm_filter_generation += 1

if "mm_filter_generation" not in st.session_state:
    st.session_state.mm_filter_generation = 0

st.sidebar.button("Reset all filters", on_click=reset_filters)
filter_generation = st.session_state.mm_filter_generation
cities = st.sidebar.multiselect(
    "Select cities",
    sorted(orders["city"].unique()),
    default=sorted(orders["city"].unique()), key=f"mm_cities_{filter_generation}"
)

# load_data already restricts the immutable base table to the launch period.
launch = orders

date_range = st.sidebar.date_input(
    "Analysis period",
    value=(
        launch["date"].min().date(),
        launch["date"].max().date()
    ),
    min_value=launch["date"].min().date(),
    max_value=launch["date"].max().date(), key=f"mm_dates_{filter_generation}"
)

if len(date_range) != 2:
    if page in ["Executive Overview", "Unit Economics", "City Intelligence", "Demand & Operations"]:
        st.info("Select both start and end dates.")
        st.stop()
    date_range = (launch["date"].min().date(), launch["date"].max().date())

start = pd.Timestamp(date_range[0])
end = pd.Timestamp(date_range[1])

bands = ["Midnight (00-04)", "Early Morning (04-06)", "Daytime (06-22)", "Late Evening (22-24)"]
selected_bands = st.sidebar.multiselect("Hour bands", bands, default=bands, key=f"mm_bands_{filter_generation}")
weeks = st.sidebar.multiselect("Experiment weeks", list(range(1,9)), default=list(range(1,9)), key=f"mm_weeks_{filter_generation}")
groups = st.sidebar.multiselect("Experiment groups", ["control", "free_delivery"], default=["control", "free_delivery"], key=f"mm_groups_{filter_generation}")
full_groups = set(groups) == {"control", "free_delivery"}
night_selected = bands[0] in selected_bands
filtered = launch.loc[launch.city.isin(cities) & launch.date.between(start,end) & launch.hour_band.isin(selected_bands) & launch.experiment_week.isin(weeks) & launch.experiment_group.isin(groups)].copy()
fixed = stores.loc[stores.city.isin(cities) & stores.date.between(start,end) & (((stores.date-pd.Timestamp("2026-09-28")).dt.days//7+1).isin(weeks))].copy()
if not night_selected:
    fixed = fixed.iloc[0:0].copy()
if not full_groups:
    # Keep historical per-order allocations, never charge shared zero-order costs to an arm.
    fixed = fixed.iloc[0:0].copy()
if page in ["Executive Overview", "Unit Economics", "City Intelligence", "Demand & Operations"]:
    st.caption("Selected scope: " + (", ".join(cities) or "No cities") + " | " + ", ".join(selected_bands) + " | Weeks: " + ", ".join(map(str,weeks)) + " | Groups: " + ", ".join(groups))
    if not full_groups:
        st.info("Group CM retains historical per-order fixed-cost allocations; shared unallocated costs and network break-even are excluded. This is descriptive, not causal.")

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
] and filtered.empty and fixed.empty:
    st.info("No delivered orders match the selected filters. Rates and per-order metrics are undefined.")
    st.metric("Delivered orders", "0")
    st.metric("Average order value", "N/A")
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
    if len(filtered) else float("nan")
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
    zero_costs["hour_band"] = bands[0]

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

    st.markdown('''<div class="mm-hero"><div class="mm-kicker">Executive intelligence / Zippto Night Owl</div><h2>Midnight Metrics</h2><p>Are late-night orders making or losing money?</p></div>''',unsafe_allow_html=True)

    st.caption(
        "Executive performance overview | "
        "Delivered orders since launch"
    )

    daily_kpi = filtered.groupby("date").agg(orders=("order_id","size"), net_gmv=("net_gmv","sum")).reindex(pd.date_range(start,end),fill_value=0)
    a, b, c, d = st.columns(4)

    a.metric(
        "Delivered Orders",
        f"{len(filtered):,}", chart_data=daily_kpi.orders.tolist(), chart_type="line"
    )

    b.metric(
        "Net GMV",
        money_compact(filtered["net_gmv"].sum()), chart_data=daily_kpi.net_gmv.tolist(), chart_type="line"
    )

    c.metric(
        "Night Order Share",
        f"{night_share:.2f}%" if pd.notna(night_share) else "N/A"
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

    k1,k2,k3,k4 = st.columns(4)
    customer_counts = filtered.groupby("customer_id").size()
    k1.metric("Gross GMV", money_compact(filtered.gmv.sum()))
    k2.metric("Average Order Value", money(filtered.gmv.mean()))
    k3.metric("Repeat customer rate", f"{(customer_counts >= 2).mean()*100:.2f}%" if len(customer_counts) else "N/A")
    k4.metric("On-time delivery", f"{filtered.on_time.mean()*100:.2f}%" if len(filtered) else "N/A")
    st.caption("Repeat rate: customers with at least two delivered orders in the selected scope, divided by active customers in that scope.")
    st.metric("Overall CM / order", money(total_cm / len(filtered)) if len(filtered) else "N/A")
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

    if len(night):
        insight("Executive signal", f"Night orders contribute {night_share:.2f}% of selected demand and {money_compact(night_cm)} in contribution. Variable contribution is {money(night.cm_before_fixed.mean())} per night order before store fixed costs.")
    summary = profitability(["period"])

    left, middle, right = st.columns([1.15, 1, 1])
    with left:
        hourly = filtered.groupby("hour").size().reindex(range(24), fill_value=0)
        fig = go.Figure(go.Barpolar(r=hourly.values, theta=list(range(0,360,15)), width=[13]*24,
            marker_color=["#A78BFA" if h < 4 else "#60DCC5" for h in range(24)],
            customdata=list(range(24)), hovertemplate="%{customdata}:00 IST · %{r:,} orders<extra></extra>"))
        fig.update_layout(title="Night Pulse · 24-hour demand", polar=dict(bgcolor="#1B1E27", angularaxis=dict(rotation=90,direction="clockwise",tickmode="array",tickvals=list(range(0,360,45)),ticktext=[f"{h:02d}:00" for h in range(0,24,3)]),radialaxis=dict(showticklabels=False,gridcolor="#383B48")))
        chart(fig)
        st.caption("Violet: midnight–04:00 IST. Mint: daytime.")
    with middle:
        fig = px.pie(summary,names="period",values="orders",hole=.72,title="Order mix",color="period",color_discrete_map=COLORS)
        fig.update_traces(textinfo="percent",textposition="inside")
        fig.add_annotation(text=f"{night_share:.1f}%<br>Night" if pd.notna(night_share) else "N/A",x=.5,y=.5,showarrow=False,font_size=15)
        chart(fig)
    with right:
        fig = px.bar(summary,x="period",y="cm_per_order",color="period",color_discrete_map=COLORS,title="Contribution per order",labels={"cm_per_order":"INR / order"})
        fig.add_hline(y=0,line_dash="dot")
        for trace in fig.data:
            trace.marker.color = ["#F87191" if v < 0 else "#60DCC5" for v in trace.y]
            trace.texttemplate = "%{y:.2f}"
            trace.textposition = "outside"
        fig.update_layout(showlegend=False)
        chart(fig)
    left,right=st.columns([1,1])
    with left:
        city=profitability(["city","period"])
        city=city[city.period.eq("Night")].sort_values("cm_per_order")
        fig=px.bar(city,x="cm_per_order",y="city",orientation="h",title="Night city profitability",labels={"cm_per_order":"INR / order","city":""})
        fig.update_traces(marker_color=["#F87191" if v<0 else "#60DCC5" for v in city.cm_per_order])
        chart(fig)
    with right:
        days=max(1, sum(((d-pd.Timestamp("2026-09-28")).days//7+1) in weeks for d in pd.date_range(start,end)))
        variable=night["cm_before_fixed"].mean()
        daily_fixed=fixed["fixed_cost"].sum()/days
        actual=len(night)/days
        if full_groups and night_selected and pd.notna(variable) and variable>0:
            target=math.ceil(daily_fixed/variable)
            fig=go.Figure(go.Indicator(mode="number+gauge",value=actual,number={"valueformat":".0f"},gauge={"shape":"bullet","axis":{"range":[0,max(target,actual,1)*1.2]},"bar":{"color":"#A78BFA"},"threshold":{"value":target,"line":{"color":"#60DCC5","width":3}}},title={"text":"Night orders / day"}))
            fig.update_layout(title="Break-even distance",height=285)
            chart(fig)
            st.caption(f"Target: {target:,} orders/night at selected historical cost assumptions.")
        else:
            st.info("Break-even unavailable: no positive variable contribution baseline.")
    st.download_button("Export selected profitability",summary.to_csv(index=False),"profitability_filtered.csv","text/csv")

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

    st.title("Profit DNA")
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

    insight("Cost structure", f"{selected_period} revenue: {money_compact(revenue)}. Rider: {money_compact(rider)}; packaging: {money_compact(packaging)}; store fixed cost: {money_compact(store_cost)}.")
    st.subheader("Fixed Cost Reconciliation" if full_groups else "Shared fixed-cost calendar excluded for group selection")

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

    table(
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

    if not night_city.empty:
        cards = st.columns(min(4,len(night_city)))
        for i, (_, row) in enumerate(night_city.iterrows()):
            cards[i % len(cards)].metric(row.city + " · Night CM/order", money(row.cm_per_order))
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

            title="Night Profitability by City",
            labels={"cm_per_order": "CM per order (₹)"}
        )

        fig.update_traces(marker_color=["#F87191" if v < 0 else "#60DCC5" for v in night_city.cm_per_order])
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

    table(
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

    st.subheader("Hour-band profitability")
    band_summary = profitability(["city", "hour_band"])
    matrix = band_summary.pivot(index="city", columns="hour_band", values="cm_per_order").reindex(index=cities, columns=selected_bands)
    if not matrix.empty:
        chart(px.imshow(matrix, color_continuous_scale=["#F87191", "#333746", "#60DCC5"], color_continuous_midpoint=0, aspect="auto", labels={"color":"CM/order (₹)"}, title="City × hour band · CM/order"))
    st.caption("Blank cells mean no defined contribution per order. Historical fixed-cost allocations are retained.")
    table(band_summary, hide_index=True, width="stretch")
    st.download_button("Export hour-band profitability", band_summary.to_csv(index=False), "filtered_city_hour_band.csv", "text/csv")
    st.subheader("Store drill-down")
    if cities and selected_bands:
        drill_city = st.selectbox("Drill-down city", cities)
        drill_band = st.selectbox("Drill-down hour band", selected_bands)
        detail = profitability(["city", "hour_band", "store_id"])
        detail = detail.loc[detail.city.eq(drill_city) & detail.hour_band.eq(drill_band)].sort_values("cm_per_order")
        if not detail.empty:
            fig = px.bar(detail, x="store_id", y="cm_per_order", title="Store contribution per order")
            fig.update_traces(marker_color=["#F87191" if v < 0 else "#60DCC5" for v in detail.cm_per_order])
            chart(fig)
            table(detail, hide_index=True, width="stretch")
        else:
            st.info("No stores with orders or attributable costs in this selection.")


elif page == "Demand & Operations":

    if filtered.empty:
        st.info("No delivered orders in this scope; operational rates are undefined.")
        st.stop()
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

    st.subheader("Weekday × hour profitability")
    hourly_cm = filtered.assign(weekday=filtered.date.dt.day_name()).groupby(["weekday", "hour"]).agg(cm=("contribution_margin", "sum"), orders=("order_id", "size"))
    hourly_cm["cm_per_order"] = hourly_cm.cm / hourly_cm.orders
    matrix = hourly_cm["cm_per_order"].unstack().reindex(index=["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"], columns=range(24))
    chart(px.imshow(matrix, aspect="auto", color_continuous_scale=["#F87191", "#333746", "#60DCC5"], color_continuous_midpoint=0, labels={"color":"CM/order (₹)"}, title="Historical allocated CM per order"))
    st.caption("Blank cells have no orders. Zero-order store-night costs are not assigned to individual hours.")


elif page == "Experiment Analysis":

    st.title("Experiment Verdict")

    st.info(
        "Full experiment population: 42,000 assigned "
        "customers. Sidebar filters do not "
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

    insight("Experiment decision", f"Demand lift: {audit['night_demand_lift_pct']:.2f}%. Estimated incremental night variable contribution: {money_compact(audit['estimated_incremental_variable_night_cm'])}. Demand growth alone does not establish profitability.")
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

    table(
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

    st.subheader("Weekly treatment effects")
    weekly = pd.read_csv(REPORTS / "experiment_weekly_effects.csv")
    novelty = pd.read_csv(REPORTS / "experiment_novelty_effect.csv").iloc[0]
    chart(px.line(weekly, x="experiment_week", y="demand_lift_pct", markers=True, title="Relative night demand lift (%) by week"))
    for metric, low, high, title in [("demand_difference", "demand_ci_lower", "demand_ci_upper", "Night orders per assigned user"), ("variable_cm_difference", "variable_cm_ci_lower", "variable_cm_ci_upper", "Night variable CM per assigned user (₹)")]:
        effects_week = weekly.assign(upper=weekly[high]-weekly[metric], lower=weekly[metric]-weekly[low])
        fig = px.scatter(effects_week, x="experiment_week", y=metric, error_y="upper", error_y_minus="lower", title=title + " · treatment minus control (95% CI)")
        fig.add_hline(y=0, line_dash="dash")
        chart(fig)
    insight("Novelty signal", f"Early effect: {novelty.early_treatment_effect:.4f}; late: {novelty.late_treatment_effect:.4f} orders per assigned user/week. Change: {novelty.effect_change:.4f} (p={novelty.p_value:.3g}). Decline is not uniquely attributable to novelty.")
    st.caption("Weekly tests are exploratory and unadjusted. Variable CM excludes shared night fixed costs.")
    table(weekly, hide_index=True, width="stretch")
    for filename, heading in [("experiment_aov_tests.csv", "AOV inference"), ("experiment_prelaunch_balance.csv", "Pre-launch balance"), ("experiment_city_balance.csv", "City balance"), ("experiment_assignment_integrity.csv", "Assignment integrity"), ("experiment_frequency_decomposition.csv", "Frequency decomposition")]:
        with st.expander(heading):
            table(pd.read_csv(REPORTS / filename), hide_index=True, width="stretch")
    st.caption("AOV uses customer-level delta-method inference. Small standardized differences do not prove randomization; active-user frequency is descriptive.")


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
        "Incremental Total CM (excl. shared night fixed costs)",
        money_lakh(
            audit["estimated_incremental_total_cm"]
        )
    )

    st.subheader("Recommended Actions")
    l,r=st.columns(2)
    with l: insight("Priority 01 · Protect margin", "Test targeted offers and minimum basket requirements rather than blanket free delivery.")
    with r: insight("Priority 02 · Review operations", "Investigate Hyderabad and Gurugram store and rider economics before expanding.")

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
    table(segments.round(2), hide_index=True, width="stretch")
    st.subheader("Daytime Experiment Spillover")
    left, right = st.columns(2)
    with left:
        chart(px.bar(daytime, x="experiment_group", y="day_orders_per_customer", color="experiment_group", color_discrete_map=COLORS, title="Day Orders per Assigned Customer"))
    with right:
        chart(px.bar(daytime, x="experiment_group", y="day_cm_per_customer", color="experiment_group", color_discrete_map=COLORS, title="Day CM per Assigned Customer (₹)"))
    table(daytime_tests, hide_index=True, width="stretch")
    st.caption("Exploratory tests; non-significance does not establish absence of an effect. Post-launch segments are descriptive, not causal targeting groups.")
    st.subheader("Daytime City Performance")
    chart(px.bar(city_day, x="city", y="total_cm", title="Daytime Contribution by City", labels={"total_cm":"Contribution (₹)"}))
    table(city_day.round(2), hide_index=True, width="stretch")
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
    fig.add_scatter(x=historical["date"], y=historical["orders"], name="Historical", line=dict(color="#60DCC5"))
    fig.add_scatter(x=future["date"], y=future["forecast_orders"], name="Forecast", line=dict(color="#A78BFA", dash="dash"))
    fig.add_hline(y=forecast["daily_break_even_orders"], line_dash="dot", annotation_text="Break-even target")
    fig.update_layout(title="Historical and Forecast Night Demand", yaxis_title="Orders per night")
    chart(fig)
    average = forecast["forecast_total_orders"]/forecast["forecast_days"]
    insight("Forecast gap", f"Estimated {average:.0f} orders/night versus {forecast['daily_break_even_orders']} needed at unchanged costs. These are historical-cutoff projections, not observed outcomes.")
    weekly_plot = weekly.assign(week_label=weekly.forecast_week.map(lambda x:f"Week {x}"))
    left, right = st.columns(2)
    with left:
        fig = px.bar(weekly_plot, x="week_label", y="forecast_orders", title="Weekly Forecast Orders", labels={"week_label":"Week"}, text="forecast_orders")
        fig.update_traces(marker_color="#A78BFA",textposition="outside")
        chart(fig)
    with right:
        fig = px.bar(weekly_plot, x="week_label", y="estimated_contribution", title="Estimated Weekly Contribution (₹)", labels={"week_label":"Week"}, text=weekly_plot.estimated_contribution.map(money_compact))
        fig.update_traces(marker_color=["#F87191" if v<0 else "#60DCC5" for v in weekly_plot.estimated_contribution],textposition="outside")
        chart(fig)
    table(weekly, hide_index=True, width="stretch")
    st.subheader("Model Validation")
    table(evaluation, hide_index=True, width="stretch")
    st.caption("42 training days, 14 recursive validation days; selected by lowest validation MAE. No calibrated prediction intervals or independent test period.")
    st.subheader("Midnight Strategy Lab")
    fixed_cost = st.number_input("Daily night fixed cost (₹)", min_value=0.0, value=float(forecast["daily_fixed_cost"]))
    variable_cm = st.number_input("Variable CM per night order (₹)", min_value=0.01, value=float(forecast["variable_cm_per_order"]))
    scenario_orders = st.number_input("Night orders per day (scenario)", min_value=0, value=round(forecast["forecast_total_orders"]/forecast["forecast_days"]))
    target = math.ceil(fixed_cost / variable_cm)
    projected = forecast["forecast_days"] * (scenario_orders * variable_cm - fixed_cost)
    a, b = st.columns(2)
    a.metric("Scenario Break-even Orders / Night", f"{target:,}")
    b.metric("Scenario 28-day Contribution", money_lakh(projected))
    st.caption("Sensitivity scenario only; selected daily demand and costs are held constant across 28 days. Not a causal forecast.")
    st.download_button("Download Daily Forecast", future.to_csv(index=False), "night_demand_forecast.csv", "text/csv")

# --------------------------------------------------
# BONUS 3: ASK YOUR DATA AI
# --------------------------------------------------


st.divider()

st.caption(
    "Midnight Metrics | India AI Open 2026 | "
    "Developed by Janani G"
)

# Floating Copilot: available on every analytical page.
def render_copilot():
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    if "mm_chat_history" not in st.session_state:
        st.session_state.mm_chat_history = []
    scoped = page in ["Executive Overview", "Unit Economics", "City Intelligence", "Demand & Operations"]
    context = {"page": page, "scope": "Selected cities and dates" if scoped else "Full report scope; sidebar filters do not apply"}
    context["accounting_definition"] = (
        "Net GMV = gross GMV minus refunded GMV. Refunded GMV rate = refunded GMV / gross GMV. "
        "Under the supplied cost sheet, net revenue = gross margin rate × (GMV − discounts) "
        "+ delivery fees; refunds affect net GMV, not this contribution calculation directly. "
        "Explain negative night CM using revenue, rider, packaging and allocated fixed-store costs. "
        "Treat refund rates as a separate operational indicator, not a direct CM deduction."
    )
    if scoped:
        context.update({"cities": list(cities), "start": str(start.date()), "end": str(end.date()), "delivered_orders": len(filtered), "night_orders": len(night), "net_gmv_inr": float(filtered.net_gmv.sum()), "night_cm_inr": float(night_cm), "day_cm_inr": float(day_cm), "night_cm_per_order_inr": float(night_cm_order), "day_cm_per_order_inr": float(day_cm_order), "period_details": []})
        for label, frame in [("Day", day), ("Night", night)]:
            gmv = frame.gmv.sum()
            context["period_details"].append({"period":label,"orders":len(frame),"aov_inr":float(frame.gmv.mean()),"on_time_pct":float(frame.on_time.mean()*100),"refunded_gmv_pct":float(frame.refund_amount.sum()/gmv*100) if gmv else None,"net_revenue_inr":float(frame.net_revenue.sum()),"rider_cost_inr":float(frame.rider_cost_per_order.sum()),"packaging_inr":float(frame.packaging_cost.sum()),"store_cost_inr":float(frame.night_store_cost.sum()+(unallocated if label=="Night" else 0))})
        context.update({"hour_bands": selected_bands, "weeks": weeks, "experiment_groups": groups, "fixed_cost_basis": "Historical order allocations; shared unallocated costs excluded for single group" if not full_groups else "Full selected store-night costs"})
        counts = filtered.groupby("customer_id").size()
        context.update({"gross_gmv_inr": float(filtered.gmv.sum()), "aov_inr": float(filtered.gmv.mean()), "repeat_customer_rate_pct": float(counts.ge(2).mean()*100), "on_time_pct": float(filtered.on_time.mean()*100), "overall_cm_per_order_inr": float(total_cm/len(filtered)) if len(filtered) else None})
        context["city_profitability"] = profitability(["city","period"]).to_dict("records")
        context["hourly_orders_ist"] = filtered.groupby("hour").size().reindex(range(24),fill_value=0).tolist()
        context["daily_night_fixed_cost_inr"] = float(fixed.fixed_cost.sum()/max(1,sum(((d-pd.Timestamp("2026-09-28")).days//7+1) in weeks for d in pd.date_range(start,end)))) if full_groups and night_selected else None
        context["night_variable_cm_per_order_inr"] = float(night.cm_before_fixed.mean())
    elif page == "Demand Forecasting" and "projected" in globals():
        context["forecast_summary"] = forecast
        context["strategy_lab_scenario"] = {"daily_fixed_cost_inr":fixed_cost,"variable_cm_per_order_inr":variable_cm,"orders_per_day":scenario_orders,"break_even_orders":target,"estimated_28_day_cm_inr":projected}
    examples = {"Executive Overview":"Why are night orders losing money?", "Unit Economics":"Which cost is largest in the night waterfall?", "City Intelligence":"Which selected city has the worst night CM per order?", "Demand & Operations":"Which hour has the most orders?", "Experiment Analysis":"Did free delivery improve profitability?", "Business Decisions":"What should management prioritize?", "Customer Intelligence":"Which customer segment contributes most?", "Demand Forecasting":"How far is forecast demand from break-even?"}
    logo_svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48"><path d="M25 3 A21 21 0 1 0 45 31 A18 18 0 0 1 25 3Z" fill="#A78BFA"/><path d="M22 30V23 M30 30V17 M38 30V10" stroke="#60DCC5" stroke-width="4" stroke-linecap="round"/></svg>'
    logo_avatar = "data:image/svg+xml;base64," + base64.b64encode(logo_svg.encode()).decode()
    with st.container(key="mm_floating_copilot"):
        with st.popover("Midnight Copilot", help="Open Midnight Copilot"):
            with st.container(key="mm_chat_panel"):
                st.markdown("### Midnight Copilot")
                st.caption(f"Current page: {page} · {context['scope']}")
                if scoped: st.caption(f"{', '.join(cities)} · {start.date()} to {end.date()} · Weeks {weeks} · {groups} · {selected_bands}")
                st.caption("Questions and aggregate evidence are sent to Groq. Do not enter private information. Answers may contain errors.")
                def queue_question(text=None):
                    question = (text if text is not None else st.session_state.get("mm_question_text", "")).strip()
                    if question and not st.session_state.get("mm_pending_question"):
                        st.session_state.mm_chat_history.append({"role": "user", "content": question})
                        st.session_state.mm_pending_question = question
                        st.session_state.mm_question_text = ""

                def clear_chat():
                    st.session_state.mm_chat_history = []
                    st.session_state.mm_pending_question = None
                    st.session_state.mm_question_text = ""

                st.button("Clear conversation", key="mm_clear", on_click=clear_chat)
                history = st.session_state.mm_chat_history
                with st.container(height=300):
                    if not history:
                        with st.chat_message("assistant", avatar=logo_avatar):
                            st.markdown("Hi! I'm Midnight Copilot. Ask me about this page or your business data.")
                    for message in history:
                        with st.chat_message(message["role"], avatar=logo_avatar if message["role"] == "assistant" else ":material/person:"):
                            st.markdown(message["content"])
                    question = st.session_state.get("mm_pending_question")
                    if question:
                        with st.chat_message("assistant", avatar=logo_avatar):
                            with st.spinner("Analyzing…"):
                                try:
                                    from src.ai_chatbot import ask_data
                                    answer = ask_data(question, dashboard_context=context)
                                    if not answer or not str(answer).strip():
                                        answer = "No response received. Please try again."
                                except Exception as exc:
                                    status = getattr(exc, "status_code", None)
                                    print(f"Midnight Copilot error: {type(exc).__name__}, status={status}", flush=True)
                                    answer = "Groq token or rate limit reached. Please retry later." if status in (413, 429) else "Unable to answer. Check API configuration, reports and connectivity."
                            st.markdown(answer)
                        history.append({"role": "assistant", "content": answer})
                        st.session_state.mm_pending_question = None
                if not history:
                    st.button(examples[page], key="mm_suggest_"+page, on_click=queue_question, args=(examples[page],), width="stretch")
                    extra = "How many night orders were delivered?" if scoped else ("What are the forecast assumptions?" if page == "Demand Forecasting" else "What is the key business implication?")
                    st.button(extra, key="mm_suggest_extra_"+page, on_click=queue_question, args=(extra,), width="stretch")
                with st.form("mm_question_form", clear_on_submit=False, border=False):
                    st.text_input("Ask about your data", key="mm_question_text", placeholder="Ask about your data…", label_visibility="collapsed", max_chars=2000)
                    st.form_submit_button("Send", width="stretch", on_click=queue_question)
                st.caption("Click outside or the logo to close. Each question is answered independently.")

render_copilot()
