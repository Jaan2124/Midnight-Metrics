
from pathlib import Path
import pandas as pd
import pytest
import json

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
RAW = ROOT / "data" / "raw"


@pytest.fixture(scope="module")
def answers():
    return pd.read_csv(REPORTS / "business_answers.csv")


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


def test_all_12_questions_answered(answers):
    assert len(answers) == 12
    assert answers["question_number"].is_unique


def test_no_empty_answers(answers):
    assert answers["answer"].notna().all()
    assert answers["answer"].astype(str).str.strip().ne("").all()


def test_all_questions_have_sql(answers):
    assert answers["sql_query"].notna().all()
    assert answers["sql_query"].str.contains(
        "SELECT", case=False
    ).all()


def test_q1_delivered_orders(orders):
    assert len(orders) == 316981


def test_q2_city_net_gmv_ranking(launch):
    result = launch.groupby("city")["net_gmv"].sum()
    result = result.sort_values(ascending=False)

    assert result.index.tolist() == [
        "Bengaluru",
        "Mumbai",
        "Gurugram",
        "Hyderabad"
    ]

    assert result.sum() == pytest.approx(
        95121024.41, abs=0.05
    )


def test_q3_night_order_share(launch, night):
    share = len(night) / len(launch) * 100
    assert share == pytest.approx(16.89, abs=0.01)


def test_q4_average_order_value(day, night):
    assert day["gmv"].mean() == pytest.approx(
        575.30, abs=0.01
    )

    assert night["gmv"].mean() == pytest.approx(
        475.08, abs=0.01
    )


def test_q5_on_time_delivery(day, night):
    assert day["on_time"].mean() * 100 == pytest.approx(
        66.58, abs=0.01
    )

    assert night["on_time"].mean() * 100 == pytest.approx(
        80.31, abs=0.01
    )


def test_q6_contribution_per_order(day, night):
    store_nights = pd.read_parquet(
        DATA / "store_night_economics.parquet"
    )

    unallocated = store_nights["unallocated_fixed_cost"].sum()

    night_cm = (
        night["contribution_margin"].sum() - unallocated
    ) / len(night)

    assert day["contribution_margin"].mean() == pytest.approx(
        97.17, abs=0.01
    )

    assert night_cm == pytest.approx(-21.52, abs=0.01)


def test_q7_worst_night_city(night):
    store_nights = pd.read_parquet(
        DATA / "store_night_economics.parquet"
    )

    city = night.groupby("city").agg(
        orders=("order_id", "count"),
        cm=("contribution_margin", "sum")
    )

    unallocated = store_nights.groupby(
        "city"
    )["unallocated_fixed_cost"].sum()

    city["cm_per_order"] = (
        city["cm"] - unallocated.reindex(
            city.index, fill_value=0
        )
    ) / city["orders"]

    assert city["cm_per_order"].idxmin() == "Hyderabad"

    assert city.loc[
        "Hyderabad", "cm_per_order"
    ] == pytest.approx(-52.14, abs=0.01)


def test_q8_night_repeat_rate(night):
    counts = night.groupby("customer_id").size()

    assert len(counts) == 8968
    assert (counts >= 2).sum() == 7687

    repeat_rate = (counts >= 2).mean() * 100

    assert repeat_rate == pytest.approx(
        85.72, abs=0.01
    )


def test_q9_refund_rates(day, night):
    day_rate = (
        day["refund_amount"].sum()
        / day["gmv"].sum() * 100
    )

    night_rate = (
        night["refund_amount"].sum()
        / night["gmv"].sum() * 100
    )

    assert day_rate == pytest.approx(1.81, abs=0.01)
    assert night_rate == pytest.approx(2.72, abs=0.01)


def test_q10_duplicates_removed():
    raw = pd.read_csv(RAW / "orders.csv")

    assert raw.duplicated().sum() == 1133

    cleaned = pd.read_parquet(
        DATA / "cleaned_transactions.parquet"
    )

    test_count = (
        raw.drop_duplicates()["is_test"].sum()
    )

    duplicates = len(raw) - test_count - len(cleaned)

    assert duplicates == 3691


def test_q11_raw_utc_count():
    raw = pd.read_csv(
        RAW / "orders.csv",
        usecols=["created_at"]
    )

    count = raw["created_at"].str.endswith(
        "Z", na=False
    ).sum()

    assert count == 102224


def test_q12_experiment_demand_lift(night):
    assignments = pd.read_csv(
        RAW / "experiment_assignment.csv"
    )

    counts = night.groupby("customer_id").size()
    counts = counts.rename("night_orders")

    result = assignments.merge(
        counts,
        left_on="customer_id",
        right_index=True,
        how="left"
    )

    result["night_orders"] = (
        result["night_orders"].fillna(0)
    )

    means = result.groupby(
        "experiment_group"
    )["night_orders"].mean()

    control = means["control"]
    treatment = means["free_delivery"]

    lift = (treatment / control - 1) * 100

    assert len(result) == 42000
    assert control == pytest.approx(0.650129, abs=0.00001)
    assert treatment == pytest.approx(0.746706, abs=0.00001)
    assert lift == pytest.approx(14.85, abs=0.01)


def test_sql_file_exists():
    path = ROOT / "sql" / "business_questions.sql"

    assert path.exists()
    assert path.stat().st_size > 0
