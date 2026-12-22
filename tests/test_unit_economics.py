
from pathlib import Path
import pandas as pd
import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"


@pytest.fixture(scope="module")
def orders():
    return pd.read_parquet(DATA / "order_economics.parquet")


@pytest.fixture(scope="module")
def launch(orders):
    return orders[orders["since_launch"]].copy()


@pytest.fixture(scope="module")
def night(launch):
    return launch[launch["period"].str.lower() == "night"]


@pytest.fixture(scope="module")
def day(launch):
    return launch[launch["period"].str.lower() == "day"]


@pytest.fixture(scope="module")
def store_nights():
    return pd.read_parquet(
        DATA / "store_night_economics.parquet"
    )


def test_order_count(orders):
    assert len(orders) == 316981


def test_net_gmv_formula(orders):
    assert np.allclose(
        orders["net_gmv"],
        orders["gmv"] - orders["refund_amount"]
    )


def test_net_sales_formula(orders):
    assert np.allclose(
        orders["net_sales"],
        orders["gmv"] - orders["discount"]
    )


def test_gross_margin_formula(orders):
    assert np.allclose(
        orders["gross_margin"],
        orders["net_sales"] * 0.22
    )


def test_net_revenue_formula(orders):
    assert np.allclose(
        orders["net_revenue"],
        orders["gross_margin"] + orders["delivery_fee"]
    )


def test_packaging_cost(orders):
    assert np.allclose(orders["packaging_cost"], 7)


def test_variable_cost_formula(orders):
    assert np.allclose(
        orders["variable_cost"],
        orders["rider_cost_per_order"]
        + orders["packaging_cost"]
    )


def test_variable_contribution_formula(orders):
    assert np.allclose(
        orders["cm_before_fixed"],
        orders["net_revenue"] - orders["variable_cost"]
    )


def test_total_cost_formula(orders):
    assert np.allclose(
        orders["total_cost"],
        orders["variable_cost"] + orders["night_store_cost"]
    )


def test_contribution_margin_formula(orders):
    assert np.allclose(
        orders["contribution_margin"],
        orders["net_revenue"] - orders["total_cost"]
    )


def test_day_order_count(day):
    assert len(day) == 144383


def test_night_order_count(night):
    assert len(night) == 29343


def test_day_has_no_night_fixed_cost(day):
    assert np.allclose(day["night_store_cost"], 0)


def test_night_rider_cost(night):
    assert np.allclose(night["rider_cost_per_order"], 58)


def test_night_enabled_stores(store_nights):
    assert store_nights["store_id"].nunique() == 16


def test_store_night_calendar(store_nights):
    assert len(store_nights) == 896
    assert store_nights["date"].nunique() == 56
    assert not store_nights.duplicated(
        ["store_id", "date"]
    ).any()


def test_fixed_cost_per_store_night(store_nights):
    assert np.allclose(store_nights["fixed_cost"], 2300)


def test_total_fixed_cost(store_nights):
    assert store_nights["fixed_cost"].sum() == 2060800


def test_fixed_cost_reconciliation(night, store_nights):
    allocated = night["night_store_cost"].sum()
    unallocated = store_nights["unallocated_fixed_cost"].sum()

    assert allocated + unallocated == pytest.approx(
        store_nights["fixed_cost"].sum(), abs=0.01
    )


def test_day_total_contribution(day):
    assert day["contribution_margin"].sum() == pytest.approx(
        14030313.76, abs=0.02
    )


def test_night_total_contribution(night, store_nights):
    total = (
        night["contribution_margin"].sum()
        - store_nights["unallocated_fixed_cost"].sum()
    )

    assert total == pytest.approx(-631513.43, abs=0.02)


def test_day_cm_per_order(day):
    assert day["contribution_margin"].mean() == pytest.approx(
        97.17, abs=0.01
    )


def test_night_cm_per_order(night, store_nights):
    total = (
        night["contribution_margin"].sum()
        - store_nights["unallocated_fixed_cost"].sum()
    )

    assert total / len(night) == pytest.approx(
        -21.52, abs=0.01
    )


def test_network_contribution(launch, store_nights):
    total = (
        launch["contribution_margin"].sum()
        - store_nights["unallocated_fixed_cost"].sum()
    )

    assert total == pytest.approx(
        13398800.33, abs=0.03
    )


def test_no_missing_financial_values(orders):
    columns = [
        "net_gmv",
        "net_revenue",
        "variable_cost",
        "total_cost",
        "contribution_margin"
    ]

    assert orders[columns].notna().all().all()
    assert np.isfinite(orders[columns].to_numpy()).all()
