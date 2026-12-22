
from pathlib import Path
import pandas as pd
import pytest
import json

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"


@pytest.fixture(scope="module")
def orders():
    return pd.read_parquet(DATA / "delivered_orders.parquet")


@pytest.fixture(scope="module")
def refunds():
    return pd.read_parquet(DATA / "refunds.parquet")


@pytest.fixture(scope="module")
def audit():
    with open(REPORTS / "data_quality_audit.json") as f:
        return json.load(f)


def test_delivered_order_count(orders):
    assert len(orders) == 316981


def test_unique_order_ids(orders):
    assert orders["order_id"].is_unique


def test_no_duplicate_rows(orders):
    assert orders.duplicated().sum() == 0


def test_no_test_orders(orders):
    assert not orders["is_test"].any()


def test_valid_order_status(orders):
    assert orders["status"].eq("DELIVERED").all()


def test_valid_cities(orders):
    expected = {
        "Bengaluru", "Mumbai",
        "Hyderabad", "Gurugram"
    }
    assert set(orders["city"]) == expected


def test_valid_timestamps(orders):
    assert orders["created_at_ist"].notna().all()


def test_valid_hours(orders):
    assert orders["hour"].between(0, 23).all()


def test_no_missing_delivery_duration(orders):
    assert orders["delivered_minutes"].notna().all()


def test_positive_delivered_gmv(orders):
    assert orders["gmv"].gt(0).all()


def test_refund_count(refunds):
    assert len(refunds) == 10005


def test_negative_refund_gmv(refunds):
    assert refunds["gmv"].lt(0).all()


def test_refund_reconciliation(orders, refunds):
    assert refunds["original_order_id"].isin(
        orders["order_id"]
    ).all()


def test_audit_report_exists(audit):
    assert isinstance(audit, dict)
    assert len(audit) > 0
