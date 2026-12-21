-- ============================================================
-- ZIPPTO NIGHT OWL
-- M3: 12 BUSINESS QUESTIONS
-- Engine: DuckDB
-- Data: cleaned Parquet files and audit reconciliation CSVs
-- ============================================================

-- ------------------------------------------------------------
-- COMMON DATA VIEWS
-- ------------------------------------------------------------

CREATE OR REPLACE TEMP VIEW delivered_orders AS
SELECT *
FROM read_parquet('data/clean/delivered_orders.parquet');

CREATE OR REPLACE TEMP VIEW orders_clean AS
SELECT *
FROM read_parquet('data/clean/orders_clean.parquet');

CREATE OR REPLACE TEMP VIEW refunds AS
SELECT *
FROM read_parquet('data/clean/refunds_clean.parquet');

CREATE OR REPLACE TEMP VIEW stores AS
SELECT *
FROM read_parquet('data/clean/stores_clean.parquet');

CREATE OR REPLACE TEMP VIEW experiment_assignment AS
SELECT *
FROM read_parquet('data/clean/experiment_assignment_clean.parquet');

CREATE OR REPLACE TEMP VIEW rider_costs AS
SELECT *
FROM read_parquet('data/clean/cost_rider_by_hour.parquet');

CREATE OR REPLACE TEMP VIEW quality_reconciliation AS
SELECT *
FROM read_csv_auto('reports/audit/data_quality_reconciliation.csv');

CREATE OR REPLACE TEMP VIEW raw_audit_summary AS
SELECT *
FROM read_csv_auto('reports/audit/raw_audit_summary.csv');


-- ============================================================
-- Q1. How many delivered orders are there after cleaning
-- (all 16 weeks)?
-- ============================================================

SELECT
    COUNT(*) AS total_delivered_orders
FROM delivered_orders;


-- ============================================================
-- Q2. What is the net GMV (GMV minus refunds) by city
-- since launch? Rank the cities.
--
-- Refund GMV is stored as a negative value.
-- Therefore, add signed refund GMV to delivered GMV.
-- Refunds are attributed through parent_order_id.
-- ============================================================

WITH delivered_city AS (
    SELECT
        city,
        SUM(gmv) AS delivered_gmv
    FROM delivered_orders
    WHERE is_post_launch = TRUE
    GROUP BY city
),
refund_city AS (
    SELECT
        d.city,
        SUM(r.gmv) AS signed_refund_gmv
    FROM refunds r
    INNER JOIN delivered_orders d
        ON r.parent_order_id = d.order_id
    WHERE d.is_post_launch = TRUE
    GROUP BY d.city
)
SELECT
    d.city,
    d.delivered_gmv,
    COALESCE(r.signed_refund_gmv, 0) AS signed_refund_gmv,
    d.delivered_gmv + COALESCE(r.signed_refund_gmv, 0)
        AS net_gmv
FROM delivered_city d
LEFT JOIN refund_city r
    ON d.city = r.city
ORDER BY net_gmv DESC;


-- ============================================================
-- Q3. What share of orders since launch are night orders (%)?
-- ============================================================

SELECT
    COUNT(*) FILTER (WHERE is_night = TRUE) AS night_orders,
    COUNT(*) AS total_orders,
    100.0 * COUNT(*) FILTER (WHERE is_night = TRUE)
        / NULLIF(COUNT(*), 0) AS night_order_share_pct
FROM delivered_orders
WHERE is_post_launch = TRUE;


-- ============================================================
-- Q4. What is the average order value (GMV) of night orders
-- and of day orders since launch?
-- ============================================================

SELECT
    CASE
        WHEN is_night = TRUE THEN 'Night'
        ELSE 'Day'
    END AS order_period,
    COUNT(*) AS order_count,
    AVG(gmv) AS average_order_value
FROM delivered_orders
WHERE is_post_launch = TRUE
GROUP BY order_period
ORDER BY order_period;


-- ============================================================
-- Q5. What is the on-time % (delivered within the promised
-- minutes) for night and for day orders since launch?
-- ============================================================

SELECT
    CASE
        WHEN is_night = TRUE THEN 'Night'
        ELSE 'Day'
    END AS order_period,
    COUNT(*) AS order_count,
    COUNT(*) FILTER (
        WHERE delivered_minutes <= promised_minutes
    ) AS on_time_orders,
    100.0 * COUNT(*) FILTER (
        WHERE delivered_minutes <= promised_minutes
    ) / NULLIF(COUNT(*), 0) AS on_time_pct
FROM delivered_orders
WHERE is_post_launch = TRUE
GROUP BY order_period
ORDER BY order_period;


-- ============================================================
-- Q6. What is the contribution margin per order for night
-- and for day orders since launch?
--
-- Net Revenue = 0.22 * (GMV - discount) + delivery_fee
-- Packaging = Rs. 7 per order
-- Rider cost comes from cost_rider_by_hour.parquet
-- Night store overhead = Rs. 2,300 per night-enabled store
-- per calendar night, including zero-order store-nights.
-- ============================================================

WITH calendar_nights AS (
    SELECT
        CAST(night_date AS DATE) AS night_date
    FROM UNNEST(
        GENERATE_SERIES(
            DATE '2026-09-28',
            (
                SELECT MAX(CAST(order_date AS DATE))
                FROM orders_clean
                WHERE is_post_launch = TRUE
            ),
            INTERVAL 1 DAY
        )
    ) AS dates(night_date)
),
night_store_calendar AS (
    SELECT
        s.store_id,
        s.city,
        c.night_date,
        2300.0 AS store_overhead
    FROM stores s
    CROSS JOIN calendar_nights c
    WHERE s.night_enabled = TRUE
),
night_overhead AS (
    SELECT
        SUM(store_overhead) AS total_night_overhead
    FROM night_store_calendar
),
order_economics AS (
    SELECT
        CASE
            WHEN o.is_night = TRUE THEN 'Night'
            ELSE 'Day'
        END AS order_period,
        COUNT(*) AS order_count,
        SUM(
            0.22 * (o.gmv - o.discount) + o.delivery_fee
        ) AS net_revenue,
        SUM(rc.rider_cost_per_order) AS rider_cost,
        COUNT(*) * 7.0 AS packaging_cost
    FROM delivered_orders o
    INNER JOIN rider_costs rc
        ON o.hour = rc.hour
    WHERE o.is_post_launch = TRUE
    GROUP BY order_period
)
SELECT
    e.order_period,
    e.order_count,
    e.net_revenue,
    e.rider_cost,
    e.packaging_cost,
    CASE
        WHEN e.order_period = 'Night'
            THEN COALESCE(n.total_night_overhead, 0)
        ELSE 0
    END AS night_store_overhead,
    e.net_revenue
        - e.rider_cost
        - e.packaging_cost
        - CASE
            WHEN e.order_period = 'Night'
                THEN COALESCE(n.total_night_overhead, 0)
            ELSE 0
          END AS total_contribution_margin,
    (
        e.net_revenue
        - e.rider_cost
        - e.packaging_cost
        - CASE
            WHEN e.order_period = 'Night'
                THEN COALESCE(n.total_night_overhead, 0)
            ELSE 0
          END
    ) / NULLIF(e.order_count, 0) AS contribution_margin_per_order
FROM order_economics e
CROSS JOIN night_overhead n
ORDER BY e.order_period;


-- ============================================================
-- Q7. Which city has the most negative contribution margin
-- per night order?
--
-- City overhead is calculated from the full store-night grid.
-- ============================================================

WITH calendar_nights AS (
    SELECT
        CAST(night_date AS DATE) AS night_date
    FROM UNNEST(
        GENERATE_SERIES(
            DATE '2026-09-28',
            (
                SELECT MAX(CAST(order_date AS DATE))
                FROM orders_clean
                WHERE is_post_launch = TRUE
            ),
            INTERVAL 1 DAY
        )
    ) AS dates(night_date)
),
night_store_calendar AS (
    SELECT
        s.store_id,
        s.city,
        c.night_date,
        2300.0 AS store_overhead
    FROM stores s
    CROSS JOIN calendar_nights c
    WHERE s.night_enabled = TRUE
),
city_overhead AS (
    SELECT
        city,
        SUM(store_overhead) AS night_store_overhead
    FROM night_store_calendar
    GROUP BY city
),
city_night_economics AS (
    SELECT
        o.city,
        COUNT(*) AS night_order_count,
        SUM(
            0.22 * (o.gmv - o.discount) + o.delivery_fee
        ) AS net_revenue,
        SUM(rc.rider_cost_per_order) AS rider_cost,
        COUNT(*) * 7.0 AS packaging_cost
    FROM delivered_orders o
    INNER JOIN rider_costs rc
        ON o.hour = rc.hour
    WHERE o.is_post_launch = TRUE
      AND o.is_night = TRUE
    GROUP BY o.city
)
SELECT
    e.city,
    e.night_order_count,
    e.net_revenue,
    e.rider_cost,
    e.packaging_cost,
    COALESCE(h.night_store_overhead, 0)
        AS night_store_overhead,
    e.net_revenue
        - e.rider_cost
        - e.packaging_cost
        - COALESCE(h.night_store_overhead, 0)
        AS total_contribution_margin,
    (
        e.net_revenue
        - e.rider_cost
        - e.packaging_cost
        - COALESCE(h.night_store_overhead, 0)
    ) / NULLIF(e.night_order_count, 0)
        AS contribution_margin_per_night_order
FROM city_night_economics e
LEFT JOIN city_overhead h
    ON e.city = h.city
ORDER BY contribution_margin_per_night_order ASC
LIMIT 1;


-- ============================================================
-- Q8. What is the night repeat rate: of customers with at
-- least one night order since launch, what % placed 2 or more?
-- ============================================================

WITH customer_night_orders AS (
    SELECT
        customer_id,
        COUNT(*) AS night_order_count
    FROM delivered_orders
    WHERE is_post_launch = TRUE
      AND is_night = TRUE
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS customers_with_night_orders,
    COUNT(*) FILTER (
        WHERE night_order_count >= 2
    ) AS repeat_night_customers,
    100.0 * COUNT(*) FILTER (
        WHERE night_order_count >= 2
    ) / NULLIF(COUNT(*), 0) AS night_repeat_rate_pct
FROM customer_night_orders;


-- ============================================================
-- Q9. What is the refund rate (refunded GMV as % of GMV)
-- for night and for day orders since launch?
--
-- Refunds are assigned to the period of their parent order.
-- Absolute refunded GMV is used in the numerator.
-- ============================================================

WITH delivered_period AS (
    SELECT
        order_id,
        city,
        is_night,
        gmv
    FROM delivered_orders
    WHERE is_post_launch = TRUE
),
refund_period AS (
    SELECT
        d.is_night,
        SUM(ABS(r.gmv)) AS refunded_gmv
    FROM refunds r
    INNER JOIN delivered_period d
        ON r.parent_order_id = d.order_id
    GROUP BY d.is_night
),
gross_period AS (
    SELECT
        is_night,
        SUM(gmv) AS gross_gmv
    FROM delivered_period
    GROUP BY is_night
)
SELECT
    CASE
        WHEN g.is_night = TRUE THEN 'Night'
        ELSE 'Day'
    END AS order_period,
    g.gross_gmv,
    COALESCE(r.refunded_gmv, 0) AS refunded_gmv,
    100.0 * COALESCE(r.refunded_gmv, 0)
        / NULLIF(g.gross_gmv, 0) AS refund_rate_pct
FROM gross_period g
LEFT JOIN refund_period r
    ON g.is_night = r.is_night
ORDER BY order_period;


-- ============================================================
-- Q10. How many duplicate order rows did you remove?
--
-- Total removed = exact duplicate extra copies
--                 + logical retry duplicate rows.
-- ============================================================

SELECT
    SUM(
        CASE
            WHEN metric = 'exact_duplicate_rows_removed'
                THEN value
            ELSE 0
        END
    ) AS exact_duplicate_rows_removed,
    SUM(
        CASE
            WHEN metric = 'logical_duplicate_rows_removed'
                THEN value
            ELSE 0
        END
    ) AS logical_duplicate_rows_removed,
    SUM(
        CASE
            WHEN metric IN (
                'exact_duplicate_rows_removed',
                'logical_duplicate_rows_removed'
            )
                THEN value
            ELSE 0
        END
    ) AS total_duplicate_rows_removed
FROM quality_reconciliation;


-- ============================================================
-- Q11. How many raw rows have timestamps stamped in UTC?
-- ============================================================

SELECT
    value AS raw_utc_timestamp_rows
FROM quality_reconciliation
WHERE metric = 'raw_utc_timestamp_rows';


-- ============================================================
-- Q12. Experiment: how many night orders per assigned user
-- did the free-delivery group and the control group place
-- since launch, and what is the % lift?
--
-- All assigned users remain in the denominator, including
-- users with zero night orders.
-- ============================================================

WITH customer_night_orders AS (
    SELECT
        customer_id,
        COUNT(*) AS night_order_count
    FROM delivered_orders
    WHERE is_post_launch = TRUE
      AND is_night = TRUE
    GROUP BY customer_id
),
group_metrics AS (
    SELECT
        a.experiment_group,
        COUNT(DISTINCT a.customer_id) AS assigned_users,
        SUM(COALESCE(n.night_order_count, 0))
            AS total_night_orders,
        SUM(COALESCE(n.night_order_count, 0)) * 1.0
            / NULLIF(COUNT(DISTINCT a.customer_id), 0)
            AS night_orders_per_assigned_user
    FROM experiment_assignment a
    LEFT JOIN customer_night_orders n
        ON a.customer_id = n.customer_id
    GROUP BY a.experiment_group
)
SELECT
    experiment_group,
    assigned_users,
    total_night_orders,
    night_orders_per_assigned_user,
    CASE
        WHEN experiment_group = 'free_delivery'
            THEN
                100.0 * (
                    night_orders_per_assigned_user
                    / NULLIF(
                        (
                            SELECT night_orders_per_assigned_user
                            FROM group_metrics
                            WHERE experiment_group = 'control'
                        ),
                        0
                    ) - 1
                )
        ELSE NULL
    END AS lift_vs_control_pct
FROM group_metrics
ORDER BY experiment_group;

