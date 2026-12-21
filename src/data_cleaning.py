
from pathlib import Path
import pandas as pd
import json

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"

PROCESSED.mkdir(parents=True, exist_ok=True)
REPORTS.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(RAW / "orders.csv", low_memory=False)
audit = {}

audit["raw_rows"] = len(df)

audit["raw_utc_rows"] = int(
    df["created_at"].str.endswith("Z").sum()
)

audit["duplicates_removed"] = int(
    df.duplicated().sum()
)

df = df.drop_duplicates().copy()

audit["rows_after_deduplication"] = len(df)

audit["test_orders_removed"] = int(
    df["is_test"].sum()
)

df = df.loc[~df["is_test"]].copy()

city_map = {
    "bangalore": "Bengaluru",
    "bengaluru": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram"
}

normalized = (
    df["city"]
    .str.strip()
    .str.lower()
    .map(city_map)
)

assert normalized.notna().all(), "Unknown city detected"

audit["city_rows_corrected"] = int(
    df["city"].ne(normalized).sum()
)

df["city"] = normalized


utc_mask = df["created_at"].str.endswith("Z")

utc_times = pd.to_datetime(
    df.loc[utc_mask, "created_at"],
    utc=True,
    errors="raise"
).dt.tz_convert(
    "Asia/Kolkata"
).dt.tz_localize(None)

ist_times = pd.to_datetime(
    df.loc[~utc_mask, "created_at"],
    errors="raise"
)

df["created_at_ist"] = pd.concat(
    [utc_times, ist_times]
).reindex(df.index)

audit["utc_rows_converted"] = int(
    utc_mask.sum()
)

business_columns = [
    col for col in df.columns
    if col not in ["created_at", "source_system"]
]

audit["duplicates_after_normalization"] = int(
    df.duplicated(subset=business_columns).sum()
)

df = df.drop_duplicates(
    subset=business_columns
).copy()

audit["total_duplicates_removed"] = (
    audit["duplicates_removed"]
    + audit["duplicates_after_normalization"]
)

df["hour"] = df["created_at_ist"].dt.hour

df["date"] = (
    df["created_at_ist"].dt.normalize()
)

df["period"] = "Day"

df.loc[
    df["hour"].between(0, 3),
    "period"
] = "Night"

df["since_launch"] = (
    df["created_at_ist"]
    >= pd.Timestamp("2026-09-28")
)

df["week"] = (
    (
        df["date"] - pd.Timestamp("2026-08-03")
    ).dt.days // 7
) + 1

audit["missing_promo_codes"] = int(
    df["promo_code"].isna().sum()
)

delivered = df[
    df["status"] == "DELIVERED"
].copy()

refunds = df[
    df["status"] == "REFUNDED"
].copy()

cancelled = df[
    df["status"] == "CANCELLED"
].copy()


delivered["on_time"] = (
    delivered["delivered_minutes"]
    <= delivered["promised_minutes"]
)

for table, key in [
    ("customers", "customer_id"),
    ("stores", "store_id"),
    ("riders", "rider_id")
]:
    master = pd.read_csv(RAW / f"{table}.csv")

    audit[f"invalid_{key}"] = int(
        (~df[key].isin(master[key])).sum()
    )

    assert audit[f"invalid_{key}"] == 0, (
        f"Invalid {key} detected"
    )

audit["cleaned_transaction_rows"] = len(df)
audit["delivered_orders"] = len(delivered)
audit["refund_rows"] = len(refunds)
audit["cancelled_orders"] = len(cancelled)

audit["missing_delivered_duration"] = int(
    delivered["delivered_minutes"].isna().sum()
)

audit["remaining_duplicates"] = int(
    df.duplicated(subset=business_columns).sum()
)

audit["remaining_test_orders"] = int(
    df["is_test"].sum()
)

audit["invalid_timestamps"] = int(
    df["created_at_ist"].isna().sum()
)

audit["repeated_delivered_order_ids"] = int(
    delivered["order_id"].duplicated().sum()
)
# Reconcile refunds with original delivered orders
refunds["original_order_id"] = (
    refunds["order_id"].str.replace(
        r"-R$", "", regex=True
    )
)

audit["matched_refund_rows"] = int(
    refunds["original_order_id"]
    .isin(delivered["order_id"])
    .sum()
)

audit["unmatched_refund_rows"] = int(
    (~refunds["original_order_id"]
     .isin(delivered["order_id"])).sum()
)

assert (
    audit["matched_refund_rows"]
    + audit["unmatched_refund_rows"]
    == len(refunds)
), "Refund reconciliation failed"

assert audit["remaining_duplicates"] == 0, (
    "Duplicate transactions remain"
)

assert audit["remaining_test_orders"] == 0, (
    "Test orders remain"
)

assert audit["invalid_timestamps"] == 0, (
    "Invalid timestamps detected"
)

assert audit["missing_delivered_duration"] == 0, (
    "Missing delivered-order duration"
)

assert refunds["gmv"].lt(0).all(), (
    "Unexpected non-negative refund GMV"
)

assert len(df) == (
    len(delivered)
    + len(refunds)
    + len(cancelled)
), "Transaction status counts do not match"

assert audit["raw_rows"] == (
    audit["cleaned_transaction_rows"]
    + audit["total_duplicates_removed"]
    + audit["test_orders_removed"]
), "Row reconciliation failed"

assert df["city"].isin([
    "Bengaluru",
    "Mumbai",
    "Hyderabad",
    "Gurugram"
]).all(), "Invalid city detected"


df.to_parquet(
    PROCESSED / "cleaned_transactions.parquet",
    index=False
)

delivered.to_parquet(
    PROCESSED / "delivered_orders.parquet",
    index=False
)

refunds.to_parquet(
    PROCESSED / "refunds.parquet",
    index=False
)

cancelled.to_parquet(
    PROCESSED / "cancelled_orders.parquet",
    index=False
)

with open(
    REPORTS / "data_quality_audit.json",
    "w",
    encoding="utf-8"
) as f:
    json.dump(audit, f, indent=4)

audit_df = pd.DataFrame(
    list(audit.items()),
    columns=["metric", "value"]
)

audit_df.to_csv(
    REPORTS / "data_quality_audit.csv",
    index=False
)

print("=" * 65)
print("MIDNIGHT METRICS - DATA CLEANING REPORT")
print("=" * 65)

for key, value in audit.items():
    label = key.replace("_", " ").title()
    print(f"{label:40}: {value:,}")

print("=" * 65)

if audit["repeated_delivered_order_ids"] > 0:
    print("WARNING: Repeated delivered order IDs need review.")

if audit["unmatched_refund_rows"] > 0:
    print("WARNING: Unmatched refund rows need review.")

print("DATA CLEANING COMPLETED SUCCESSFULLY")
print("Processed datasets saved in data/processed/")
print("Audit reports saved in reports/")
print("=" * 65)
