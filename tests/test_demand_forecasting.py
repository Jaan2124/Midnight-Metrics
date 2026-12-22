
from pathlib import Path
import pandas as pd
import numpy as np
import pytest
import json
import math

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
DATA = ROOT / "data" / "processed"


@pytest.fixture(scope="module")
def history():
    return pd.read_csv(
        REPORTS / "historical_night_demand.csv",
        parse_dates=["date"]
    )


@pytest.fixture(scope="module")
def forecast():
    return pd.read_csv(
        REPORTS / "night_demand_forecast.csv",
        parse_dates=["date"]
    )


@pytest.fixture(scope="module")
def weekly():
    return pd.read_csv(
        REPORTS / "weekly_demand_forecast.csv"
    )


@pytest.fixture(scope="module")
def evaluation():
    return pd.read_csv(
        REPORTS / "forecast_model_evaluation.csv"
    )


@pytest.fixture(scope="module")
def summary():
    with open(REPORTS / "forecast_summary.json") as f:
        return json.load(f)


@pytest.fixture(scope="module")
def validation():
    return pd.read_csv(
        REPORTS / "forecast_validation.csv",
        parse_dates=["date"]
    )


def test_historical_days(history):
    assert len(history) == 56


def test_historical_order_reconciliation(history):
    assert history["orders"].sum() == 29343


def test_historical_dates(history):
    assert history["date"].min() == pd.Timestamp(
        "2026-09-28"
    )
    assert history["date"].max() == pd.Timestamp(
        "2026-11-22"
    )


def test_historical_dates_continuous(history):
    dates = history["date"].sort_values()
    assert dates.diff().dropna().eq(
        pd.Timedelta(days=1)
    ).all()


def test_training_validation_split(summary):
    assert summary["training_days"] == 42
    assert summary["validation_days"] == 14

    assert (
        summary["training_days"]
        + summary["validation_days"]
        == summary["historical_days"]
    )


def test_validation_period(history, validation):
    assert len(validation) == 14

    expected = history.sort_values("date").tail(14)

    assert validation["date"].tolist() == (
        expected["date"].tolist()
    )

    assert np.allclose(
        validation["actual_orders"],
        expected["orders"]
    )


def test_candidate_models(evaluation):
    assert set(evaluation["model"]) == {
        "Seasonal Naive",
        "Random Forest",
        "Ridge Regression"
    }


def test_valid_model_metrics(evaluation):
    columns = ["MAE", "RMSE", "WAPE_pct"]

    assert np.isfinite(
        evaluation[columns].to_numpy()
    ).all()

    assert evaluation[columns].ge(0).all().all()


def test_selected_model(summary):
    assert summary["selected_model"] == (
        "Ridge Regression"
    )


def test_model_selection_by_mae(evaluation, summary):
    best = evaluation.loc[
        evaluation["MAE"].idxmin(), "model"
    ]

    assert best == summary["selected_model"]


def test_ridge_mae(evaluation):
    ridge = evaluation.set_index("model").loc[
        "Ridge Regression"
    ]

    assert ridge["MAE"] == pytest.approx(
        13.5447, abs=0.01
    )


def test_ridge_rmse(evaluation):
    ridge = evaluation.set_index("model").loc[
        "Ridge Regression"
    ]

    assert ridge["RMSE"] == pytest.approx(
        21.6084, abs=0.01
    )


def test_ridge_wape(evaluation):
    ridge = evaluation.set_index("model").loc[
        "Ridge Regression"
    ]

    assert ridge["WAPE_pct"] == pytest.approx(
        2.6689, abs=0.01
    )


def test_recalculate_validation_metrics(
    validation, evaluation
):
    actual = validation["actual_orders"]

    for _, row in evaluation.iterrows():
        predicted = validation[row["model"]]

        error = actual - predicted

        mae = np.abs(error).mean()
        rmse = np.sqrt((error ** 2).mean())
        wape = (
            np.abs(error).sum()
            / actual.abs().sum() * 100
        )

        assert mae == pytest.approx(
            row["MAE"], abs=0.02
        )
        assert rmse == pytest.approx(
            row["RMSE"], abs=0.02
        )
        assert wape == pytest.approx(
            row["WAPE_pct"], abs=0.02
        )


def test_forecast_horizon(forecast):
    assert len(forecast) == 28


def test_forecast_after_history(history, forecast):
    assert forecast["date"].min() == (
        history["date"].max()
        + pd.Timedelta(days=1)
    )


def test_forecast_date_range(forecast):
    assert forecast["date"].min() == pd.Timestamp(
        "2026-11-23"
    )

    assert forecast["date"].max() == pd.Timestamp(
        "2026-12-20"
    )


def test_forecast_dates_continuous(forecast):
    dates = forecast["date"].sort_values()

    assert dates.is_unique
    assert dates.diff().dropna().eq(
        pd.Timedelta(days=1)
    ).all()


def test_valid_forecast_values(forecast):
    values = forecast["forecast_orders"]

    assert values.notna().all()
    assert np.isfinite(values).all()
    assert values.ge(0).all()
    assert np.allclose(values, np.round(values))


def test_total_forecast_orders(forecast, summary):
    assert forecast["forecast_orders"].sum() == 13851

    assert forecast["forecast_orders"].sum() == (
        summary["forecast_total_orders"]
    )


def test_weekly_forecast(weekly):
    assert len(weekly) == 4

    assert weekly["forecast_orders"].tolist() == [
        3506, 3480, 3448, 3417
    ]


def test_weekly_order_reconciliation(weekly, forecast):
    assert weekly["forecast_orders"].sum() == (
        forecast["forecast_orders"].sum()
    )


def test_variable_contribution(summary):
    orders = pd.read_parquet(
        DATA / "order_economics.parquet"
    )

    night = orders[
        orders["since_launch"]
        & orders["period"].str.lower().eq("night")
    ]

    assert summary["variable_cm_per_order"] == (
        pytest.approx(
            night["cm_before_fixed"].mean(),
            abs=0.0001
        )
    )


def test_daily_fixed_cost(summary):
    assert summary["daily_fixed_cost"] == 36800


def test_break_even_orders(summary):
    expected = math.ceil(
        summary["daily_fixed_cost"]
        / summary["variable_cm_per_order"]
    )

    assert expected == 756
    assert summary["daily_break_even_orders"] == expected


def test_forecast_fixed_cost(forecast):
    assert np.allclose(
        forecast["estimated_fixed_cost"], 36800
    )

    assert forecast["estimated_fixed_cost"].sum() == (
        1030400
    )


def test_forecast_contribution_formula(forecast):
    expected = (
        forecast["estimated_variable_cm"]
        - forecast["estimated_fixed_cost"]
    )

    assert np.allclose(
        forecast["estimated_contribution"],
        expected,
        atol=0.02
    )


def test_total_projected_contribution(forecast, summary):
    total = forecast["estimated_contribution"].sum()

    assert total == pytest.approx(
        -355722.96, abs=0.50
    )

    assert total == pytest.approx(
        summary["estimated_total_contribution"],
        abs=0.50
    )


def test_weekly_contribution_reconciliation(
    weekly, forecast
):
    assert weekly["estimated_contribution"].sum() == (
        pytest.approx(
            forecast["estimated_contribution"].sum(),
            abs=0.50
        )
    )


def test_forecast_reports_exist():
    files = [
        "historical_night_demand.csv",
        "forecast_model_evaluation.csv",
        "forecast_validation.csv",
        "night_demand_forecast.csv",
        "weekly_demand_forecast.csv",
        "forecast_summary.json",
        "demand_forecasting_report.md"
    ]

    for name in files:
        path = REPORTS / name
        assert path.exists()
        assert path.stat().st_size > 0
