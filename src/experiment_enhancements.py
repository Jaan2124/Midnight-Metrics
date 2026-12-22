
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"

REPORTS.mkdir(parents=True, exist_ok=True)

LAUNCH = pd.Timestamp("2026-09-28")
END = LAUNCH + pd.Timedelta(weeks=8)

CONTROL = "control"
TREATMENT = "free_delivery"


# 1. Load verified data

assignments = pd.read_csv(
    RAW / "experiment_assignment.csv",
    parse_dates=["assigned_at"]
)

customers = pd.read_csv(
    RAW / "customers.csv",
    parse_dates=["signup_date"]
)

orders = pd.read_parquet(
    PROCESSED / "order_economics.parquet"
)

metrics = pd.read_parquet(
    PROCESSED / "experiment_customer_metrics.parquet"
)

orders["date"] = pd.to_datetime(orders["date"])


# 2. Assignment integrity

assert assignments["customer_id"].is_unique
assert customers["customer_id"].is_unique
assert metrics["customer_id"].is_unique

assert set(assignments["experiment_group"]) == {
    CONTROL, TREATMENT
}

assert assignments["assigned_at"].notna().all()
assert assignments["assigned_at"].eq(LAUNCH).all()

assert set(assignments["customer_id"]) == set(
    customers["customer_id"]
)

assert set(assignments["customer_id"]) == set(
    metrics["customer_id"]
)

group_check = assignments.merge(
    metrics[["customer_id", "experiment_group"]],
    on="customer_id",
    suffixes=("_assignment", "_metrics"),
    validate="one_to_one"
)

assert group_check[
    "experiment_group_assignment"
].eq(
    group_check["experiment_group_metrics"]
).all()

base = assignments.merge(
    customers,
    on="customer_id",
    validate="one_to_one"
)

base["tenure_days"] = (
    LAUNCH - base["signup_date"]
).dt.days

assert base["tenure_days"].notna().all()
assert base["tenure_days"].ge(0).all()

group_counts = (
    base["experiment_group"]
    .value_counts()
    .reindex([CONTROL, TREATMENT])
)

srm = stats.chisquare(
    group_counts.to_numpy(),
    f_exp=[len(base) / 2] * 2
)

integrity = pd.DataFrame({
    "metric": [
        "Assigned customers",
        "Control customers",
        "Treatment customers",
        "Duplicate assignments",
        "Unmatched customers",
        "Assignment date mismatches",
        "SRM chi-square",
        "SRM p-value"
    ],
    "value": [
        len(base),
        group_counts[CONTROL],
        group_counts[TREATMENT],
        0,
        0,
        0,
        srm.statistic,
        srm.pvalue
    ]
})


# 3. Statistical helper functions

def split_groups(data, column):

    control = data.loc[
        data["experiment_group"].eq(CONTROL),
        column
    ].to_numpy(dtype=float)

    treatment = data.loc[
        data["experiment_group"].eq(TREATMENT),
        column
    ].to_numpy(dtype=float)

    return control, treatment


def welch_effect(control, treatment):

    control = np.asarray(control, dtype=float)
    treatment = np.asarray(treatment, dtype=float)

    c_mean = control.mean()
    t_mean = treatment.mean()

    difference = t_mean - c_mean

    c_var = control.var(ddof=1)
    t_var = treatment.var(ddof=1)

    a = c_var / len(control)
    b = t_var / len(treatment)

    se = np.sqrt(a + b)

    if se == 0:

        p_value = 1.0 if difference == 0 else 0.0
        lower = difference
        upper = difference

    else:

        df = (a + b) ** 2 / (
            a ** 2 / (len(control) - 1)
            + b ** 2 / (len(treatment) - 1)
        )

        critical = stats.t.ppf(0.975, df)

        lower = difference - critical * se
        upper = difference + critical * se

        p_value = 2 * stats.t.sf(
            abs(difference / se), df
        )

    return {
        "control_mean": c_mean,
        "treatment_mean": t_mean,
        "absolute_difference": difference,
        "relative_lift_pct": (
            difference / c_mean * 100
            if c_mean > 0 else np.nan
        ),
        "ci_lower": lower,
        "ci_upper": upper,
        "p_value": p_value,
        "significant_at_5pct": p_value < 0.05
    }


def standardized_difference(control, treatment):

    pooled_sd = np.sqrt(
        (
            control.var(ddof=1)
            + treatment.var(ddof=1)
        ) / 2
    )

    difference = treatment.mean() - control.mean()

    if pooled_sd == 0:

        return 0.0 if difference == 0 else np.nan

    return difference / pooled_sd


# 4. Pre-experiment customer behaviour

pre_orders = orders.loc[
    orders["date"].lt(LAUNCH)
].copy()

pre_metrics = (
    pre_orders.groupby("customer_id")
    .agg(
        pre_orders=("order_id", "count"),
        pre_gmv=("gmv", "sum"),
        pre_cm=("contribution_margin", "sum")
    )
    .reset_index()
)

balance = base.merge(
    pre_metrics,
    on="customer_id",
    how="left",
    validate="one_to_one"
)

pre_columns = [
    "pre_orders",
    "pre_gmv",
    "pre_cm"
]

balance[pre_columns] = (
    balance[pre_columns].fillna(0)
)

balance["pre_active"] = (
    balance["pre_orders"].gt(0).astype(int)
)

balance_rows = []

for column in [
    "tenure_days",
    "pre_orders",
    "pre_gmv",
    "pre_cm",
    "pre_active"
]:

    c, t = split_groups(balance, column)

    result = welch_effect(c, t)

    smd = standardized_difference(c, t)

    balance_rows.append({
        "metric": column,
        **result,
        "standardized_mean_difference": smd,
        "balance_flag": (
            "Review"
            if not np.isfinite(smd) or abs(smd) >= 0.1
            else "Balanced"
        )
    })


# City distribution balance

city_counts = pd.crosstab(
    balance["city"],
    balance["experiment_group"]
).reindex(columns=[CONTROL, TREATMENT])

city_chi2, city_p, _, _ = (
    stats.chi2_contingency(city_counts)
)

city_rows = []

for city in sorted(balance["city"].unique()):

    indicator = balance.assign(
        city_indicator=balance["city"].eq(city).astype(int)
    )

    c, t = split_groups(
        indicator,
        "city_indicator"
    )

    smd = standardized_difference(c, t)

    city_rows.append({
        "city": city,
        "control_customers": int(c.sum()),
        "treatment_customers": int(t.sum()),
        "control_share_pct": c.mean() * 100,
        "treatment_share_pct": t.mean() * 100,
        "difference_pp": (
            t.mean() - c.mean()
        ) * 100,
        "standardized_mean_difference": smd,
        "balance_flag": (
            "Review"
            if not np.isfinite(smd) or abs(smd) >= 0.1
            else "Balanced"
        )
    })

balance_report = pd.DataFrame(balance_rows)
city_balance = pd.DataFrame(city_rows)

integrity = pd.concat(
    [
        integrity,
        pd.DataFrame({
            "metric": [
                "City balance chi-square",
                "City balance p-value"
            ],
            "value": [city_chi2, city_p]
        })
    ],
    ignore_index=True
)


# 5. AOV ratio inference
# Customer-level delta method.
# Includes assigned customers with zero orders.

def ratio_statistics(data, numerator, denominator):

    x = data[numerator].to_numpy(dtype=float)
    y = data[denominator].to_numpy(dtype=float)

    assert y.sum() > 0

    ratio = x.sum() / y.sum()

    influence = (
        x - ratio * y
    ) / y.mean()

    variance = (
        influence.var(ddof=1) / len(data)
    )

    return ratio, variance


def ratio_effect(data, numerator, denominator):

    c = data.loc[
        data["experiment_group"].eq(CONTROL)
    ]

    t = data.loc[
        data["experiment_group"].eq(TREATMENT)
    ]

    c_ratio, c_var = ratio_statistics(
        c, numerator, denominator
    )

    t_ratio, t_var = ratio_statistics(
        t, numerator, denominator
    )

    difference = t_ratio - c_ratio

    se = np.sqrt(c_var + t_var)

    if se == 0:

        p_value = 1.0 if difference == 0 else 0.0

    else:

        p_value = 2 * stats.norm.sf(
            abs(difference / se)
        )

    critical = stats.norm.ppf(0.975)

    return {
        "control_mean": c_ratio,
        "treatment_mean": t_ratio,
        "absolute_difference": difference,
        "relative_lift_pct": (
            difference / c_ratio * 100
            if c_ratio > 0 else np.nan
        ),
        "ci_lower": difference - critical * se,
        "ci_upper": difference + critical * se,
        "p_value": p_value,
        "significant_at_5pct": p_value < 0.05
    }


aov_rows = []

for period in ["night", "day"]:

    result = ratio_effect(
        metrics,
        f"{period}_gmv",
        f"{period}_orders"
    )

    aov_rows.append({
        "metric": f"{period}_aov",
        "method": "Customer-level delta method",
        **result
    })

aov_report = pd.DataFrame(aov_rows)


# 6. Frequency decomposition

frequency_rows = []

for group in [CONTROL, TREATMENT]:

    data = metrics.loc[
        metrics["experiment_group"].eq(group)
    ]

    assigned = len(data)

    active = int(
        data["night_orders"].gt(0).sum()
    )

    repeat = int(
        data["night_orders"].ge(2).sum()
    )

    total_orders = int(
        data["night_orders"].sum()
    )

    conversion = active / assigned

    active_frequency = (
        total_orders / active
        if active else np.nan
    )

    frequency_rows.append({
        "experiment_group": group,
        "assigned_users": assigned,
        "active_night_users": active,
        "repeat_night_users": repeat,
        "night_orders": total_orders,
        "conversion_pct": conversion * 100,
        "orders_per_assigned_user": (
            total_orders / assigned
        ),
        "orders_per_active_user": active_frequency,
        "repeat_rate_active_pct": (
            repeat / active * 100
            if active else np.nan
        )
    })

frequency_report = pd.DataFrame(
    frequency_rows
)

np.testing.assert_allclose(
    frequency_report["orders_per_assigned_user"],
    frequency_report["conversion_pct"] / 100
    * frequency_report["orders_per_active_user"],
    rtol=0,
    atol=1e-10
)


# 7. Weekly novelty-effect analysis

post = orders.loc[
    orders["date"].ge(LAUNCH)
    & orders["date"].lt(END)
].copy()

night = post.loc[
    post["hour"].between(0, 3)
].copy()

night["experiment_week"] = (
    (night["date"] - LAUNCH).dt.days // 7 + 1
)

assert night["experiment_week"].between(1, 8).all()

assert night["customer_id"].isin(
    assignments["customer_id"]
).all()

weekly_orders = (
    night.groupby(
        ["customer_id", "experiment_week"]
    )
    .agg(
        night_orders=("order_id", "count"),
        night_gmv=("gmv", "sum"),
        night_cm=("contribution_margin", "sum"),
        variable_cm=("cm_before_fixed", "sum")
    )
    .reset_index()
)

weeks = pd.DataFrame({
    "experiment_week": range(1, 9)
})

weekly_panel = assignments[
    ["customer_id", "experiment_group"]
].merge(
    weeks,
    how="cross"
)

weekly_panel = weekly_panel.merge(
    weekly_orders,
    on=["customer_id", "experiment_week"],
    how="left",
    validate="one_to_one"
)

weekly_columns = [
    "night_orders",
    "night_gmv",
    "night_cm",
    "variable_cm"
]

weekly_panel[weekly_columns] = (
    weekly_panel[weekly_columns].fillna(0)
)

weekly_panel["night_active"] = (
    weekly_panel["night_orders"].gt(0).astype(int)
)

assert len(weekly_panel) == len(assignments) * 8

assert weekly_panel["night_orders"].sum() == len(night)

weekly_rows = []

for week in range(1, 9):

    data = weekly_panel.loc[
        weekly_panel["experiment_week"].eq(week)
    ]

    c, t = split_groups(data, "night_orders")

    demand = welch_effect(c, t)

    c_cm, t_cm = split_groups(
        data, "variable_cm"
    )

    margin = welch_effect(c_cm, t_cm)

    weekly_rows.append({
        "experiment_week": week,
        "week_start": (
            LAUNCH + pd.Timedelta(weeks=week - 1)
        ).date(),
        "week_end": (
            LAUNCH + pd.Timedelta(
                days=week * 7 - 1
            )
        ).date(),
        "control_orders": int(c.sum()),
        "treatment_orders": int(t.sum()),
        "control_orders_per_user": c.mean(),
        "treatment_orders_per_user": t.mean(),
        "demand_difference": demand[
            "absolute_difference"
        ],
        "demand_lift_pct": demand[
            "relative_lift_pct"
        ],
        "demand_ci_lower": demand["ci_lower"],
        "demand_ci_upper": demand["ci_upper"],
        "demand_p_value": demand["p_value"],
        "control_variable_cm_per_user": c_cm.mean(),
        "treatment_variable_cm_per_user": t_cm.mean(),
        "variable_cm_difference": margin[
            "absolute_difference"
        ],
        "variable_cm_ci_lower": margin["ci_lower"],
        "variable_cm_ci_upper": margin["ci_upper"],
        "variable_cm_p_value": margin["p_value"]
    })

weekly_report = pd.DataFrame(weekly_rows)


# 8. Early versus late treatment effect
# Within-customer change accounts for repeated
# observations of the same assigned customers.

weekly_panel["phase"] = np.where(
    weekly_panel["experiment_week"].le(4),
    "early",
    "late"
)

phase = (
    weekly_panel.groupby(
        [
            "customer_id",
            "experiment_group",
            "phase"
        ]
    )["night_orders"]
    .mean()
    .unstack("phase")
    .reset_index()
)

phase["late_minus_early"] = (
    phase["late"] - phase["early"]
)

c, t = split_groups(
    phase, "late_minus_early"
)

novelty = welch_effect(c, t)

early_c, early_t = split_groups(
    phase, "early"
)

late_c, late_t = split_groups(
    phase, "late"
)

early_effect = early_t.mean() - early_c.mean()
late_effect = late_t.mean() - late_c.mean()

if novelty["ci_upper"] < 0:

    interpretation = "Evidence of declining treatment effect"

elif novelty["ci_lower"] > 0:

    interpretation = "Evidence of increasing treatment effect"

else:

    interpretation = "No statistically clear change in treatment effect"

novelty_report = pd.DataFrame([{
    "early_treatment_effect": early_effect,
    "late_treatment_effect": late_effect,
    "effect_change": novelty["absolute_difference"],
    "ci_lower": novelty["ci_lower"],
    "ci_upper": novelty["ci_upper"],
    "p_value": novelty["p_value"],
    "interpretation": interpretation
}])


# 9. Reconcile experiment results

assert len(night) == metrics["night_orders"].sum()

assert weekly_report["control_orders"].sum() == (
    metrics.loc[
        metrics["experiment_group"].eq(CONTROL),
        "night_orders"
    ].sum()
)

assert weekly_report["treatment_orders"].sum() == (
    metrics.loc[
        metrics["experiment_group"].eq(TREATMENT),
        "night_orders"
    ].sum()
)

assert np.isclose(
    novelty["absolute_difference"],
    late_effect - early_effect,
    atol=1e-10,
    rtol=0
)


# 10. Save reports

outputs = {
    "experiment_assignment_integrity.csv": integrity,
    "experiment_prelaunch_balance.csv": balance_report,
    "experiment_city_balance.csv": city_balance,
    "experiment_aov_tests.csv": aov_report,
    "experiment_frequency_decomposition.csv": frequency_report,
    "experiment_weekly_effects.csv": weekly_report,
    "experiment_novelty_effect.csv": novelty_report
}

for filename, table in outputs.items():

    table.to_csv(
        REPORTS / filename,
        index=False
    )

weekly_panel.to_parquet(
    PROCESSED / "experiment_weekly_customer_metrics.parquet",
    index=False
)


# 11. Display results

print("=" * 80)
print("MIDNIGHT METRICS - EXPERIMENT ENHANCEMENTS")
print("=" * 80)

print("\nASSIGNMENT INTEGRITY\n")
print(integrity.to_string(index=False))

print("\nPRE-EXPERIMENT BALANCE\n")

print(
    balance_report[
        [
            "metric",
            "control_mean",
            "treatment_mean",
            "standardized_mean_difference",
            "p_value",
            "balance_flag"
        ]
    ].round(6).to_string(index=False)
)

print("\nCITY BALANCE\n")
print(city_balance.round(6).to_string(index=False))

print("\nAOV STATISTICAL TESTS\n")
print(aov_report.round(6).to_string(index=False))

print("\nFREQUENCY DECOMPOSITION\n")
print(frequency_report.round(6).to_string(index=False))

print("\nWEEKLY TREATMENT EFFECTS\n")

print(
    weekly_report[
        [
            "experiment_week",
            "control_orders",
            "treatment_orders",
            "demand_lift_pct",
            "demand_difference",
            "demand_ci_lower",
            "demand_ci_upper",
            "demand_p_value",
            "variable_cm_difference"
        ]
    ].round(6).to_string(index=False)
)

print("\nNOVELTY EFFECT TEST\n")
print(novelty_report.round(6).to_string(index=False))

print("\nGenerated reports:", len(outputs))
print("Customer-week observations:", len(weekly_panel))
print("All experiment reconciliation checks passed.")
print("\nEXPERIMENT ENHANCEMENTS COMPLETED SUCCESSFULLY")
print("=" * 80)
