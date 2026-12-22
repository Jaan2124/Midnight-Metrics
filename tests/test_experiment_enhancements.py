
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy import stats


ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
PROCESSED = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw"

CONTROL = "control"
TREATMENT = "free_delivery"


@pytest.fixture(scope="module")
def reports():

    filenames = {
        "integrity": "experiment_assignment_integrity.csv",
        "balance": "experiment_prelaunch_balance.csv",
        "city": "experiment_city_balance.csv",
        "aov": "experiment_aov_tests.csv",
        "frequency": "experiment_frequency_decomposition.csv",
        "weekly": "experiment_weekly_effects.csv",
        "novelty": "experiment_novelty_effect.csv"
    }

    return {
        key: pd.read_csv(REPORTS / filename)
        for key, filename in filenames.items()
    }


@pytest.fixture(scope="module")
def metrics():

    return pd.read_parquet(
        PROCESSED / "experiment_customer_metrics.parquet"
    )


@pytest.fixture(scope="module")
def panel():

    return pd.read_parquet(
        PROCESSED / "experiment_weekly_customer_metrics.parquet"
    )


@pytest.fixture(scope="module")
def assignments():

    return pd.read_csv(
        RAW / "experiment_assignment.csv",
        parse_dates=["assigned_at"]
    )


@pytest.fixture(scope="module")
def integrity(reports):

    return reports["integrity"].set_index(
        "metric"
    )["value"]


# 1. Assignment integrity

def test_assignment_count(assignments):

    assert len(assignments) == 42000


def test_unique_assignments(assignments):

    assert assignments["customer_id"].is_unique


def test_assignment_date(assignments):

    assert assignments["assigned_at"].eq(
        pd.Timestamp("2026-09-28")
    ).all()


def test_experiment_groups(assignments):

    assert set(assignments["experiment_group"]) == {
        CONTROL, TREATMENT
    }


def test_control_population(assignments):

    assert assignments["experiment_group"].eq(
        CONTROL
    ).sum() == 20902


def test_treatment_population(assignments):

    assert assignments["experiment_group"].eq(
        TREATMENT
    ).sum() == 21098


@pytest.mark.parametrize(
    "metric",
    [
        "Duplicate assignments",
        "Unmatched customers",
        "Assignment date mismatches"
    ]
)
def test_integrity_errors_zero(integrity, metric):

    assert integrity[metric] == 0


def test_srm_p_value(integrity):

    expected = stats.chisquare(
        [20902, 21098],
        f_exp=[21000, 21000]
    ).pvalue

    assert integrity["SRM p-value"] == pytest.approx(
        expected
    )


def test_no_detected_srm(integrity):

    assert integrity["SRM p-value"] > 0.05


# 2. Baseline balance

def test_baseline_metrics_coverage(reports):

    assert set(reports["balance"]["metric"]) == {
        "tenure_days",
        "pre_orders",
        "pre_gmv",
        "pre_cm",
        "pre_active"
    }


def test_baseline_practical_balance(reports):

    assert reports["balance"][
        "standardized_mean_difference"
    ].abs().lt(0.1).all()


def test_baseline_balance_flags(reports):

    assert reports["balance"][
        "balance_flag"
    ].eq("Balanced").all()


def test_baseline_significant_differences_retained(
    reports
):

    data = reports["balance"].set_index("metric")

    assert data.loc["tenure_days", "p_value"] < 0.05
    assert data.loc["pre_active", "p_value"] < 0.05


def test_city_coverage(reports):

    assert set(reports["city"]["city"]) == {
        "Bengaluru",
        "Gurugram",
        "Hyderabad",
        "Mumbai"
    }


def test_city_control_population(reports):

    assert reports["city"][
        "control_customers"
    ].sum() == 20902


def test_city_treatment_population(reports):

    assert reports["city"][
        "treatment_customers"
    ].sum() == 21098


@pytest.mark.parametrize(
    "column",
    [
        "control_share_pct",
        "treatment_share_pct"
    ]
)
def test_city_shares(reports, column):

    assert reports["city"][column].sum() == (
        pytest.approx(100)
    )


def test_city_practical_balance(reports):

    assert reports["city"][
        "standardized_mean_difference"
    ].abs().lt(0.1).all()


# 3. AOV analysis

def test_aov_metric_coverage(reports):

    assert set(reports["aov"]["metric"]) == {
        "night_aov",
        "day_aov"
    }


@pytest.mark.parametrize("period", ["night", "day"])
@pytest.mark.parametrize(
    "group, mean_column",
    [
        (CONTROL, "control_mean"),
        (TREATMENT, "treatment_mean")
    ]
)
def test_aov_ratio_formula(
    reports, metrics, period, group, mean_column
):

    data = metrics.loc[
        metrics["experiment_group"].eq(group)
    ]

    expected = (
        data[f"{period}_gmv"].sum()
        / data[f"{period}_orders"].sum()
    )

    result = reports["aov"].set_index("metric")

    actual = result.loc[
        f"{period}_aov",
        mean_column
    ]

    assert actual == pytest.approx(expected)


@pytest.mark.parametrize("period", ["night", "day"])
def test_aov_difference(reports, period):

    row = reports["aov"].set_index(
        "metric"
    ).loc[f"{period}_aov"]

    assert row["absolute_difference"] == pytest.approx(
        row["treatment_mean"] - row["control_mean"]
    )


@pytest.mark.parametrize("period", ["night", "day"])
def test_aov_ci_contains_zero(reports, period):

    row = reports["aov"].set_index(
        "metric"
    ).loc[f"{period}_aov"]

    assert row["ci_lower"] < 0
    assert row["ci_upper"] > 0


def test_aov_not_significant(reports):

    assert reports["aov"]["p_value"].gt(0.05).all()

    assert not reports["aov"][
        "significant_at_5pct"
    ].any()


@pytest.mark.parametrize("period", ["night", "day"])
def test_aov_delta_method_inference(
    reports, metrics, period
):

    estimates = []
    variances = []

    for group in [CONTROL, TREATMENT]:

        data = metrics.loc[
            metrics["experiment_group"].eq(group)
        ]

        x = data[f"{period}_gmv"].to_numpy(
            dtype=float
        )

        y = data[f"{period}_orders"].to_numpy(
            dtype=float
        )

        ratio = x.mean() / y.mean()

        covariance = np.cov(
            np.vstack([x, y]),
            ddof=1
        )

        gradient = np.array([
            1 / y.mean(),
            -x.mean() / y.mean() ** 2
        ])

        variance = (
            gradient @ covariance @ gradient
        ) / len(data)

        estimates.append(ratio)
        variances.append(variance)

    difference = estimates[1] - estimates[0]

    se = np.sqrt(sum(variances))

    expected_p = 2 * stats.norm.sf(
        abs(difference / se)
    )

    critical = stats.norm.ppf(0.975)

    row = reports["aov"].set_index(
        "metric"
    ).loc[f"{period}_aov"]

    assert row["p_value"] == pytest.approx(
        expected_p
    )

    assert row["ci_lower"] == pytest.approx(
        difference - critical * se
    )

    assert row["ci_upper"] == pytest.approx(
        difference + critical * se
    )


# 4. Frequency decomposition

@pytest.mark.parametrize(
    "group", [CONTROL, TREATMENT]
)
def test_frequency_decomposition(
    reports, metrics, group
):

    data = metrics.loc[
        metrics["experiment_group"].eq(group)
    ]

    row = reports["frequency"].set_index(
        "experiment_group"
    ).loc[group]

    assigned = len(data)
    active = data["night_orders"].gt(0).sum()
    repeat = data["night_orders"].ge(2).sum()
    orders = data["night_orders"].sum()

    assert row["assigned_users"] == assigned
    assert row["active_night_users"] == active
    assert row["repeat_night_users"] == repeat
    assert row["night_orders"] == orders

    assert row["conversion_pct"] == pytest.approx(
        active / assigned * 100
    )

    assert row["orders_per_active_user"] == (
        pytest.approx(orders / active)
    )

    assert row["repeat_rate_active_pct"] == (
        pytest.approx(repeat / active * 100)
    )

    assert row["orders_per_assigned_user"] == (
        pytest.approx(orders / assigned)
    )


def test_frequency_identity(reports):

    data = reports["frequency"]

    expected = (
        data["conversion_pct"] / 100
        * data["orders_per_active_user"]
    )

    np.testing.assert_allclose(
        data["orders_per_assigned_user"],
        expected,
        rtol=0,
        atol=1e-10
    )


# 5. Weekly customer panel

def test_panel_size(panel):

    assert len(panel) == 336000


def test_panel_unique_customer_week(panel):

    assert not panel.duplicated(
        ["customer_id", "experiment_week"]
    ).any()


def test_panel_week_coverage(panel):

    assert set(panel["experiment_week"]) == set(
        range(1, 9)
    )


def test_panel_eight_weeks_per_customer(panel):

    assert panel.groupby(
        "customer_id"
    ).size().eq(8).all()


def test_panel_customer_coverage(
    panel, assignments
):

    assert set(panel["customer_id"]) == set(
        assignments["customer_id"]
    )


def test_panel_assignment_consistency(
    panel, assignments
):

    actual = panel[
        ["customer_id", "experiment_group"]
    ].drop_duplicates()

    expected = assignments[
        ["customer_id", "experiment_group"]
    ]

    pd.testing.assert_frame_equal(
        actual.sort_values("customer_id")
        .reset_index(drop=True),

        expected.sort_values("customer_id")
        .reset_index(drop=True),

        check_dtype=False
    )


def test_panel_order_count(panel, metrics):

    assert panel["night_orders"].sum() == (
        metrics["night_orders"].sum()
    )


def test_panel_gmv_reconciliation(panel, metrics):

    assert panel["night_gmv"].sum() == (
        pytest.approx(
            metrics["night_gmv"].sum(),
            abs=0.01,
            rel=0
        )
    )


def test_panel_margin_reconciliation(
    panel, metrics
):

    assert panel["variable_cm"].sum() == (
        pytest.approx(
            metrics["night_cm_before_fixed"].sum(),
            abs=0.01,
            rel=0
        )
    )


def test_panel_nonnegative_orders(panel):

    assert panel["night_orders"].ge(0).all()


def test_panel_zero_order_customers_retained(panel):

    assert panel["night_orders"].eq(0).any()


# 6. Weekly treatment effects

def test_weekly_report_coverage(reports):

    assert len(reports["weekly"]) == 8

    assert set(
        reports["weekly"]["experiment_week"]
    ) == set(range(1, 9))


@pytest.mark.parametrize(
    "week", range(1, 9)
)
def test_weekly_demand_effect(
    reports, panel, week
):

    data = panel.loc[
        panel["experiment_week"].eq(week)
    ]

    c = data.loc[
        data["experiment_group"].eq(CONTROL),
        "night_orders"
    ]

    t = data.loc[
        data["experiment_group"].eq(TREATMENT),
        "night_orders"
    ]

    row = reports["weekly"].set_index(
        "experiment_week"
    ).loc[week]

    assert len(c) == 20902
    assert len(t) == 21098

    assert row["control_orders"] == c.sum()
    assert row["treatment_orders"] == t.sum()

    assert row["demand_difference"] == pytest.approx(
        t.mean() - c.mean()
    )

    assert row["demand_lift_pct"] == pytest.approx(
        (t.mean() / c.mean() - 1) * 100
    )

    expected_p = stats.ttest_ind(
        t,
        c,
        equal_var=False
    ).pvalue

    assert row["demand_p_value"] == pytest.approx(
        expected_p,
        rel=1e-6,
        abs=1e-30
    )


@pytest.mark.parametrize(
    "week", range(1, 9)
)
def test_weekly_variable_margin_effect(
    reports, panel, week
):

    data = panel.loc[
        panel["experiment_week"].eq(week)
    ]

    c = data.loc[
        data["experiment_group"].eq(CONTROL),
        "variable_cm"
    ]

    t = data.loc[
        data["experiment_group"].eq(TREATMENT),
        "variable_cm"
    ]

    row = reports["weekly"].set_index(
        "experiment_week"
    ).loc[week]

    assert row[
        "variable_cm_difference"
    ] == pytest.approx(
        t.mean() - c.mean()
    )

    expected_p = stats.ttest_ind(
        t,
        c,
        equal_var=False
    ).pvalue

    assert row[
        "variable_cm_p_value"
    ] == pytest.approx(
        expected_p,
        rel=1e-6,
        abs=1e-30
    )


def test_weekly_margin_effects_negative(reports):

    assert reports["weekly"][
        "variable_cm_difference"
    ].lt(0).all()


def test_weekly_margin_bonferroni(reports):

    assert reports["weekly"][
        "variable_cm_p_value"
    ].lt(0.05 / 8).all()


def test_week_one_demand_lift(reports):

    row = reports["weekly"].set_index(
        "experiment_week"
    ).loc[1]

    assert row["demand_lift_pct"] == pytest.approx(
        36.573467,
        abs=0.00001
    )


def test_week_eight_demand_not_significant(reports):

    row = reports["weekly"].set_index(
        "experiment_week"
    ).loc[8]

    assert row["demand_p_value"] > 0.05


# 7. Novelty-effect validation

def test_novelty_effect_negative(reports):

    assert reports["novelty"][
        "effect_change"
    ].iloc[0] < 0


def test_novelty_ci_excludes_zero(reports):

    assert reports["novelty"][
        "ci_upper"
    ].iloc[0] < 0


def test_novelty_statistical_significance(reports):

    assert reports["novelty"][
        "p_value"
    ].iloc[0] < 0.05


def test_novelty_p_value_not_zero(reports):

    assert reports["novelty"][
        "p_value"
    ].iloc[0] > 0


def test_novelty_effect_identity(reports):

    row = reports["novelty"].iloc[0]

    expected = (
        row["late_treatment_effect"]
        - row["early_treatment_effect"]
    )

    assert row["effect_change"] == pytest.approx(
        expected
    )


def test_novelty_customer_level_inference(
    reports, panel
):

    data = panel.copy()

    data["phase"] = np.where(
        data["experiment_week"].le(4),
        "early",
        "late"
    )

    phase = (
        data.groupby(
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

    phase["change"] = (
        phase["late"] - phase["early"]
    )

    c = phase.loc[
        phase["experiment_group"].eq(CONTROL),
        "change"
    ]

    t = phase.loc[
        phase["experiment_group"].eq(TREATMENT),
        "change"
    ]

    result = stats.ttest_ind(
        t,
        c,
        equal_var=False
    )

    ci = result.confidence_interval(
        confidence_level=0.95
    )

    row = reports["novelty"].iloc[0]

    assert row["effect_change"] == pytest.approx(
        t.mean() - c.mean()
    )

    assert row["p_value"] == pytest.approx(
        result.pvalue,
        rel=1e-6,
        abs=1e-30
    )

    assert row["ci_lower"] == pytest.approx(ci.low)

    assert row["ci_upper"] == pytest.approx(ci.high)


def test_novelty_interpretation(reports):

    assert reports["novelty"][
        "interpretation"
    ].iloc[0] == (
        "Evidence of declining treatment effect"
    )


# 8. Statistical reporting validity

@pytest.mark.parametrize(
    "report_name, column",
    [
        ("balance", "p_value"),
        ("aov", "p_value"),
        ("weekly", "demand_p_value"),
        ("weekly", "variable_cm_p_value"),
        ("novelty", "p_value")
    ]
)
def test_valid_p_values(
    reports, report_name, column
):

    values = reports[report_name][column]

    assert values.notna().all()
    assert values.between(0, 1).all()


@pytest.mark.parametrize(
    "report_name, lower, effect, upper",
    [
        (
            "aov",
            "ci_lower",
            "absolute_difference",
            "ci_upper"
        ),
        (
            "weekly",
            "demand_ci_lower",
            "demand_difference",
            "demand_ci_upper"
        ),
        (
            "weekly",
            "variable_cm_ci_lower",
            "variable_cm_difference",
            "variable_cm_ci_upper"
        ),
        (
            "novelty",
            "ci_lower",
            "effect_change",
            "ci_upper"
        )
    ]
)
def test_confidence_interval_ordering(
    reports, report_name, lower, effect, upper
):

    data = reports[report_name]

    assert data[lower].le(data[effect]).all()
    assert data[upper].ge(data[effect]).all()
