
from pathlib import Path
import duckdb
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
DATA = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
SQL = ROOT / "sql"


@pytest.fixture(scope="module")
def con():
    connection = duckdb.connect(":memory:")

    connection.read_parquet(
        str(DATA / "order_economics.parquet")
    ).create_view("orders")

    connection.read_parquet(
        str(DATA / "store_night_economics.parquet")
    ).create_view("store_nights")

    connection.read_csv(
        str(RAW / "experiment_assignment.csv")
    ).create_view("assignments")

    connection.read_csv(
        str(REPORTS / "data_quality_audit.csv")
    ).create_view("audit")

    connection.execute("""
        CREATE VIEW launch_orders AS
        SELECT *
        FROM orders
        WHERE since_launch = TRUE
    """)

    yield connection
    connection.close()


@pytest.fixture(scope="module")
def answers():
    return pd.read_csv(
        REPORTS / "business_answers.csv"
    ).set_index("question_number")


def execute_question(con, answers, number):
    query = answers.loc[number, "sql_query"]
    return con.execute(query).df()


@pytest.mark.parametrize("number", range(1, 13))
def test_query_execution(con, answers, number):
    result = execute_question(
        con, answers, number
    )

    assert not result.empty
    assert not result.isna().any().any()


@pytest.mark.parametrize("number", range(1, 13))
def test_published_answer_matches_sql(
    con, answers, number
):
    result = execute_question(
        con, answers, number
    )

    actual = "; ".join(
        ", ".join(
            f"{column}: {row[column]}"
            for column in result.columns
        )
        for _, row in result.iterrows()
    )

    expected = answers.loc[number, "answer"]

    assert actual == expected


def test_q1_sql(con, answers):
    result = execute_question(con, answers, 1)

    assert result.iloc[0]["delivered_orders"] == 316981


def test_q2_sql(con, answers):
    result = execute_question(con, answers, 2)

    assert result["city"].tolist() == [
        "Bengaluru",
        "Mumbai",
        "Gurugram",
        "Hyderabad"
    ]

    assert result["city_rank"].tolist() == [
        1, 2, 3, 4
    ]

    assert result["net_gmv"].sum() == pytest.approx(
        95121024.41, abs=0.05
    )


def test_q3_sql(con, answers):
    row = execute_question(
        con, answers, 3
    ).iloc[0]

    assert row["night_orders"] == 29343
    assert row["total_orders"] == 173726

    assert row["night_share_pct"] == pytest.approx(
        16.89, abs=0.01
    )


def test_q4_sql(con, answers):
    result = execute_question(
        con, answers, 4
    ).set_index("period")

    assert result.loc["Day", "aov"] == pytest.approx(
        575.30, abs=0.01
    )

    assert result.loc["Night", "aov"] == pytest.approx(
        475.08, abs=0.01
    )


def test_q5_sql(con, answers):
    result = execute_question(
        con, answers, 5
    ).set_index("period")

    assert result.loc[
        "Day", "on_time_pct"
    ] == pytest.approx(66.58, abs=0.01)

    assert result.loc[
        "Night", "on_time_pct"
    ] == pytest.approx(80.31, abs=0.01)


def test_q6_sql(con, answers):
    result = execute_question(
        con, answers, 6
    ).set_index("period")

    assert result.loc[
        "Day", "cm_per_order"
    ] == pytest.approx(97.17, abs=0.01)

    assert result.loc[
        "Night", "cm_per_order"
    ] == pytest.approx(-21.52, abs=0.01)

    assert result.loc[
        "Night", "total_cm"
    ] == pytest.approx(-631513.43, abs=0.05)


def test_q7_sql(con, answers):
    row = execute_question(
        con, answers, 7
    ).iloc[0]

    assert row["city"] == "Hyderabad"

    assert row["cm_per_order"] == pytest.approx(
        -52.14, abs=0.01
    )


def test_q8_sql(con, answers):
    row = execute_question(
        con, answers, 8
    ).iloc[0]

    assert row["night_customers"] == 8968
    assert row["repeat_customers"] == 7687

    assert row["repeat_rate_pct"] == pytest.approx(
        85.72, abs=0.01
    )


def test_q9_sql(con, answers):
    result = execute_question(
        con, answers, 9
    ).set_index("period")

    assert result.loc[
        "Day", "refund_rate_pct"
    ] == pytest.approx(1.81, abs=0.01)

    assert result.loc[
        "Night", "refund_rate_pct"
    ] == pytest.approx(2.72, abs=0.01)


def test_q10_sql(con, answers):
    row = execute_question(
        con, answers, 10
    ).iloc[0]

    assert int(row["duplicates_removed"]) == 3691


def test_q11_sql(con, answers):
    row = execute_question(
        con, answers, 11
    ).iloc[0]

    assert int(row["raw_utc_rows"]) == 102224


def test_q12_sql(con, answers):
    result = execute_question(
        con, answers, 12
    ).set_index("experiment_group")

    assert result["assigned_users"].sum() == 42000

    assert result.loc[
        "control", "assigned_users"
    ] == 20902

    assert result.loc[
        "free_delivery", "assigned_users"
    ] == 21098

    assert result.loc[
        "control", "night_orders"
    ] == 13589

    assert result.loc[
        "free_delivery", "night_orders"
    ] == 15754

    assert result.loc[
        "control", "night_orders_per_user"
    ] == pytest.approx(0.650129, abs=0.000001)

    assert result.loc[
        "free_delivery", "night_orders_per_user"
    ] == pytest.approx(0.746706, abs=0.000001)

    assert result.loc[
        "free_delivery", "lift_vs_control_pct"
    ] == pytest.approx(14.85, abs=0.01)


def test_sql_file_matches_published_queries(answers):
    actual = (
        SQL / "business_questions.sql"
    ).read_text(encoding="utf-8")

    expected = "\n\n".join(
        f"-- Q{number}. {row['question']}\n"
        f"{row['sql_query'].strip()};"
        for number, row in answers.iterrows()
    )

    # Normalize platform-specific line endings.
    actual = actual.replace("\r\n", "\n").replace("\r", "\n")
    expected = expected.replace("\r\n", "\n").replace("\r", "\n")

    assert actual.strip() == expected.strip()


def test_sql_file_execution(con, answers):
    script = (
        SQL / "business_questions.sql"
    ).read_text(encoding="utf-8")

    statements = con.extract_statements(script)

    assert len(statements) == 12

    for number, statement in enumerate(
        statements, start=1
    ):
        actual = con.execute(statement.query).df()

        expected = execute_question(
            con, answers, number
        )

        pd.testing.assert_frame_equal(
            actual, expected
        )
