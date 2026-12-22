
from pathlib import Path
import pandas as pd
import pytest
from scipy.stats import ttest_ind

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"


@pytest.fixture(scope="module")
def customers():
    return pd.read_parquet(
        DATA / "daytime_customer_metrics.parquet"
    )


@pytest.fixture(scope="module")
def segments():
    return pd.read_csv(
        REPORTS / "customer_segments.csv"
    ).set_index("segment")


@pytest.fixture(scope="module")
def control(customers):
    return customers[
        customers["experiment_group"] == "control"
    ]


@pytest.fixture(scope="module")
def treatment(customers):
    return customers[
        customers["experiment_group"] == "free_delivery"
    ]


def test_total_customers(customers):
    assert len(customers) == 42000


def test_unique_customers(customers):
    assert customers["customer_id"].is_unique


def test_valid_customer_segments(customers):
    assert set(customers["segment"]) == {
        "Day Only",
        "Night Only",
        "Day and Night",
        "Inactive"
    }


def test_day_only_customers(segments):
    assert segments.loc[
        "Day Only", "customer_count"
    ] == 28612


def test_night_only_customers(segments):
    assert segments.loc[
        "Night Only", "customer_count"
    ] == 1228


def test_cross_period_customers(segments):
    assert segments.loc[
        "Day and Night", "customer_count"
    ] == 7740


def test_inactive_customers(segments):
    assert segments.loc[
        "Inactive", "customer_count"
    ] == 4420


def test_segment_reconciliation(segments):
    assert segments["customer_count"].sum() == 42000

    assert segments["customer_share_pct"].sum() == pytest.approx(
        100, abs=0.05
    )


def test_day_only_segment_logic(customers):
    group = customers[
        customers["segment"] == "Day Only"
    ]

    assert group["day_orders"].gt(0).all()
    assert group["night_orders"].eq(0).all()


def test_night_only_segment_logic(customers):
    group = customers[
        customers["segment"] == "Night Only"
    ]

    assert group["day_orders"].eq(0).all()
    assert group["night_orders"].gt(0).all()


def test_cross_period_segment_logic(customers):
    group = customers[
        customers["segment"] == "Day and Night"
    ]

    assert group["day_orders"].gt(0).all()
    assert group["night_orders"].gt(0).all()


def test_inactive_segment_logic(customers):
    group = customers[
        customers["segment"] == "Inactive"
    ]

    assert group["day_orders"].eq(0).all()
    assert group["night_orders"].eq(0).all()


def test_day_order_reconciliation(customers):
    assert customers["day_orders"].sum() == 144383


def test_night_order_reconciliation(customers):
    assert customers["night_orders"].sum() == 29343


def test_day_contribution_reconciliation(customers):
    assert customers["day_cm"].sum() == pytest.approx(
        14030313.76, abs=0.05
    )


def test_night_contribution_reconciliation(customers):
    assert customers["night_cm"].sum() == pytest.approx(
        -631513.43, abs=0.05
    )


def test_cross_period_contribution(segments):
    assert segments.loc[
        "Day and Night", "total_cm"
    ] == pytest.approx(
        2454650.51, abs=0.05
    )


def test_night_only_segment_loss(segments):
    assert segments.loc[
        "Night Only", "total_cm"
    ] == pytest.approx(
        -91910.66, abs=0.05
    )


def test_cross_period_customer_share(customers):
    night_customers = customers[
        customers["night_orders"] > 0
    ]

    share = (
        night_customers["day_orders"].gt(0).mean()
        * 100
    )

    assert share == pytest.approx(
        86.31, abs=0.01
    )


def test_daytime_order_spillover(control, treatment):
    result = ttest_ind(
        treatment["day_orders"],
        control["day_orders"],
        equal_var=False
    )

    assert result.pvalue == pytest.approx(
        0.275170, abs=0.0001
    )


def test_daytime_profitability_spillover(control, treatment):
    result = ttest_ind(
        treatment["day_cm"],
        control["day_cm"],
        equal_var=False
    )

    assert result.pvalue == pytest.approx(
        0.106199, abs=0.0001
    )


def test_daytime_city_reconciliation():
    cities = pd.read_csv(
        REPORTS / "daytime_city_summary.csv"
    )

    assert len(cities) == 4

    assert cities["delivered_orders"].sum() == 144383

    assert cities["total_cm"].sum() == pytest.approx(
        14030313.76, abs=0.05
    )


def test_daytime_reports_exist():
    files = [
        "customer_segments.csv",
        "daytime_experiment_summary.csv",
        "daytime_statistical_tests.csv",
        "daytime_city_summary.csv",
        "daytime_customer_analysis.md"
    ]

    for name in files:
        path = REPORTS / name
        assert path.exists()
        assert path.stat().st_size > 0
