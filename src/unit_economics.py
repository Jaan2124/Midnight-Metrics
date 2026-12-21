
from pathlib import Path
import pandas as pd
import numpy as np
import json

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"

REPORTS.mkdir(parents=True, exist_ok=True)

# 1. Load cleaned data
orders = pd.read_parquet(
    PROCESSED / "delivered_orders.parquet"
)

refunds = pd.read_parquet(
    PROCESSED / "refunds.parquet"
)

stores = pd.read_csv(RAW / "stores.csv")

rider_costs = pd.read_csv(
    RAW / "cost_rider_by_hour.csv"
)

with open(RAW / "cost_sheet.json") as f:
    costs = json.load(f)

MARGIN = costs["gross_margin_on_goods"]
PACKAGING = costs["packaging_cost_per_order"]
NIGHT_COST = costs[
    "night_store_cost_per_store_per_night_inr"
]

LAUNCH = pd.Timestamp("2026-09-28")

# 16-week study period starting August 3
END_DATE = pd.Timestamp("2026-11-22")

# 2. Validate reference data
assert stores["store_id"].is_unique
assert rider_costs["hour"].is_unique
assert set(rider_costs["hour"]) == set(range(24))
assert orders["order_id"].is_unique

# 3. Calculate refund amounts
refund_totals = (
    refunds.groupby("original_order_id")["gmv"]
    .sum()
    .mul(-1)
    .rename("refund_amount")
)

orders = orders.merge(
    refund_totals,
    left_on="order_id",
    right_index=True,
    how="left",
    validate="one_to_one"
)

orders["refund_amount"] = (
    orders["refund_amount"].fillna(0)
)

orders["net_gmv"] = (
    orders["gmv"] - orders["refund_amount"]
)

# 4. Merge rider costs
orders = orders.merge(
    rider_costs,
    on="hour",
    how="left",
    validate="many_to_one"
)

assert orders["rider_cost_per_order"].notna().all()

# 5. Merge store information
orders = orders.merge(
    stores[["store_id", "night_enabled"]],
    on="store_id",
    how="left",
    validate="many_to_one"
)

assert orders["night_enabled"].notna().all()

# 6. Calculate order-level economics
orders["net_sales"] = (
    orders["gmv"] - orders["discount"]
)

orders["gross_margin"] = (
    orders["net_sales"] * MARGIN
)

orders["net_revenue"] = (
    orders["gross_margin"]
    + orders["delivery_fee"]
)

orders["packaging_cost"] = PACKAGING

orders["variable_cost"] = (
    orders["rider_cost_per_order"]
    + orders["packaging_cost"]
)

orders["cm_before_fixed"] = (
    orders["net_revenue"]
    - orders["variable_cost"]
)

# 7. Create complete store-night calendar
# Includes nights with zero delivered orders

enabled_stores = stores[
    stores["night_enabled"]
][["store_id", "city"]].copy()

dates = pd.DataFrame({
    "date": pd.date_range(
        LAUNCH, END_DATE, freq="D"
    )
})

store_nights = enabled_stores.merge(
    dates, how="cross"
)

# 8. Identify eligible night orders
night_mask = (
    orders["period"].eq("Night")
    & orders["date"].between(LAUNCH, END_DATE)
    & orders["night_enabled"]
)

night_orders = orders.loc[night_mask].copy()

night_counts = (
    night_orders
    .groupby(["store_id", "date"])
    .size()
    .reset_index(name="night_order_count")
)

store_nights = store_nights.merge(
    night_counts,
    on=["store_id", "date"],
    how="left",
    validate="one_to_one"
)

store_nights["night_order_count"] = (
    store_nights["night_order_count"]
    .fillna(0)
    .astype(int)
)

store_nights["fixed_cost"] = NIGHT_COST

store_nights["zero_order_night"] = (
    store_nights["night_order_count"].eq(0)
)

store_nights["allocated_cost_per_order"] = (
    NIGHT_COST
    / store_nights["night_order_count"].replace(
        0, np.nan
    )
).fillna(0)

store_nights["unallocated_fixed_cost"] = (
    np.where(
        store_nights["zero_order_night"],
        NIGHT_COST,
        0
    )
)

# 9. Allocate fixed costs to eligible orders
orders = orders.merge(
    store_nights[
        [
            "store_id",
            "date",
            "allocated_cost_per_order"
        ]
    ],
    on=["store_id", "date"],
    how="left",
    validate="many_to_one"
)

orders["night_store_cost"] = np.where(
    orders["period"].eq("Night")
    & orders["date"].between(LAUNCH, END_DATE)
    & orders["night_enabled"],
    orders["allocated_cost_per_order"].fillna(0),
    0
)

orders = orders.drop(
    columns=["allocated_cost_per_order"]
)

orders["total_cost"] = (
    orders["variable_cost"]
    + orders["night_store_cost"]
)

orders["contribution_margin"] = (
    orders["net_revenue"]
    - orders["total_cost"]
)

# 10. Validate fixed cost allocation
total_fixed = store_nights["fixed_cost"].sum()

allocated_fixed = orders["night_store_cost"].sum()

unallocated_fixed = (
    store_nights["unallocated_fixed_cost"].sum()
)

assert np.isclose(
    total_fixed,
    allocated_fixed + unallocated_fixed
), "Fixed cost reconciliation failed"

# 11. Since-launch summary
launch_orders = orders[
    orders["date"].between(LAUNCH, END_DATE)
].copy()

summary = (
    launch_orders.groupby("period")
    .agg(
        order_count=("order_id", "count"),
        gmv=("gmv", "sum"),
        refunds=("refund_amount", "sum"),
        net_gmv=("net_gmv", "sum"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost_per_order", "sum"),
        packaging_cost=("packaging_cost", "sum"),
        allocated_fixed_cost=("night_store_cost", "sum"),
        order_contribution=("contribution_margin", "sum"),
        aov=("gmv", "mean"),
        on_time_rate=("on_time", "mean")
    )
    .reset_index()
)

summary["unallocated_fixed_cost"] = np.where(
    summary["period"].eq("Night"),
    unallocated_fixed,
    0
)

summary["total_contribution_margin"] = (
    summary["order_contribution"]
    - summary["unallocated_fixed_cost"]
)

summary["cm_per_order"] = (
    summary["total_contribution_margin"]
    / summary["order_count"]
)

summary["refund_rate_pct"] = (
    summary["refunds"] / summary["gmv"] * 100
)

summary["on_time_pct"] = (
    summary["on_time_rate"] * 100
)

# 12. City-level profitability
city_summary = (
    launch_orders.groupby(["city", "period"])
    .agg(
        order_count=("order_id", "count"),
        gmv=("gmv", "sum"),
        net_gmv=("net_gmv", "sum"),
        net_revenue=("net_revenue", "sum"),
        order_contribution=("contribution_margin", "sum")
    )
    .reset_index()
)

# Preserve cities with fixed costs but no night orders
night_city_rows = enabled_stores[["city"]].drop_duplicates()
night_city_rows["period"] = "Night"

city_summary = city_summary.merge(
    night_city_rows,
    on=["city", "period"],
    how="outer"
)

numeric_columns = city_summary.select_dtypes(
    include="number"
).columns

city_summary[numeric_columns] = (
    city_summary[numeric_columns].fillna(0)
)

zero_cost_by_city = (
    store_nights.groupby("city")[
        "unallocated_fixed_cost"
    ]
    .sum()
)

city_summary["unallocated_fixed_cost"] = np.where(
    city_summary["period"].eq("Night"),
    city_summary["city"].map(
        zero_cost_by_city
    ).fillna(0),
    0
)

city_summary["total_contribution_margin"] = (
    city_summary["order_contribution"]
    - city_summary["unallocated_fixed_cost"]
)

city_summary["cm_per_order"] = (
    city_summary["total_contribution_margin"]
    / city_summary["order_count"].replace(0, np.nan)
)

# 13. Reconcile summary totals
assert np.isclose(
    city_summary["total_contribution_margin"].sum(),
    summary["total_contribution_margin"].sum()
)

# 14. Save results
orders.to_parquet(
    PROCESSED / "order_economics.parquet",
    index=False
)

store_nights.to_parquet(
    PROCESSED / "store_night_economics.parquet",
    index=False
)

summary.to_csv(
    REPORTS / "unit_economics_summary.csv",
    index=False
)

city_summary.to_csv(
    REPORTS / "city_profitability.csv",
    index=False
)

audit = {
    "delivered_orders": len(orders),
    "night_enabled_stores": len(enabled_stores),
    "operating_nights": len(dates),
    "total_store_nights": len(store_nights),
    "zero_order_store_nights": int(
        store_nights["zero_order_night"].sum()
    ),
    "total_fixed_cost": float(total_fixed),
    "allocated_fixed_cost": float(allocated_fixed),
    "unallocated_fixed_cost": float(unallocated_fixed),
    "orders_outside_study_period": int(
        (~orders["date"].between(
            pd.Timestamp("2026-08-03"), END_DATE
        )).sum()
    ),
    "night_orders_at_disabled_stores": int(
        (
            launch_orders["period"].eq("Night")
            & ~launch_orders["night_enabled"]
        ).sum()
    )
}

with open(
    REPORTS / "unit_economics_audit.json", "w"
) as f:
    json.dump(audit, f, indent=4)

# 15. Display results
print("=" * 65)
print("MIDNIGHT METRICS - UNIT ECONOMICS")
print("=" * 65)

for key, value in audit.items():
    print(f"{key.replace('_', ' ').title():40}: {value:,.2f}")

print("\nDAY VS NIGHT PROFITABILITY\n")

print(
    summary[
        [
            "period",
            "order_count",
            "net_revenue",
            "total_contribution_margin",
            "cm_per_order",
            "refund_rate_pct",
            "on_time_pct"
        ]
    ].round(2).to_string(index=False)
)

print("\nCITY-WISE NIGHT PROFITABILITY\n")

print(
    city_summary[
        city_summary["period"].eq("Night")
    ][
        [
            "city",
            "order_count",
            "total_contribution_margin",
            "cm_per_order"
        ]
    ].sort_values(
        "cm_per_order"
    ).round(2).to_string(index=False)
)

print("\nUNIT ECONOMICS COMPLETED SUCCESSFULLY")
print("=" * 65)
