
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import pytest


ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
PROCESSED = ROOT / "data" / "processed"

BANDS = [
    "Midnight (00-04)",
    "Early Morning (04-06)",
    "Daytime (06-22)",
    "Late Evening (22-24)"
]

CITIES = [
    "Bengaluru",
    "Gurugram",
    "Hyderabad",
    "Mumbai"
]


@pytest.fixture(scope="module")
def reports():

    return {
        "band": pd.read_csv(
            REPORTS / "hour_band_profitability.csv"
        ),
        "city_band": pd.read_csv(
            REPORTS / "city_hour_band_profitability.csv"
        ),
        "hourly": pd.read_csv(
            REPORTS / "hourly_profitability.csv"
        ),
        "city_hourly": pd.read_csv(
            REPORTS / "city_hourly_profitability.csv"
        ),
        "weekday_hourly": pd.read_csv(
            REPORTS / "weekday_hourly_profitability.csv"
        )
    }


@pytest.fixture(scope="module")
def orders():

    data = pd.read_parquet(
        PROCESSED / "order_economics.parquet"
    )

    return data.loc[data["since_launch"]].copy()


@pytest.fixture(scope="module")
def store_nights():

    return pd.read_parquet(
        PROCESSED / "store_night_economics.parquet"
    )


@pytest.fixture(scope="module")
def sql_result():

    query = (
        ROOT / "sql" / "hourly_profitability.sql"
    ).read_text(encoding="utf-8")

    with duckdb.connect(":memory:") as con:

        return con.execute(query).df()


# 1. Report coverage

@pytest.mark.parametrize(
    "report_name, expected_rows",
    [
        ("band", 4),
        ("city_band", 16),
        ("hourly", 24),
        ("city_hourly", 96),
        ("weekday_hourly", 168)
    ]
)
def test_report_coverage(
    reports, report_name, expected_rows
):

    assert len(reports[report_name]) == expected_rows


def test_all_hour_bands_present(reports):

    assert set(
        reports["band"]["hour_band"]
    ) == set(BANDS)


def test_all_hours_present(reports):

    assert set(
        reports["hourly"]["hour"]
    ) == set(range(24))


def test_all_cities_present(reports):

    assert set(
        reports["city_band"]["city"]
    ) == set(CITIES)


def test_city_band_combinations_unique(reports):

    assert not reports["city_band"].duplicated(
        ["city", "hour_band"]
    ).any()


def test_city_hour_combinations_unique(reports):

    assert not reports["city_hourly"].duplicated(
        ["city", "hour"]
    ).any()


def test_weekday_hour_combinations_unique(reports):

    assert not reports["weekday_hourly"].duplicated(
        ["weekday", "hour"]
    ).any()


# 2. Zero-order handling

def test_early_morning_has_no_orders(reports):

    early = reports["band"].loc[
        reports["band"]["hour_band"]
        == "Early Morning (04-06)"
    ]

    assert early["order_count"].sum() == 0


@pytest.mark.parametrize("hour", [4, 5])
def test_inactive_hours(reports, hour):

    row = reports["hourly"].loc[
        reports["hourly"]["hour"] == hour
    ].iloc[0]

    assert row["order_count"] == 0
    assert row["total_contribution_margin"] == 0
    assert row["profitability_status"] == "No Orders"


@pytest.mark.parametrize(
    "report_name",
    [
        "band",
        "city_band",
        "hourly",
        "city_hourly",
        "weekday_hourly"
    ]
)
def test_zero_order_metrics_undefined(
    reports, report_name
):

    table = reports[report_name]

    empty = table.loc[
        table["order_count"].eq(0)
    ]

    for column in [
        "aov",
        "cm_per_order",
        "variable_cm_per_order",
        "rider_cost_per_order",
        "on_time_pct",
        "refund_rate_pct"
    ]:

        assert empty[column].isna().all()


# 3. Financial reconciliation

@pytest.mark.parametrize(
    "report_name",
    [
        "band",
        "city_band",
        "hourly",
        "city_hourly",
        "weekday_hourly"
    ]
)
def test_order_count_reconciliation(
    reports, orders, report_name
):

    assert (
        reports[report_name]["order_count"].sum()
        == len(orders)
    )


@pytest.mark.parametrize(
    "report_name",
    ["band", "city_band"]
)
def test_total_contribution_reconciliation(
    reports, orders, store_nights, report_name
):

    expected = (
        orders["contribution_margin"].sum()
        - store_nights["unallocated_fixed_cost"].sum()
    )

    actual = reports[report_name][
        "total_contribution_margin"
    ].sum()

    assert actual == pytest.approx(
        expected, abs=0.01, rel=0
    )


@pytest.mark.parametrize(
    "report_name",
    ["hourly", "city_hourly", "weekday_hourly"]
)
def test_hourly_contribution_reconciliation(
    reports, orders, report_name
):

    actual = reports[report_name][
        "total_contribution_margin"
    ].sum()

    expected = orders[
        "contribution_margin"
    ].sum()

    assert actual == pytest.approx(
        expected, abs=0.01, rel=0
    )


@pytest.mark.parametrize(
    "report_name",
    ["band", "city_band"]
)
def test_fixed_cost_reconciliation(
    reports, store_nights, report_name
):

    actual = reports[report_name][
        "total_fixed_cost"
    ].sum()

    expected = store_nights[
        "fixed_cost"
    ].sum()

    assert actual == pytest.approx(
        expected, abs=0.01, rel=0
    )


def test_contribution_formula(reports):

    table = reports["city_band"]

    expected = (
        table["net_revenue"]
        - table["rider_cost"]
        - table["packaging_cost"]
        - table["total_fixed_cost"]
    )

    np.testing.assert_allclose(
        table["total_contribution_margin"],
        expected,
        atol=0.01,
        rtol=0
    )


def test_cm_per_order_formula(reports):

    table = reports["city_band"]

    active = table.loc[
        table["order_count"].gt(0)
    ]

    expected = (
        active["total_contribution_margin"]
        / active["order_count"]
    )

    np.testing.assert_allclose(
        active["cm_per_order"],
        expected,
        atol=0.000001,
        rtol=0
    )


# 4. Business findings

def test_post_launch_order_count(orders):

    assert len(orders) == 173726


def test_midnight_order_count(reports):

    midnight = reports["band"].loc[
        reports["band"]["hour_band"]
        == BANDS[0]
    ].iloc[0]

    assert midnight["order_count"] == 29343


def test_midnight_contribution(reports):

    midnight = reports["band"].loc[
        reports["band"]["hour_band"]
        == BANDS[0]
    ].iloc[0]

    assert midnight[
        "total_contribution_margin"
    ] == pytest.approx(
        -631513.43,
        abs=0.01,
        rel=0
    )


def test_all_midnight_hours_loss_making(reports):

    midnight = reports["hourly"].loc[
        reports["hourly"]["hour"].between(0, 3)
    ]

    assert midnight["cm_per_order"].lt(0).all()


def test_all_cities_lose_money_at_night(reports):

    midnight = reports["city_band"].loc[
        reports["city_band"]["hour_band"]
        == BANDS[0]
    ]

    assert midnight["cm_per_order"].lt(0).all()


def test_worst_night_city(reports):

    midnight = reports["city_band"].loc[
        reports["city_band"]["hour_band"]
        == BANDS[0]
    ]

    worst = midnight.loc[
        midnight["cm_per_order"].idxmin()
    ]

    assert worst["city"] == "Hyderabad"


def test_best_night_city(reports):

    midnight = reports["city_band"].loc[
        reports["city_band"]["hour_band"]
        == BANDS[0]
    ]

    best = midnight.loc[
        midnight["cm_per_order"].idxmax()
    ]

    assert best["city"] == "Bengaluru"


# 5. SQL and Python consistency

def test_sql_result_coverage(sql_result):

    assert len(sql_result) == 16


def test_sql_total_orders(sql_result):

    assert sql_result["order_count"].sum() == 173726


def test_sql_total_contribution(
    sql_result, reports
):

    assert sql_result[
        "total_contribution_margin"
    ].sum() == pytest.approx(
        reports["city_band"][
            "total_contribution_margin"
        ].sum(),
        abs=0.01,
        rel=0
    )


@pytest.mark.parametrize(
    "column",
    [
        "order_count",
        "gmv",
        "discounts",
        "net_gmv",
        "net_revenue",
        "rider_cost",
        "packaging_cost",
        "allocated_fixed_cost",
        "unallocated_fixed_cost",
        "total_contribution_margin",
        "aov",
        "cm_per_order"
    ]
)
def test_sql_python_numeric_consistency(
    sql_result, reports, column
):

    keys = ["city", "hour_band"]

    python_data = (
        reports["city_band"]
        .sort_values(keys)
        .reset_index(drop=True)
    )

    sql_data = (
        sql_result
        .sort_values(keys)
        .reset_index(drop=True)
    )

    pd.testing.assert_frame_equal(
        python_data[keys],
        sql_data[keys],
        check_dtype=False
    )

    np.testing.assert_allclose(
        python_data[column].to_numpy(dtype=float),
        sql_data[column].to_numpy(dtype=float),
        atol=0.01,
        rtol=0,
        equal_nan=True
    )


def test_sql_python_profitability_status(
    sql_result, reports
):

    keys = ["city", "hour_band"]

    python_data = (
        reports["city_band"]
        .sort_values(keys)
        .reset_index(drop=True)
    )

    sql_data = (
        sql_result
        .sort_values(keys)
        .reset_index(drop=True)
    )

    pd.testing.assert_series_equal(
        python_data["profitability_status"],
        sql_data["profitability_status"],
        check_dtype=False
    )
