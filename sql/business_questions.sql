-- Q1. Total delivered orders after cleaning
SELECT COUNT(*) AS delivered_orders
        FROM orders;

-- Q2. Net GMV by city since launch
SELECT
            RANK() OVER (
                ORDER BY SUM(net_gmv) DESC
            ) AS city_rank,
            city,
            ROUND(SUM(net_gmv), 2) AS net_gmv
        FROM launch_orders
        GROUP BY city
        ORDER BY city_rank;

-- Q3. Night order share since launch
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
        FROM launch_orders;

-- Q4. Average order value by period
SELECT
            period,
            ROUND(AVG(gmv), 2) AS aov
        FROM launch_orders
        GROUP BY period
        ORDER BY period;

-- Q5. On-time delivery percentage
SELECT
            period,
            ROUND(
                100.0 * AVG(
                    CAST(on_time AS INTEGER)
                ), 2
            ) AS on_time_pct
        FROM launch_orders
        GROUP BY period
        ORDER BY period;

-- Q6. Contribution margin per order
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
        ORDER BY period;

-- Q7. City with worst night contribution margin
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
        LIMIT 1;

-- Q8. Night customer repeat rate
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
        FROM customer_orders;

-- Q9. Refund rate by period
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
        ORDER BY period;

-- Q10. Total duplicate rows removed
SELECT value AS duplicates_removed
        FROM audit
        WHERE metric = 'total_duplicates_removed';

-- Q11. Raw rows stamped in UTC
SELECT value AS raw_utc_rows
        FROM audit
        WHERE metric = 'raw_utc_rows';

-- Q12. Free-delivery experiment lift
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
        ORDER BY experiment_group;