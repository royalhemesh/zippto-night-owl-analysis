-- =============================================================================
-- M3: Zippto Night Owl — The 12 Business Questions (DuckDB)
-- Prerequisite: run sql/m1_clean.sql first.
-- Cost constants from cost_sheet.json:
--   gross_margin_on_goods = 0.22
--   packaging_cost_per_order = 7.0
--   night_store_cost_per_store_per_night_inr = 2300.0
-- Base-case assumption: refunds reduce margin by 22% of refund_gmv (deducted once),
-- while rider and packaging costs remain intact. Q6 & Q7 also report a 100%
-- refund-cost sensitivity (full COGS/spoilage write-off).
-- =============================================================================

-- Q1: Delivered orders after cleaning (all 16 weeks)
SELECT COUNT(*) AS delivered_orders
FROM orders_delivered_clean;


-- Q2: Net GMV (GMV - refunds) by city since launch (ranked)
WITH ref_by_order AS (
    SELECT parent_order_id, SUM(refund_gmv) AS refund_gmv
    FROM orders_refunds_clean
    GROUP BY parent_order_id
)
SELECT
    o.city_clean,
    ROUND(SUM(o.gmv), 2) AS gross_gmv,
    ROUND(SUM(COALESCE(r.refund_gmv, 0)), 2) AS refund_gmv,
    ROUND(SUM(o.gmv - COALESCE(r.refund_gmv, 0)), 2) AS net_gmv,
    RANK() OVER (ORDER BY SUM(o.gmv - COALESCE(r.refund_gmv, 0)) DESC) AS city_rank
FROM orders_delivered_clean o
LEFT JOIN ref_by_order r
    ON o.order_id = r.parent_order_id
WHERE o.is_post_launch = TRUE
GROUP BY o.city_clean
ORDER BY city_rank;


-- Q3: Share of orders since launch that are night orders (%)
SELECT
    COUNT(*) FILTER (WHERE is_night = TRUE) AS night_orders,
    COUNT(*) AS total_orders,
    ROUND(100.0 * COUNT(*) FILTER (WHERE is_night = TRUE) / COUNT(*), 2) AS night_share_pct
FROM orders_delivered_clean
WHERE is_post_launch = TRUE;


-- Q4: Average Order Value (Gross GMV) for night and day since launch
SELECT
    CASE WHEN is_night THEN 'Night (00-03)' ELSE 'Day (04-23)' END AS window_name,
    COUNT(*) AS orders,
    ROUND(AVG(gmv), 2) AS aov_gmv
FROM orders_delivered_clean
WHERE is_post_launch = TRUE
GROUP BY is_night;


-- Q5: On-time % since launch — official promised SLA (15m Night / 10m Day)
--     paired with a like-for-like 10-minute benchmark
SELECT
    CASE WHEN is_night THEN 'Night (00-03)' ELSE 'Day (04-23)' END AS window_name,
    ROUND(AVG(promised_minutes), 1) AS avg_promised_minutes,
    ROUND(100.0 * AVG(CASE WHEN delivered_minutes <= promised_minutes THEN 1.0 ELSE 0.0 END), 2) AS on_time_promised_pct,
    ROUND(100.0 * AVG(CASE WHEN delivered_minutes <= 10 THEN 1.0 ELSE 0.0 END), 2) AS on_time_10m_pct
FROM orders_delivered_clean
WHERE is_post_launch = TRUE
GROUP BY is_night;


-- Q6: Contribution margin per order for night and day since launch
--     Includes all 16 night-enabled stores x 56 nights x Rs 2,300 = Rs 2,060,800
--     Reports both 22% refund base case and 100% refund-cost sensitivity
WITH ref_by_order AS (
    SELECT parent_order_id, SUM(refund_gmv) AS refund_gmv
    FROM orders_refunds_clean
    GROUP BY parent_order_id
),
store_night_spine AS (
    -- Full calendar spine so zero-order store-nights are never dropped
    SELECT s.store_id, s.city, d.night_date
    FROM stores s
    CROSS JOIN (
        SELECT CAST(range AS DATE) AS night_date
        FROM range(DATE '2026-09-28', DATE '2026-11-23', INTERVAL 1 DAY)
    ) d
    WHERE s.night_enabled = TRUE
),
total_night_fixed AS (
    SELECT COUNT(*) * 2300.0 AS fixed_cost
    FROM store_night_spine
),
order_cm AS (
    SELECT
        o.is_night,
        0.22 * (o.gmv - o.discount) + o.delivery_fee
            - o.rider_cost_per_order - 7.0
            - 0.22 * COALESCE(r.refund_gmv, 0) AS cm1_22,
        0.22 * (o.gmv - o.discount) + o.delivery_fee
            - o.rider_cost_per_order - 7.0
            - 1.00 * COALESCE(r.refund_gmv, 0) AS cm1_100
    FROM orders_delivered_clean o
    LEFT JOIN ref_by_order r
        ON o.order_id = r.parent_order_id
    WHERE o.is_post_launch = TRUE
)
SELECT
    CASE WHEN is_night THEN 'Night (00-03)' ELSE 'Day (04-23)' END AS window_name,
    COUNT(*) AS orders,
    ROUND(AVG(cm1_22), 2) AS cm1_per_order_22,
    ROUND(CASE WHEN is_night THEN (SELECT fixed_cost FROM total_night_fixed) / COUNT(*) ELSE 0 END, 2) AS fixed_store_per_order,
    ROUND(AVG(cm1_22) - CASE WHEN is_night THEN (SELECT fixed_cost FROM total_night_fixed) / COUNT(*) ELSE 0 END, 2) AS cm2_per_order_22,
    ROUND(AVG(cm1_100) - CASE WHEN is_night THEN (SELECT fixed_cost FROM total_night_fixed) / COUNT(*) ELSE 0 END, 2) AS cm2_per_order_100
FROM order_cm
GROUP BY is_night;


-- Q7: City with the most negative contribution margin per night order
--     Uses the same 56-night calendar spine grouped by city (22% base + 100% sensitivity).
--     Note: Blended across arms, all 4 cities are CM2-negative. Under Section 4.3
--     control-arm scaled volume (in sql/m4_experiment_readout.ipynb), Bengaluru is
--     +Rs 4.88 at 22% refund cost and flips to -Rs 5.80 under 100% refund write-off.
WITH ref_by_order AS (
    SELECT parent_order_id, SUM(refund_gmv) AS refund_gmv
    FROM orders_refunds_clean
    GROUP BY parent_order_id
),
store_night_spine AS (
    SELECT s.store_id, s.city, d.night_date
    FROM stores s
    CROSS JOIN (
        SELECT CAST(range AS DATE) AS night_date
        FROM range(DATE '2026-09-28', DATE '2026-11-23', INTERVAL 1 DAY)
    ) d
    WHERE s.night_enabled = TRUE
),
city_fixed AS (
    SELECT
        city,
        COUNT(DISTINCT store_id) AS night_stores,
        COUNT(*) * 2300.0 AS fixed_cost_city
    FROM store_night_spine
    GROUP BY city
)
SELECT
    o.city_clean,
    MAX(cf.night_stores) AS night_stores,
    COUNT(*) AS night_orders,
    ROUND(AVG(0.22 * (o.gmv - o.discount) + o.delivery_fee - o.rider_cost_per_order - 7.0 - 0.22 * COALESCE(r.refund_gmv, 0)), 2) AS cm1_per_order_22,
    ROUND(MAX(cf.fixed_cost_city) / COUNT(*), 2) AS fixed_per_order,
    ROUND(AVG(0.22 * (o.gmv - o.discount) + o.delivery_fee - o.rider_cost_per_order - 7.0 - 0.22 * COALESCE(r.refund_gmv, 0))
          - MAX(cf.fixed_cost_city) / COUNT(*), 2) AS cm2_per_order_22,
    ROUND(AVG(0.22 * (o.gmv - o.discount) + o.delivery_fee - o.rider_cost_per_order - 7.0 - 1.00 * COALESCE(r.refund_gmv, 0))
          - MAX(cf.fixed_cost_city) / COUNT(*), 2) AS cm2_per_order_100
FROM orders_delivered_clean o
LEFT JOIN ref_by_order r
    ON o.order_id = r.parent_order_id
LEFT JOIN city_fixed cf
    ON o.city_clean = cf.city
WHERE o.is_post_launch = TRUE
  AND o.is_night = TRUE
GROUP BY o.city_clean
ORDER BY cm2_per_order_22 ASC;


-- Q8: Night repeat rate (% of night customers with >= 2 night orders since launch)
WITH customer_night_counts AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM orders_delivered_clean
    WHERE is_post_launch = TRUE
      AND is_night = TRUE
    GROUP BY customer_id
)
SELECT
    COUNT(*) FILTER (WHERE night_orders >= 2) AS repeat_customers,
    COUNT(*) AS total_night_customers,
    ROUND(100.0 * COUNT(*) FILTER (WHERE night_orders >= 2) / COUNT(*), 2) AS repeat_rate_pct
FROM customer_night_counts;


-- Q9: Refund rate (refunded GMV as % of gross GMV) for night and day since launch
WITH ref_by_order AS (
    SELECT parent_order_id, SUM(refund_gmv) AS refund_gmv
    FROM orders_refunds_clean
    GROUP BY parent_order_id
)
SELECT
    CASE WHEN o.is_night THEN 'Night (00-03)' ELSE 'Day (04-23)' END AS window_name,
    ROUND(SUM(COALESCE(r.refund_gmv, 0)), 2) AS refunded_gmv,
    ROUND(SUM(o.gmv), 2) AS gross_gmv,
    ROUND(100.0 * SUM(COALESCE(r.refund_gmv, 0)) / SUM(o.gmv), 2) AS refund_rate_pct
FROM orders_delivered_clean o
LEFT JOIN ref_by_order r
    ON o.order_id = r.parent_order_id
WHERE o.is_post_launch = TRUE
GROUP BY o.is_night;


-- Q10: Duplicate order rows removed (split into exact full-row vs. non-exact key duplicates)
SELECT
    (SELECT COUNT(*) FROM orders_standardized)
        - (SELECT COUNT(*) FROM (SELECT DISTINCT * FROM orders_standardized)) AS exact_duplicates,
    (SELECT COUNT(*) FROM (SELECT DISTINCT * FROM orders_standardized))
        - (SELECT COUNT(*) FROM orders_deduped) AS non_exact_duplicates,
    (SELECT COUNT(*) FROM orders_standardized)
        - (SELECT COUNT(*) FROM orders_deduped) AS duplicate_rows_removed;


-- Q11: Raw rows stamped in UTC (counted before deduplication or filtering)
SELECT COUNT(*) AS raw_utc_rows
FROM raw_orders
WHERE source_system = 'legacy_pos';


-- Q12: Experiment — night orders per assigned user (Free Delivery vs. Control) & % lift
WITH user_night_orders AS (
    SELECT
        e.customer_id,
        e.experiment_group,
        COUNT(o.order_id) AS night_orders
    FROM experiment_assignment e
    LEFT JOIN orders_delivered_clean o
        ON e.customer_id = o.customer_id
       AND o.is_post_launch = TRUE
       AND o.is_night = TRUE
    GROUP BY e.customer_id, e.experiment_group
),
arm_means AS (
    SELECT
        experiment_group,
        COUNT(*) AS assigned_users,
        SUM(night_orders) AS total_night_orders,
        AVG(night_orders) AS orders_per_user
    FROM user_night_orders
    GROUP BY experiment_group
)
SELECT
    *,
    ROUND(100.0 * (
        MAX(CASE WHEN experiment_group = 'free_delivery' THEN orders_per_user END) OVER ()
        - MAX(CASE WHEN experiment_group = 'control' THEN orders_per_user END) OVER ()
    ) / MAX(CASE WHEN experiment_group = 'control' THEN orders_per_user END) OVER (), 2) AS pct_lift_vs_control
FROM arm_means;
