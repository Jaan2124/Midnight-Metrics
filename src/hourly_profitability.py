
from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"

REPORTS.mkdir(parents=True, exist_ok=True)

# 1. Load verified financial data

orders = pd.read_parquet(
    PROCESSED / "order_economics.parquet"
)

store_nights = pd.read_parquet(
    PROCESSED / "store_night_economics.parquet"
)

orders = orders.loc[
    orders["since_launch"]
].copy()

assert orders["hour"].between(0, 23).all()

# 2. Define hour bands

BANDS = [
    "Midnight (00-04)",
    "Early Morning (04-06)",
    "Daytime (06-22)",
    "Late Evening (22-24)"
]

WEEKDAYS = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday"
]

CITIES = sorted(
    set(orders["city"])
    | set(store_nights["city"])
)

orders["hour_band"] = pd.cut(
    orders["hour"],
    bins=[0, 4, 6, 22, 24],
    labels=BANDS,
    right=False
).astype(str)

orders["weekday"] = (
    orders["date"].dt.day_name()
)

assert orders["hour_band"].isin(BANDS).all()


# 3. Common financial aggregation

def aggregate_financials(data, dimensions):

    return (
        data.groupby(
            dimensions,
            observed=True
        )
        .agg(
            order_count=("order_id", "count"),
            unique_customers=("customer_id", "nunique"),
            gmv=("gmv", "sum"),
            discounts=("discount", "sum"),
            refunds=("refund_amount", "sum"),
            net_gmv=("net_gmv", "sum"),
            net_sales=("net_sales", "sum"),
            gross_margin=("gross_margin", "sum"),
            delivery_fee=("delivery_fee", "sum"),
            net_revenue=("net_revenue", "sum"),
            rider_cost=("rider_cost_per_order", "sum"),
            packaging_cost=("packaging_cost", "sum"),
            variable_cm=("cm_before_fixed", "sum"),
            allocated_fixed_cost=("night_store_cost", "sum"),
            order_contribution=("contribution_margin", "sum"),
            on_time_orders=("on_time", "sum")
        )
        .reset_index()
    )


# 4. Complete missing hour and city combinations

def complete_coverage(summary, dimensions, values):

    if len(dimensions) == 1:

        full_index = pd.Index(
            values[0],
            name=dimensions[0]
        )

    else:

        full_index = pd.MultiIndex.from_product(
            values,
            names=dimensions
        )

    summary = (
        summary.set_index(dimensions)
        .reindex(full_index)
        .reset_index()
    )

    numeric = summary.select_dtypes(
        include="number"
    ).columns

    summary[numeric] = (
        summary[numeric].fillna(0)
    )

    count_columns = [
        "order_count",
        "unique_customers",
        "on_time_orders"
    ]

    for column in count_columns:

        if column in summary.columns:

            summary[column] = (
                summary[column].astype(int)
            )

    return summary


# 5. Include zero-order store-night costs

def include_zero_order_costs(
    summary, dimensions, fixed_costs
):

    summary = summary.merge(
        fixed_costs,
        on=dimensions,
        how="outer",
        validate="one_to_one"
    )

    numeric = summary.select_dtypes(
        include="number"
    ).columns

    summary[numeric] = (
        summary[numeric].fillna(0)
    )

    return summary


# 6. Calculate derived metrics

def calculate_metrics(summary):

    summary["total_fixed_cost"] = (
        summary["allocated_fixed_cost"]
        + summary["unallocated_fixed_cost"]
    )

    summary["total_cost"] = (
        summary["rider_cost"]
        + summary["packaging_cost"]
        + summary["total_fixed_cost"]
    )

    summary["total_contribution_margin"] = (
        summary["net_revenue"]
        - summary["total_cost"]
    )

    denominator = (
        summary["order_count"].replace(0, np.nan)
    )

    summary["cm_per_order"] = (
        summary["total_contribution_margin"]
        / denominator
    )

    summary["variable_cm_per_order"] = (
        summary["variable_cm"] / denominator
    )

    summary["aov"] = (
        summary["gmv"] / denominator
    )

    summary["rider_cost_per_order"] = (
        summary["rider_cost"] / denominator
    )

    summary["on_time_pct"] = (
        summary["on_time_orders"]
        / denominator * 100
    )

    summary["refund_rate_pct"] = (
        summary["refunds"]
        / summary["gmv"].replace(0, np.nan)
        * 100
    )

    summary["profitability_status"] = np.select(
        [
            summary["total_contribution_margin"] > 0,
            summary["total_contribution_margin"] < 0
        ],
        [
            "Margin Positive",
            "Margin Negative"
        ],
        default="Break Even"
    )

    # Zero orders must not be labelled as break-even

    summary.loc[
        summary["order_count"].eq(0)
        & summary["total_contribution_margin"].eq(0),
        "profitability_status"
    ] = "No Orders"

    return summary


# 7. Hour-band profitability

band_summary = aggregate_financials(
    orders,
    ["hour_band"]
)

zero_band = pd.DataFrame({
    "hour_band": [BANDS[0]],
    "unallocated_fixed_cost": [
        store_nights["unallocated_fixed_cost"].sum()
    ]
})

band_summary = include_zero_order_costs(
    band_summary,
    ["hour_band"],
    zero_band
)

band_summary = complete_coverage(
    band_summary,
    ["hour_band"],
    [BANDS]
)

band_summary = calculate_metrics(
    band_summary
)

band_summary["hour_band"] = pd.Categorical(
    band_summary["hour_band"],
    categories=BANDS,
    ordered=True
)

band_summary = band_summary.sort_values(
    "hour_band"
)


# 8. City and hour-band profitability

city_band_summary = aggregate_financials(
    orders,
    ["city", "hour_band"]
)

zero_city = (
    store_nights.groupby("city")[
        "unallocated_fixed_cost"
    ]
    .sum()
    .reset_index()
)

zero_city["hour_band"] = BANDS[0]

city_band_summary = include_zero_order_costs(
    city_band_summary,
    ["city", "hour_band"],
    zero_city
)

city_band_summary = complete_coverage(
    city_band_summary,
    ["city", "hour_band"],
    [CITIES, BANDS]
)

city_band_summary = calculate_metrics(
    city_band_summary
)

city_band_summary["hour_band"] = pd.Categorical(
    city_band_summary["hour_band"],
    categories=BANDS,
    ordered=True
)

city_band_summary = city_band_summary.sort_values(
    ["city", "hour_band"]
)


# 9. Individual hour profitability

# Zero-order store-night costs cannot be attributed
# to actual orders or individual observed hours.
# They remain separately reconciled.

hourly_summary = aggregate_financials(
    orders,
    ["hour"]
)

hourly_summary["unallocated_fixed_cost"] = 0.0

hourly_summary = complete_coverage(
    hourly_summary,
    ["hour"],
    [range(24)]
)

hourly_summary = calculate_metrics(
    hourly_summary
)

hourly_summary = hourly_summary.sort_values(
    "hour"
)


# 10. City and hour profitability

city_hourly_summary = aggregate_financials(
    orders,
    ["city", "hour"]
)

city_hourly_summary["unallocated_fixed_cost"] = 0.0

city_hourly_summary = complete_coverage(
    city_hourly_summary,
    ["city", "hour"],
    [CITIES, range(24)]
)

city_hourly_summary = calculate_metrics(
    city_hourly_summary
)

city_hourly_summary = city_hourly_summary.sort_values(
    ["city", "hour"]
)


# 11. Weekday and hour profitability

weekday_hourly_summary = aggregate_financials(
    orders,
    ["weekday", "hour"]
)

weekday_hourly_summary["unallocated_fixed_cost"] = 0.0

weekday_hourly_summary = complete_coverage(
    weekday_hourly_summary,
    ["weekday", "hour"],
    [WEEKDAYS, range(24)]
)

weekday_hourly_summary = calculate_metrics(
    weekday_hourly_summary
)

weekday_hourly_summary["weekday"] = pd.Categorical(
    weekday_hourly_summary["weekday"],
    categories=WEEKDAYS,
    ordered=True
)

weekday_hourly_summary = (
    weekday_hourly_summary.sort_values(
        ["weekday", "hour"]
    )
)


# 12. Validate report coverage

assert len(band_summary) == len(BANDS)

assert len(city_band_summary) == (
    len(CITIES) * len(BANDS)
)

assert len(hourly_summary) == 24

assert len(city_hourly_summary) == (
    len(CITIES) * 24
)

assert len(weekday_hourly_summary) == (
    len(WEEKDAYS) * 24
)

assert set(hourly_summary["hour"]) == set(range(24))

for table in [
    band_summary,
    city_band_summary,
    hourly_summary,
    city_hourly_summary,
    weekday_hourly_summary
]:

    no_orders = table["order_count"].eq(0)

    assert table.loc[
        no_orders,
        "cm_per_order"
    ].isna().all()

    assert table.loc[
        no_orders,
        "aov"
    ].isna().all()

    assert table.loc[
        no_orders,
        "on_time_pct"
    ].isna().all()

    assert table["order_count"].ge(0).all()


# 13. Reconcile all financial results

unallocated_fixed = float(
    store_nights["unallocated_fixed_cost"].sum()
)

expected_cm = float(
    orders["contribution_margin"].sum()
    - unallocated_fixed
)

expected_fixed = float(
    store_nights["fixed_cost"].sum()
)

for name, table in [
    ("Hour band", band_summary),
    ("City and hour band", city_band_summary)
]:

    assert table["order_count"].sum() == len(orders), (
        f"{name}: order count mismatch"
    )

    assert np.isclose(
        table["total_contribution_margin"].sum(),
        expected_cm,
        rtol=0,
        atol=0.01
    ), f"{name}: contribution mismatch"

    assert np.isclose(
        table["total_fixed_cost"].sum(),
        expected_fixed,
        rtol=0,
        atol=0.01
    ), f"{name}: fixed cost mismatch"


for name, table in [
    ("Hourly", hourly_summary),
    ("City and hour", city_hourly_summary),
    ("Weekday and hour", weekday_hourly_summary)
]:

    assert table["order_count"].sum() == len(orders), (
        f"{name}: order count mismatch"
    )

    assert np.isclose(
        table["total_contribution_margin"].sum()
        - unallocated_fixed,
        expected_cm,
        rtol=0,
        atol=0.01
    ), f"{name}: contribution mismatch"

    assert np.isclose(
        table["total_fixed_cost"].sum()
        + unallocated_fixed,
        expected_fixed,
        rtol=0,
        atol=0.01
    ), f"{name}: fixed cost mismatch"


# 14. Save analytical reports

band_summary.to_csv(
    REPORTS / "hour_band_profitability.csv",
    index=False
)

city_band_summary.to_csv(
    REPORTS / "city_hour_band_profitability.csv",
    index=False
)

hourly_summary.to_csv(
    REPORTS / "hourly_profitability.csv",
    index=False
)

city_hourly_summary.to_csv(
    REPORTS / "city_hourly_profitability.csv",
    index=False
)

weekday_hourly_summary.to_csv(
    REPORTS / "weekday_hourly_profitability.csv",
    index=False
)

reconciliation = pd.DataFrame({
    "metric": [
        "Post-launch orders",
        "Expected network contribution",
        "Hour-band contribution",
        "City-hour-band contribution",
        "Total fixed cost",
        "Unallocated zero-order fixed cost",
        "Hourly contribution before unallocated costs"
    ],
    "value": [
        len(orders),
        expected_cm,
        band_summary[
            "total_contribution_margin"
        ].sum(),
        city_band_summary[
            "total_contribution_margin"
        ].sum(),
        expected_fixed,
        unallocated_fixed,
        hourly_summary[
            "total_contribution_margin"
        ].sum()
    ]
})

reconciliation.to_csv(
    REPORTS / "hourly_profitability_reconciliation.csv",
    index=False
)


# 15. Display results

print("=" * 75)
print("MIDNIGHT METRICS - HOUR-BAND PROFITABILITY")
print("=" * 75)

columns = [
    "hour_band",
    "order_count",
    "aov",
    "rider_cost_per_order",
    "total_contribution_margin",
    "cm_per_order",
    "profitability_status"
]

print("\nNETWORK HOUR-BAND PROFITABILITY\n")

print(
    band_summary[columns]
    .round(2)
    .to_string(index=False, na_rep="N/A")
)

print("\nCITY AND HOUR-BAND PROFITABILITY\n")

print(
    city_band_summary[
        ["city"] + columns
    ]
    .round(2)
    .to_string(index=False, na_rep="N/A")
)

print("\nINDIVIDUAL HOUR PROFITABILITY\n")

print(
    hourly_summary[
        [
            "hour",
            "order_count",
            "cm_per_order",
            "total_contribution_margin",
            "profitability_status"
        ]
    ]
    .round(2)
    .to_string(index=False, na_rep="N/A")
)

print("\nREPORT COVERAGE\n")

coverage = pd.DataFrame({
    "report": [
        "Hour-band profitability",
        "City-hour-band profitability",
        "Hourly profitability",
        "City-hourly profitability",
        "Weekday-hourly profitability"
    ],
    "rows": [
        len(band_summary),
        len(city_band_summary),
        len(hourly_summary),
        len(city_hourly_summary),
        len(weekday_hourly_summary)
    ]
})

print(
    coverage.to_string(index=False)
)

print("\nHOURS WITH NO DELIVERED ORDERS\n")

print(
    hourly_summary.loc[
        hourly_summary["order_count"].eq(0),
        [
            "hour",
            "order_count",
            "cm_per_order",
            "profitability_status"
        ]
    ].to_string(index=False, na_rep="N/A")
)

print("\nFINANCIAL RECONCILIATION\n")

print(
    reconciliation.round(2).to_string(index=False)
)

print("\nAll report coverage checks passed.")
print("All financial reconciliation checks passed.")

print("\nHOURLY PROFITABILITY COMPLETED SUCCESSFULLY")
print("=" * 75)
