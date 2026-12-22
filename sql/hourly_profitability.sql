
-- MIDNIGHT METRICS
-- M2: City and hour-band profitability
-- Run from the repository root using DuckDB.

WITH orders AS (
    SELECT
        *,
        CASE
            WHEN hour >= 0 AND hour < 4
                THEN 'Midnight (00-04)'
            WHEN hour >= 4 AND hour < 6
                THEN 'Early Morning (04-06)'
            WHEN hour >= 6 AND hour < 22
                THEN 'Daytime (06-22)'
            ELSE 'Late Evening (22-24)'
        END AS hour_band
    FROM read_parquet(
        'data/processed/order_economics.parquet'
    )
    WHERE since_launch = TRUE
),

store_nights AS (
    SELECT *
    FROM read_parquet(
        'data/processed/store_night_economics.parquet'
    )
),

cities AS (
    SELECT DISTINCT city FROM orders
    UNION
    SELECT DISTINCT city FROM store_nights
),

hour_bands AS (
    SELECT *
    FROM (
        VALUES
            (1, 'Midnight (00-04)'),
            (2, 'Early Morning (04-06)'),
            (3, 'Daytime (06-22)'),
            (4, 'Late Evening (22-24)')
    ) AS t(band_order, hour_band)
),

complete_grid AS (
    SELECT
        c.city,
        h.band_order,
        h.hour_band
    FROM cities c
    CROSS JOIN hour_bands h
),

financials AS (
    SELECT
        city,
        hour_band,
        COUNT(*) AS order_count,
        SUM(gmv) AS gmv,
        SUM(discount) AS discounts,
        SUM(net_gmv) AS net_gmv,
        SUM(net_revenue) AS net_revenue,
        SUM(rider_cost_per_order) AS rider_cost,
        SUM(packaging_cost) AS packaging_cost,
        SUM(night_store_cost) AS allocated_fixed_cost
    FROM orders
    GROUP BY city, hour_band
),

zero_order_costs AS (
    SELECT
        city,
        SUM(unallocated_fixed_cost)
            AS unallocated_fixed_cost
    FROM store_nights
    GROUP BY city
),

combined AS (
    SELECT
        g.city,
        g.band_order,
        g.hour_band,
        COALESCE(f.order_count, 0) AS order_count,
        COALESCE(f.gmv, 0) AS gmv,
        COALESCE(f.discounts, 0) AS discounts,
        COALESCE(f.net_gmv, 0) AS net_gmv,
        COALESCE(f.net_revenue, 0) AS net_revenue,
        COALESCE(f.rider_cost, 0) AS rider_cost,
        COALESCE(f.packaging_cost, 0) AS packaging_cost,
        COALESCE(f.allocated_fixed_cost, 0)
            AS allocated_fixed_cost,
        CASE
            WHEN g.band_order = 1
                THEN COALESCE(
                    z.unallocated_fixed_cost, 0
                )
            ELSE 0
        END AS unallocated_fixed_cost
    FROM complete_grid g
    LEFT JOIN financials f
        ON g.city = f.city
        AND g.hour_band = f.hour_band
    LEFT JOIN zero_order_costs z
        ON g.city = z.city
),

profitability AS (
    SELECT
        *,
        net_revenue
            - rider_cost
            - packaging_cost
            - allocated_fixed_cost
            - unallocated_fixed_cost
            AS total_contribution_margin
    FROM combined
)

SELECT
    city,
    hour_band,
    order_count,
    gmv,
    discounts,
    net_gmv,
    net_revenue,
    rider_cost,
    packaging_cost,
    allocated_fixed_cost,
    unallocated_fixed_cost,
    total_contribution_margin,
    gmv / NULLIF(order_count, 0) AS aov,
    total_contribution_margin
        / NULLIF(order_count, 0) AS cm_per_order,
    CASE
        WHEN order_count = 0
            AND total_contribution_margin = 0
            THEN 'No Orders'
        WHEN total_contribution_margin > 0
            THEN 'Margin Positive'
        WHEN total_contribution_margin < 0
            THEN 'Margin Negative'
        ELSE 'Break Even'
    END AS profitability_status
FROM profitability
ORDER BY city, band_order;
