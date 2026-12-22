
from pathlib import Path
import pandas as pd
import numpy as np
import pytest
from scipy.stats import ttest_ind, chisquare, t

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
RAW = ROOT / "data" / "raw"


@pytest.fixture(scope="module")
def customers():
    return pd.read_parquet(
        DATA / "experiment_customer_metrics.parquet"
    )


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


def test_total_assigned_customers(customers):
    assert len(customers) == 42000


def test_unique_customers(customers):
    assert customers["customer_id"].is_unique


def test_valid_experiment_groups(customers):
    assert set(customers["experiment_group"]) == {
        "control", "free_delivery"
    }


def test_control_group_size(control):
    assert len(control) == 20902


def test_treatment_group_size(treatment):
    assert len(treatment) == 21098


def test_assignment_reconciliation(customers):
    raw = pd.read_csv(
        RAW / "experiment_assignment.csv"
    )

    actual = customers.set_index(
        "customer_id"
    )["experiment_group"].sort_index()

    expected = raw.set_index(
        "customer_id"
    )["experiment_group"].sort_index()

    pd.testing.assert_series_equal(
        actual, expected, check_dtype=False
    )


def test_sample_ratio_mismatch(control, treatment):
    observed = [len(control), len(treatment)]

    result = chisquare(
        observed, f_exp=[21000, 21000]
    )

    assert result.pvalue > 0.05
    assert result.pvalue == pytest.approx(
        0.338879, abs=0.00001
    )


def test_zero_order_customers_included(customers):
    assert (customers["night_orders"] == 0).any()


def test_nonnegative_order_counts(customers):
    assert customers["night_orders"].ge(0).all()
    assert customers["day_orders"].ge(0).all()


def test_control_night_orders(control):
    assert control["night_orders"].sum() == 13589


def test_treatment_night_orders(treatment):
    assert treatment["night_orders"].sum() == 15754


def test_total_night_orders(customers):
    assert customers["night_orders"].sum() == 29343


def test_total_day_orders(customers):
    assert customers["day_orders"].sum() == 144383


def test_control_orders_per_customer(control):
    assert control["night_orders"].mean() == pytest.approx(
        0.650129, abs=0.00001
    )


def test_treatment_orders_per_customer(treatment):
    assert treatment["night_orders"].mean() == pytest.approx(
        0.746706, abs=0.00001
    )


def test_relative_demand_lift(control, treatment):
    c = control["night_orders"].mean()
    tr = treatment["night_orders"].mean()

    lift = (tr / c - 1) * 100

    assert lift == pytest.approx(14.85, abs=0.01)


def test_absolute_demand_effect(control, treatment):
    difference = (
        treatment["night_orders"].mean()
        - control["night_orders"].mean()
    )

    assert difference == pytest.approx(
        0.096577, abs=0.00001
    )


def test_demand_statistical_significance(control, treatment):
    result = ttest_ind(
        treatment["night_orders"],
        control["night_orders"],
        equal_var=False
    )

    assert result.pvalue < 0.05
    assert result.pvalue == pytest.approx(
        1.660975e-10, rel=0.001
    )


def test_demand_confidence_interval(control, treatment):
    x = treatment["night_orders"]
    y = control["night_orders"]

    difference = x.mean() - y.mean()

    vx = x.var(ddof=1) / len(x)
    vy = y.var(ddof=1) / len(y)

    se = np.sqrt(vx + vy)

    df = (vx + vy) ** 2 / (
        vx ** 2 / (len(x) - 1)
        + vy ** 2 / (len(y) - 1)
    )

    margin = t.ppf(0.975, df) * se

    lower = difference - margin
    upper = difference + margin

    assert lower == pytest.approx(
        0.066960, abs=0.00001
    )

    assert upper == pytest.approx(
        0.126193, abs=0.00001
    )

    assert lower > 0


def test_incremental_night_orders(control, treatment):
    difference = (
        treatment["night_orders"].mean()
        - control["night_orders"].mean()
    )

    incremental = difference * len(treatment)

    assert incremental == pytest.approx(
        2037.57468, abs=0.1
    )


def test_night_conversion_not_significant(control, treatment):
    result = ttest_ind(
        treatment["night_orders"].gt(0).astype(float),
        control["night_orders"].gt(0).astype(float),
        equal_var=False
    )

    assert result.pvalue > 0.05


def test_daytime_demand_not_significant(control, treatment):
    result = ttest_ind(
        treatment["day_orders"],
        control["day_orders"],
        equal_var=False
    )

    assert result.pvalue == pytest.approx(
        0.275170, abs=0.0001
    )


def test_experiment_reports_exist():
    files = [
        "experiment_group_summary.csv",
        "experiment_statistical_tests.csv",
        "experiment_analysis.json"
    ]

    for name in files:
        path = REPORTS / name
        assert path.exists()
        assert path.stat().st_size > 0


def test_statistical_report_valid_pvalues():
    report = pd.read_csv(
        REPORTS / "experiment_statistical_tests.csv"
    )

    assert report["p_value"].notna().all()
    assert report["p_value"].between(0, 1).all()
