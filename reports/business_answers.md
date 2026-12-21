# Midnight Metrics - Business Questions

All answers are generated using DuckDB SQL.

## Q1. Total delivered orders after cleaning

**Answer:**

```text
 delivered_orders
           316981
```

**SQL query:**

```sql
SELECT COUNT(*) AS delivered_orders
        FROM orders
```

## Q2. Net GMV by city since launch

**Answer:**

```text
 city_rank      city     net_gmv
         1 Bengaluru 32123771.74
         2    Mumbai 29164027.49
         3  Gurugram 17017372.66
         4 Hyderabad 16815852.52
```

**SQL query:**

```sql
SELECT
            RANK() OVER (
                ORDER BY SUM(net_gmv) DESC
            ) AS city_rank,
            city,
            ROUND(SUM(net_gmv), 2) AS net_gmv
        FROM launch_orders
        GROUP BY city
        ORDER BY city_rank
```

## Q3. Night order share since launch

**Answer:**

```text
 night_orders  total_orders  night_share_pct
        29343        173726            16.89
```

**SQL query:**

```sql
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
```

## Q4. Average order value by period

**Answer:**

```text
period    aov
   Day 575.30
 Night 475.08
```

**SQL query:**

```sql
SELECT
            period,
            ROUND(AVG(gmv), 2) AS aov
        FROM launch_orders
        GROUP BY period
        ORDER BY period
```

## Q5. On-time delivery percentage

**Answer:**

```text
period  on_time_pct
   Day        66.58
 Night        80.31
```

**SQL query:**

```sql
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
```

## Q6. Contribution margin per order

**Answer:**

```text
period  order_count    total_cm  cm_per_order
   Day       144383 14030313.76         97.17
 Night        29343  -631513.43        -21.52
```

**SQL query:**

```sql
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
```

## Q7. City with worst night contribution margin

**Answer:**

```text
     city  order_count   total_cm  cm_per_order
Hyderabad         5061 -263896.17        -52.14
```

**SQL query:**

```sql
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
```

## Q8. Night customer repeat rate

**Answer:**

```text
 night_customers  repeat_customers  repeat_rate_pct
            8968              7687            85.72
```

**SQL query:**

```sql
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
```

## Q9. Refund rate by period

**Answer:**

```text
period  refunded_gmv   gross_gmv  refund_rate_pct
   Day    1503782.75 83063651.18             1.81
 Night     378998.28 13940154.26             2.72
```

**SQL query:**

```sql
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
```

## Q10. Total duplicate rows removed

**Answer:**

```text
 duplicates_removed
               3691
```

**SQL query:**

```sql
SELECT value AS duplicates_removed
        FROM audit
        WHERE metric = 'total_duplicates_removed'
```

## Q11. Raw rows stamped in UTC

**Answer:**

```text
 raw_utc_rows
       102224
```

**SQL query:**

```sql
SELECT value AS raw_utc_rows
        FROM audit
        WHERE metric = 'raw_utc_rows'
```

## Q12. Free-delivery experiment lift

**Answer:**

```text
experiment_group  assigned_users  night_orders  night_orders_per_user  lift_vs_control_pct
         control           20902       13589.0               0.650129                 0.00
   free_delivery           21098       15754.0               0.746706                14.85
```

**SQL query:**

```sql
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
```
