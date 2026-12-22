
from pathlib import Path
import pandas as pd
import pytest
from scipy.stats import ttest_ind

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"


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


def test_control_night_contribution(control):
    assert control["night_cm"].mean() == pytest.approx(
        -5.405774, abs=0.001
    )


def test_treatment_night_contribution(treatment):
    assert treatment["night_cm"].mean() == pytest.approx(
        -24.576829, abs=0.001
    )


def test_night_contribution_effect(control, treatment):
    effect = (
        treatment["night_cm"].mean()
        - control["night_cm"].mean()
    )

    assert effect == pytest.approx(
        -19.171055, abs=0.001
    )


def test_control_variable_contribution(control):
    assert control[
        "night_cm_before_fixed"
    ].mean() == pytest.approx(
        40.298440, abs=0.001
    )


def test_treatment_variable_contribution(treatment):
    assert treatment[
        "night_cm_before_fixed"
    ].mean() == pytest.approx(
        27.821053, abs=0.001
    )


def test_incremental_night_variable_loss(control, treatment):
    effect = (
        treatment["night_cm_before_fixed"].mean()
        - control["night_cm_before_fixed"].mean()
    )

    incremental = effect * len(treatment)

    assert incremental == pytest.approx(
        -263247.90, abs=1
    )


def test_incremental_total_contribution(control, treatment):
    effect = (
        treatment["total_cm_before_night_fixed"].mean()
        - control["total_cm_before_night_fixed"].mean()
    )

    incremental = effect * len(treatment)

    assert incremental == pytest.approx(
        -157497.20, abs=1
    )


def test_night_profitability_significance(control, treatment):
    result = ttest_ind(
        treatment["night_cm_before_fixed"],
        control["night_cm_before_fixed"],
        equal_var=False
    )

    assert result.pvalue < 0.05

    assert (
        treatment["night_cm_before_fixed"].mean()
        < control["night_cm_before_fixed"].mean()
    )


def test_total_profitability_significance(control, treatment):
    result = ttest_ind(
        treatment["total_cm_before_night_fixed"],
        control["total_cm_before_night_fixed"],
        equal_var=False
    )

    assert result.pvalue == pytest.approx(
        0.020353, abs=0.0001
    )


def test_treatment_delivery_fee(treatment):
    assert treatment["night_delivery_fee"].sum() == pytest.approx(
        0, abs=0.01
    )


def test_control_delivery_fee(control):
    assert control["night_delivery_fee"].mean() == pytest.approx(
        16.253229, abs=0.001
    )


def test_network_night_contribution(customers):
    assert customers["night_cm"].sum() == pytest.approx(
        -631513.43, abs=0.05
    )


def test_demand_profitability_tradeoff(control, treatment):
    assert (
        treatment["night_orders"].mean()
        > control["night_orders"].mean()
    )

    assert (
        treatment["night_cm_before_fixed"].mean()
        < control["night_cm_before_fixed"].mean()
    )
