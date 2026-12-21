from pathlib import Path
import pandas as pd
import numpy as np
from scipy.stats import ttest_ind

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"

REPORTS.mkdir(exist_ok=True)

# 1. Load data
orders = pd.read_parquet(
    PROCESSED / "order_economics.parquet"
)

assignments = pd.read_csv(
    ROOT / "data" / "raw" / "experiment_assignment.csv"
)

orders["period"] = orders["period"].str.lower()

launch = orders[orders["since_launch"]].copy()

day = launch[launch["period"] == "day"].copy()
night = launch[launch["period"] == "night"].copy()

# 2. Customer-level daytime behaviour
day_metrics = day.groupby("customer_id").agg(
    day_orders=("order_id", "count"),
    day_gmv=("gmv", "sum"),
    day_net_gmv=("net_gmv", "sum"),
    day_revenue=("net_revenue", "sum"),
    day_cm=("contribution_margin", "sum")
).reset_index()

night_metrics = night.groupby("customer_id").agg(
    night_orders=("order_id", "count"),
    night_gmv=("gmv", "sum"),
    night_cm=("contribution_margin", "sum")
).reset_index()

customers = assignments.merge(
    day_metrics,
    on="customer_id",
    how="left",
    validate="one_to_one"
).merge(
    night_metrics,
    on="customer_id",
    how="left",
    validate="one_to_one"
)

numeric_columns = [
    "day_orders", "day_gmv", "day_net_gmv",
    "day_revenue", "day_cm", "night_orders",
    "night_gmv", "night_cm"
]

customers[numeric_columns] = (
    customers[numeric_columns].fillna(0)
)

# 3. Customer segmentation
conditions = [
    (customers["day_orders"] > 0) &
    (customers["night_orders"] > 0),

    (customers["day_orders"] > 0) &
    (customers["night_orders"] == 0),

    (customers["day_orders"] == 0) &
    (customers["night_orders"] > 0)
]

customers["segment"] = np.select(
    conditions,
    ["Day and Night", "Day Only", "Night Only"],
    default="Inactive"
)

customers["day_active"] = (
    customers["day_orders"] > 0
).astype(int)

customers["day_repeat"] = (
    customers["day_orders"] >= 2
).astype(int)

customers["total_cm"] = (
    customers["day_cm"] + customers["night_cm"]
)

# 4. Segment-level summary
segments = customers.groupby("segment").agg(
    customer_count=("customer_id", "count"),
    day_orders=("day_orders", "sum"),
    night_orders=("night_orders", "sum"),
    day_gmv=("day_gmv", "sum"),
    day_cm=("day_cm", "sum"),
    night_cm=("night_cm", "sum"),
    total_cm=("total_cm", "sum")
).reset_index()

segments["customer_share_pct"] = (
    segments["customer_count"] / len(customers) * 100
)

segments["day_orders_per_customer"] = (
    segments["day_orders"] / segments["customer_count"]
)

segments["day_cm_per_customer"] = (
    segments["day_cm"] / segments["customer_count"]
)

segments["total_cm_per_customer"] = (
    segments["total_cm"] / segments["customer_count"]
)

# 5. Experiment comparison
experiment = customers.groupby("experiment_group").agg(
    assigned_customers=("customer_id", "count"),
    day_orders=("day_orders", "sum"),
    day_gmv=("day_gmv", "sum"),
    day_cm=("day_cm", "sum"),
    day_orders_per_customer=("day_orders", "mean"),
    day_cm_per_customer=("day_cm", "mean"),
    day_conversion=("day_active", "mean"),
    day_repeat_share=("day_repeat", "mean")
).reset_index()

experiment["day_conversion_pct"] = (
    experiment.pop("day_conversion") * 100
)

experiment["day_repeat_share_pct"] = (
    experiment.pop("day_repeat_share") * 100
)

# 6. Statistical analysis
control = customers[
    customers["experiment_group"] == "control"
]

treatment = customers[
    customers["experiment_group"] == "free_delivery"
]

tests = []

for metric in [
    "day_orders",
    "day_gmv",
    "day_cm",
    "day_active",
    "day_repeat"
]:
    c = control[metric]
    t = treatment[metric]

    statistic, p_value = ttest_ind(
        t, c, equal_var=False
    )

    tests.append({
        "metric": metric,
        "control_mean": c.mean(),
        "treatment_mean": t.mean(),
        "absolute_difference": t.mean() - c.mean(),
        "relative_lift_pct": (
            (t.mean() - c.mean()) / c.mean() * 100
            if c.mean() != 0 else np.nan
        ),
        "p_value": p_value,
        "significant_at_5pct": p_value < 0.05
    })

tests = pd.DataFrame(tests)

# 7. City-level daytime behaviour
city_summary = day.groupby("city").agg(
    delivered_orders=("order_id", "count"),
    unique_customers=("customer_id", "nunique"),
    total_gmv=("gmv", "sum"),
    net_gmv=("net_gmv", "sum"),
    total_cm=("contribution_margin", "sum"),
    average_order_value=("gmv", "mean")
).reset_index()

city_summary["cm_per_order"] = (
    city_summary["total_cm"] /
    city_summary["delivered_orders"]
)

# 8. Validation
assert len(customers) == len(assignments)
assert customers["customer_id"].is_unique
assert segments["customer_count"].sum() == len(customers)
assert customers["day_orders"].sum() == len(day)
assert customers["night_orders"].sum() == len(night)

assert np.isclose(
    customers["day_cm"].sum(),
    day["contribution_margin"].sum()
)

# 9. Save outputs
customers.to_parquet(
    PROCESSED / "daytime_customer_metrics.parquet",
    index=False
)

segments.to_csv(
    REPORTS / "customer_segments.csv",
    index=False
)

experiment.to_csv(
    REPORTS / "daytime_experiment_summary.csv",
    index=False
)

tests.to_csv(
    REPORTS / "daytime_statistical_tests.csv",
    index=False
)

city_summary.to_csv(
    REPORTS / "daytime_city_summary.csv",
    index=False
)

# 10. Display results
print("\n" + "=" * 65)
print("MIDNIGHT METRICS - DAYTIME CUSTOMER ANALYSIS")
print("=" * 65)

print("\nTotal assigned customers:", len(customers))
print("Daytime orders:", len(day))
print("Night orders:", len(night))

print("\nCUSTOMER SEGMENTATION")
print(segments.round(2).to_string(index=False))

print("\nDAYTIME EXPERIMENT COMPARISON")
print(experiment.round(4).to_string(index=False))

print("\nSTATISTICAL TESTS")
print(tests.round(6).to_string(index=False))

print("\nCITY-LEVEL DAYTIME PERFORMANCE")
print(city_summary.round(2).to_string(index=False))

print("\nAll validation checks passed.")
print("Daytime analysis completed successfully.")