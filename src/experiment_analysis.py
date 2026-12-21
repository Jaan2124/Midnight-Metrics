
from pathlib import Path
import pandas as pd
import numpy as np
from scipy import stats
import json

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"

REPORTS.mkdir(parents=True, exist_ok=True)

# 1. Load data
orders = pd.read_parquet(
    PROCESSED / "order_economics.parquet"
)

assignments = pd.read_csv(
    RAW / "experiment_assignment.csv"
)

store_nights = pd.read_parquet(
    PROCESSED / "store_night_economics.parquet"
)

LAUNCH = pd.Timestamp("2026-09-28")
END = pd.Timestamp("2026-11-23")

# 2. Validate experiment assignments
assert assignments["customer_id"].is_unique

assert set(assignments["experiment_group"]) == {
    "control", "free_delivery"
}

assignments["assigned_at"] = pd.to_datetime(
    assignments["assigned_at"]
)

# 3. Select post-launch orders
launch_orders = orders.loc[
    orders["created_at_ist"].ge(LAUNCH)
    & orders["created_at_ist"].lt(END)
].copy()

assert launch_orders["customer_id"].isin(
    assignments["customer_id"]
).all()

night = launch_orders[
    launch_orders["period"].eq("Night")
].copy()

day = launch_orders[
    launch_orders["period"].eq("Day")
].copy()

# 4. Customer-level night metrics
night_metrics = (
    night.groupby("customer_id")
    .agg(
        night_orders=("order_id", "count"),
        night_gmv=("gmv", "sum"),
        night_net_gmv=("net_gmv", "sum"),
        night_revenue=("net_revenue", "sum"),
        night_cm=("contribution_margin", "sum"),
        night_cm_before_fixed=("cm_before_fixed", "sum"),
        night_discount=("discount", "sum"),
        night_delivery_fee=("delivery_fee", "sum"),
        night_refunds=("refund_amount", "sum")
    )
    .reset_index()
)

# 5. Customer-level daytime metrics
day_metrics = (
    day.groupby("customer_id")
    .agg(
        day_orders=("order_id", "count"),
        day_gmv=("gmv", "sum"),
        day_cm=("contribution_margin", "sum")
    )
    .reset_index()
)

# 6. Intent-to-treat analysis
# Keep every assigned customer, including zero-order users.

users = assignments.merge(
    night_metrics,
    on="customer_id",
    how="left",
    validate="one_to_one"
)

users = users.merge(
    day_metrics,
    on="customer_id",
    how="left",
    validate="one_to_one"
)

metric_columns = (
    list(night_metrics.columns[1:])
    + list(day_metrics.columns[1:])
)

users[metric_columns] = (
    users[metric_columns].fillna(0)
)

users["night_orders"] = (
    users["night_orders"].astype(int)
)

users["day_orders"] = (
    users["day_orders"].astype(int)
)

users["night_active"] = (
    users["night_orders"] > 0
).astype(int)

users["night_repeat"] = (
    users["night_orders"] >= 2
).astype(int)

users["total_orders"] = (
    users["night_orders"]
    + users["day_orders"]
)

users["total_cm"] = (
    users["night_cm"]
    + users["day_cm"]
)

users["total_cm_before_night_fixed"] = (
    users["night_cm_before_fixed"]
    + users["day_cm"]
)

assert len(users) == len(assignments)
assert users["night_orders"].sum() == len(night)

# 7. Split experimental groups
control = users[
    users["experiment_group"].eq("control")
].copy()

treatment = users[
    users["experiment_group"].eq("free_delivery")
].copy()

n_control = len(control)
n_treatment = len(treatment)

# 8. Sample ratio mismatch
# Assumption: intended randomization ratio is 50:50.

observed = [n_control, n_treatment]

expected = [
    len(users) / 2,
    len(users) / 2
]

srm_stat, srm_p = stats.chisquare(
    observed,
    f_exp=expected
)

# 9. Welch's t-test and confidence interval
def compare_metric(metric):

    c = control[metric].to_numpy(dtype=float)
    t = treatment[metric].to_numpy(dtype=float)

    c_mean = c.mean()
    t_mean = t.mean()

    difference = t_mean - c_mean

    c_var = c.var(ddof=1)
    t_var = t.var(ddof=1)

    a = c_var / len(c)
    b = t_var / len(t)

    se = np.sqrt(a + b)

    if se > 0:
        df = (a + b) ** 2 / (
            a ** 2 / (len(c) - 1)
            + b ** 2 / (len(t) - 1)
        )

        critical = stats.t.ppf(0.975, df)

        ci_lower = difference - critical * se
        ci_upper = difference + critical * se

        test = stats.ttest_ind(
            t, c, equal_var=False
        )

        p_value = float(test.pvalue)

    else:
        ci_lower = difference
        ci_upper = difference
        p_value = None

    relative_lift = (
        difference / c_mean * 100
        if c_mean > 0
        else None
    )

    return {
        "metric": metric,
        "control_mean": float(c_mean),
        "treatment_mean": float(t_mean),
        "absolute_difference": float(difference),
        "relative_lift_pct": relative_lift,
        "ci_95_lower": float(ci_lower),
        "ci_95_upper": float(ci_upper),
        "p_value": p_value,
        "significant_at_5pct": (
            p_value is not None
            and p_value < 0.05
        )
    }

# 10. Statistical comparison
metrics = [
    "night_orders",
    "night_active",
    "night_gmv",
    "night_net_gmv",
    "night_cm",
    "night_cm_before_fixed",
    "night_delivery_fee",
    "night_discount",
    "night_refunds",
    "day_orders",
    "day_cm",
    "total_orders",
    "total_cm",
    "total_cm_before_night_fixed"
]

results = pd.DataFrame([
    compare_metric(metric)
    for metric in metrics
])

# 11. Experiment group summary
group_summary = (
    users.groupby("experiment_group")
    .agg(
        assigned_users=("customer_id", "count"),
        active_night_users=("night_active", "sum"),
        repeat_night_users=("night_repeat", "sum"),
        night_orders=("night_orders", "sum"),
        night_orders_per_user=("night_orders", "mean"),
        night_gmv=("night_gmv", "sum"),
        night_revenue=("night_revenue", "sum"),
        night_cm=("night_cm", "sum"),
        night_cm_per_user=("night_cm", "mean"),
        variable_cm_per_user=(
            "night_cm_before_fixed", "mean"
        ),
        delivery_fee_per_user=(
            "night_delivery_fee", "mean"
        ),
        day_orders_per_user=("day_orders", "mean"),
        total_cm_per_user=("total_cm", "mean")
    )
    .reset_index()
)

group_summary["night_conversion_pct"] = (
    group_summary["active_night_users"]
    / group_summary["assigned_users"] * 100
)

group_summary["night_repeat_rate_pct"] = (
    group_summary["repeat_night_users"]
    / group_summary["active_night_users"].replace(
        0, np.nan
    ) * 100
)

group_summary["night_cm_per_order"] = (
    group_summary["night_cm"]
    / group_summary["night_orders"].replace(
        0, np.nan
    )
)

# 12. Incremental impact
demand = compare_metric("night_orders")
profit = compare_metric("night_cm")
variable_profit = compare_metric(
    "night_cm_before_fixed"
)

total_profit = compare_metric(
    "total_cm_before_night_fixed"
)

incremental_orders = (
    demand["absolute_difference"]
    * n_treatment
)

incremental_variable_cm = (
    variable_profit["absolute_difference"]
    * n_treatment
)

incremental_total_cm = (
    total_profit["absolute_difference"]
    * n_treatment
)

# Fixed store costs are shared infrastructure.
# They are not automatically incremental costs
# caused by the promotion.

unallocated_fixed = float(
    store_nights["unallocated_fixed_cost"].sum()
)

network_night_cm = float(
    night["contribution_margin"].sum()
    - unallocated_fixed
)

# 13. Decision logic
if srm_p < 0.05:
    recommendation = (
        "Investigate assignment imbalance before "
        "making a rollout decision."
    )

elif total_profit["ci_95_upper"] < 0:
    recommendation = (
        "Do not expand blanket free delivery. "
        "Test targeted promotions or minimum "
        "basket-value thresholds."
    )

elif (
    total_profit["ci_95_lower"] > 0
    and demand["ci_95_lower"] > 0
):
    recommendation = (
        "Consider a controlled expansion. "
        "Evaluate network break-even and "
        "capacity before full rollout."
    )

else:
    recommendation = (
        "Do not expand yet. Profitability evidence "
        "is inconclusive. Run a refined experiment."
    )

# 14. Audit and decision report
audit = {
    "total_assigned_users": len(users),
    "control_users": n_control,
    "free_delivery_users": n_treatment,
    "assignment_ratio_assumed": "50:50",
    "srm_chi_square": float(srm_stat),
    "srm_p_value": float(srm_p),
    "srm_detected_at_5pct": bool(srm_p < 0.05),
    "night_demand_lift_pct": demand["relative_lift_pct"],
    "night_demand_p_value": demand["p_value"],
    "night_demand_ci_lower": demand["ci_95_lower"],
    "night_demand_ci_upper": demand["ci_95_upper"],
    "incremental_night_orders": float(
        incremental_orders
    ),
    "allocated_night_cm_difference_per_user": (
        profit["absolute_difference"]
    ),
    "variable_night_cm_difference_per_user": (
        variable_profit["absolute_difference"]
    ),
    "estimated_incremental_variable_night_cm": float(
        incremental_variable_cm
    ),
    "estimated_incremental_total_cm": float(
        incremental_total_cm
    ),
    "total_cm_difference_ci_lower": (
        total_profit["ci_95_lower"]
    ),
    "total_cm_difference_ci_upper": (
        total_profit["ci_95_upper"]
    ),
    "network_night_cm": network_night_cm,
    "unallocated_fixed_cost": unallocated_fixed,
    "recommendation": recommendation
}

# 15. Save results
users.to_parquet(
    PROCESSED / "experiment_customer_metrics.parquet",
    index=False
)

group_summary.to_csv(
    REPORTS / "experiment_group_summary.csv",
    index=False
)

results.to_csv(
    REPORTS / "experiment_statistical_tests.csv",
    index=False
)

with open(
    REPORTS / "experiment_analysis.json",
    "w",
    encoding="utf-8"
) as f:
    json.dump(audit, f, indent=4, allow_nan=False)

# 16. Display results
print("=" * 75)
print("MIDNIGHT METRICS - EXPERIMENT ANALYSIS")
print("=" * 75)

print("\nEXPERIMENT GROUP SUMMARY\n")

print(
    group_summary[
        [
            "experiment_group",
            "assigned_users",
            "night_orders",
            "night_orders_per_user",
            "night_conversion_pct",
            "night_cm_per_user",
            "variable_cm_per_user"
        ]
    ].round(4).to_string(index=False)
)

print("\nSTATISTICAL TESTS\n")

print(
    results[
        [
            "metric",
            "control_mean",
            "treatment_mean",
            "absolute_difference",
            "ci_95_lower",
            "ci_95_upper",
            "p_value",
            "significant_at_5pct"
        ]
    ].round(6).to_string(index=False)
)

print("\nEXPERIMENT AUDIT\n")

for key, value in audit.items():
    print(f"{key}: {value}")

print("\n" + "=" * 75)
print("RECOMMENDATION")
print(recommendation)
print("=" * 75)
print("EXPERIMENT ANALYSIS COMPLETED SUCCESSFULLY")
