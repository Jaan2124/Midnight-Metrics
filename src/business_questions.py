
from pathlib import Path
import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"
SQL = ROOT / "sql"

REPORTS.mkdir(exist_ok=True)
SQL.mkdir(exist_ok=True)

con = duckdb.connect()

# Load analytical tables
con.read_parquet(
    str(PROCESSED / "order_economics.parquet")
).create_view("orders")

con.read_parquet(
    str(PROCESSED / "store_night_economics.parquet")
).create_view("store_nights")

con.read_csv(
    str(RAW / "experiment_assignment.csv")
).create_view("assignments")

con.read_csv(
    str(REPORTS / "data_quality_audit.csv")
).create_view("audit")

# Since-launch delivered orders
con.execute("""
CREATE VIEW launch_orders AS
SELECT *
FROM orders
WHERE since_launch = TRUE
""")

# 12 business questions
questions = [
    (
        1,
        "Total delivered orders after cleaning",
        """
        SELECT COUNT(*) AS delivered_orders
        FROM orders
        """
    ),
    (
        2,
        "Net GMV by city since launch",
        """
        SELECT
            RANK() OVER (
                ORDER BY SUM(net_gmv) DESC
            ) AS city_rank,
            city,
            ROUND(SUM(net_gmv), 2) AS net_gmv
        FROM launch_orders
        GROUP BY city
        ORDER BY city_rank
        """
    ),
    (
        3,
        "Night order share since launch",
        """
        SELECT
            COUNT(*) FILTER (
                WHERE period = 'Night'
            ) AS night_orders,
            COUNT(*) AS total_orders,
            ROUND(
                100.0 * COUNT(*) FILTER (
                    WHERE period = 'Night'
                ) / COUNT(*), 2
            ) AS night_share_pct
        FROM launch_orders
        """
    ),
    (
        4,
        "Average order value by period",
        """
        SELECT
            period,
            ROUND(AVG(gmv), 2) AS aov
        FROM launch_orders
        GROUP BY period
        ORDER BY period
        """
    ),
    (
        5,
        "On-time delivery percentage",
        """
        SELECT
            period,
            ROUND(
                100.0 * AVG(
                    CAST(on_time AS INTEGER)
                ), 2
            ) AS on_time_pct
        FROM launch_orders
        GROUP BY period
        ORDER BY period
        """
    ),
    (
        6,
        "Contribution margin per order",
        """
        WITH economics AS (
            SELECT
                period,
                COUNT(*) AS order_count,
                SUM(contribution_margin) AS cm
            FROM launch_orders
            GROUP BY period
        ),
        zero_order_cost AS (
            SELECT
                COALESCE(
                    SUM(unallocated_fixed_cost), 0
                ) AS fixed_cost
            FROM store_nights
        )
        SELECT
            period,
            order_count,
            ROUND(
                cm - CASE
                    WHEN period = 'Night'
                    THEN fixed_cost
                    ELSE 0
                END, 2
            ) AS total_cm,
            ROUND(
                (
                    cm - CASE
                        WHEN period = 'Night'
                        THEN fixed_cost
                        ELSE 0
                    END
                ) / order_count, 2
            ) AS cm_per_order
        FROM economics
        CROSS JOIN zero_order_cost
        ORDER BY period
        """
    ),
    (
        7,
        "City with worst night contribution margin",
        """
        WITH city_orders AS (
            SELECT
                city,
                COUNT(*) AS order_count,
                SUM(contribution_margin) AS cm
            FROM launch_orders
            WHERE period = 'Night'
            GROUP BY city
        ),
        zero_cost AS (
            SELECT
                city,
                SUM(unallocated_fixed_cost) AS cost
            FROM store_nights
            GROUP BY city
        )
        SELECT
            o.city,
            o.order_count,
            ROUND(
                o.cm - COALESCE(z.cost, 0), 2
            ) AS total_cm,
            ROUND(
                (
                    o.cm - COALESCE(z.cost, 0)
                ) / o.order_count, 2
            ) AS cm_per_order
        FROM city_orders o
        LEFT JOIN zero_cost z
            ON o.city = z.city
        ORDER BY cm_per_order
        LIMIT 1
        """
    ),
    (
        8,
        "Night customer repeat rate",
        """
        WITH customer_orders AS (
            SELECT
                customer_id,
                COUNT(*) AS night_orders
            FROM launch_orders
            WHERE period = 'Night'
            GROUP BY customer_id
        )
        SELECT
            COUNT(*) AS night_customers,
            COUNT(*) FILTER (
                WHERE night_orders >= 2
            ) AS repeat_customers,
            ROUND(
                100.0 * COUNT(*) FILTER (
                    WHERE night_orders >= 2
                ) / COUNT(*), 2
            ) AS repeat_rate_pct
        FROM customer_orders
        """
    ),
    (
        9,
        "Refund rate by period",
        """
        SELECT
            period,
            ROUND(SUM(refund_amount), 2)
                AS refunded_gmv,
            ROUND(SUM(gmv), 2) AS gross_gmv,
            ROUND(
                100.0 * SUM(refund_amount)
                / SUM(gmv), 2
            ) AS refund_rate_pct
        FROM launch_orders
        GROUP BY period
        ORDER BY period
        """
    ),
    (
        10,
        "Total duplicate rows removed",
        """
        SELECT value AS duplicates_removed
        FROM audit
        WHERE metric = 'total_duplicates_removed'
        """
    ),
    (
        11,
        "Raw rows stamped in UTC",
        """
        SELECT value AS raw_utc_rows
        FROM audit
        WHERE metric = 'raw_utc_rows'
        """
    ),
    (
        12,
        "Free-delivery experiment lift",
        """
        WITH customer_orders AS (
            SELECT
                customer_id,
                COUNT(*) AS night_orders
            FROM launch_orders
            WHERE period = 'Night'
            GROUP BY customer_id
        ),
        group_results AS (
            SELECT
                a.experiment_group,
                COUNT(*) AS assigned_users,
                SUM(
                    COALESCE(o.night_orders, 0)
                ) AS night_orders,
                AVG(
                    COALESCE(o.night_orders, 0)
                ) AS orders_per_user
            FROM assignments a
            LEFT JOIN customer_orders o
                ON a.customer_id = o.customer_id
            GROUP BY a.experiment_group
        ),
        control AS (
            SELECT orders_per_user AS baseline
            FROM group_results
            WHERE experiment_group = 'control'
        )
        SELECT
            experiment_group,
            assigned_users,
            night_orders,
            ROUND(orders_per_user, 6)
                AS night_orders_per_user,
            ROUND(
                100.0 * (
                    orders_per_user - baseline
                ) / NULLIF(baseline, 0), 2
            ) AS lift_vs_control_pct
        FROM group_results
        CROSS JOIN control
        ORDER BY experiment_group
        """
    )
]

# Validate experiment assignments
assert con.execute("""
    SELECT COUNT(*) = COUNT(DISTINCT customer_id)
    FROM assignments
""").fetchone()[0]

assert con.execute("""
    SELECT COUNT(*)
    FROM assignments
    WHERE experiment_group = 'control'
""").fetchone()[0] > 0

# Execute queries and save reproducible answers
answer_rows = []
markdown = [
    "# Midnight Metrics - Business Questions",
    "",
    "All answers are generated using DuckDB SQL.",
    ""
]

sql_queries = []

print("=" * 65)
print("MIDNIGHT METRICS - 12 BUSINESS QUESTIONS")
print("=" * 65)

for number, question, query in questions:

    query = query.strip()
    result = con.execute(query).df()

    print(f"\nQ{number}. {question}")
    print("-" * 65)
    print(result.to_string(index=False))

    # Create readable answer text
    answer = "; ".join(
        ", ".join(
            f"{column}: {row[column]}"
            for column in result.columns
        )
        for _, row in result.iterrows()
    )

    answer_rows.append({
        "question_number": number,
        "question": question,
        "answer": answer,
        "sql_query": query
    })

    markdown.extend([
        f"## Q{number}. {question}",
        "",
        "**Answer:**",
        "",
        "```text",
        result.to_string(index=False),
        "```",
        "",
        "**SQL query:**",
        "",
        "```sql",
        query,
        "```",
        ""
    ])

    sql_queries.append(
        f"-- Q{number}. {question}\n{query};"
    )

# Save answer table
pd.DataFrame(answer_rows).to_csv(
    REPORTS / "business_answers.csv",
    index=False
)

# Save readable report
(REPORTS / "business_answers.md").write_text(
    "\n".join(markdown),
    encoding="utf-8"
)

# Save all SQL queries
(SQL / "business_questions.sql").write_text(
    "\n\n".join(sql_queries),
    encoding="utf-8"
)

con.close()

print("\n" + "=" * 65)
print("ALL 12 BUSINESS QUESTIONS COMPLETED")
print("Answer table: reports/business_answers.csv")
print("Readable report: reports/business_answers.md")
print("SQL queries: sql/business_questions.sql")
print("=" * 65)
