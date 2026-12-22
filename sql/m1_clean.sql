-- =============================================================================
-- M1: Zippto Night Owl — 5-Step Data Cleaning Pipeline (DuckDB)
-- Run from the repo root (D:/github/zippto-night-owl-analysis)
-- =============================================================================

-- Load raw CSVs into DuckDB tables (relative paths from repo root)
CREATE OR REPLACE TABLE raw_orders AS
SELECT * FROM read_csv_auto('ziptto_owl_dataset/orders.csv');

CREATE OR REPLACE TABLE stores AS
SELECT * FROM read_csv_auto('ziptto_owl_dataset/stores.csv');

CREATE OR REPLACE TABLE experiment_assignment AS
SELECT * FROM read_csv_auto('ziptto_owl_dataset/experiment_assignment.csv');

CREATE OR REPLACE TABLE cost_rider_by_hour AS
SELECT * FROM read_csv_auto('ziptto_owl_dataset/cost_rider_by_hour.csv');


-- Steps 1 & 2: Fix UTC -> IST clock FIRST, then standardize city spellings
CREATE OR REPLACE TABLE orders_standardized AS
SELECT
    order_id,
    customer_id,
    store_id,
    rider_id,
    city AS city_raw,
    CASE LOWER(TRIM(city))
        WHEN 'bengaluru' THEN 'Bengaluru'
        WHEN 'bangalore' THEN 'Bengaluru'
        WHEN 'blr'       THEN 'Bengaluru'
        WHEN 'mumbai'    THEN 'Mumbai'
        WHEN 'bombay'    THEN 'Mumbai'
        WHEN 'gurugram'  THEN 'Gurugram'
        WHEN 'gurgaon'   THEN 'Gurugram'
        WHEN 'hyderabad' THEN 'Hyderabad'
        WHEN 'hyd'       THEN 'Hyderabad'
        ELSE TRIM(city)
    END AS city_clean,
    created_at,
    source_system,
    -- Convert legacy_pos (UTC 'Z') to IST (+05:30); app is already IST
    CASE
        WHEN source_system = 'legacy_pos'
            THEN CAST(created_at AS TIMESTAMPTZ) AT TIME ZONE 'Asia/Kolkata'
        ELSE CAST(created_at AS TIMESTAMP)
    END AS created_at_ist,
    status,
    gmv,
    discount,
    delivery_fee,
    promo_code,
    promised_minutes,
    delivered_minutes,
    is_test
FROM raw_orders;


-- Step 3: Deduplicate on (order_id, status) — catches city & clock-format dupes
CREATE OR REPLACE TABLE orders_deduped AS
WITH ranked AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY order_id, status
            ORDER BY source_system ASC, created_at_ist ASC
        ) AS rn
    FROM orders_standardized
)
SELECT * EXCLUDE (rn)
FROM ranked
WHERE rn = 1;


-- Step 4 & 5A: Clean DELIVERED orders table (drops test & cancelled orders)
CREATE OR REPLACE TABLE orders_delivered_clean AS
SELECT
    o.order_id,
    o.customer_id,
    o.store_id,
    o.rider_id,
    o.city_clean,
    o.created_at_ist,
    CAST(o.created_at_ist AS DATE) AS order_date_ist,
    EXTRACT(HOUR FROM o.created_at_ist)::INT AS order_hour_ist,
    CASE WHEN EXTRACT(HOUR FROM o.created_at_ist) IN (0, 1, 2, 3) THEN TRUE ELSE FALSE END AS is_night,
    CASE WHEN o.created_at_ist >= TIMESTAMP '2026-09-28 00:00:00' THEN TRUE ELSE FALSE END AS is_post_launch,
    o.gmv,
    o.discount,
    o.delivery_fee,
    o.promo_code,
    o.promised_minutes,
    o.delivered_minutes,
    r.rider_cost_per_order,
    e.experiment_group,
    s.night_enabled
FROM orders_deduped o
LEFT JOIN cost_rider_by_hour r
    ON EXTRACT(HOUR FROM o.created_at_ist)::INT = r.hour
LEFT JOIN experiment_assignment e
    ON o.customer_id = e.customer_id
LEFT JOIN stores s
    ON o.store_id = s.store_id
WHERE o.status = 'DELIVERED'
  AND o.is_test = FALSE;


-- Step 5B: Clean REFUNDS table (strips '-R' so it links back to parent order)
CREATE OR REPLACE TABLE orders_refunds_clean AS
SELECT
    ref.order_id AS refund_order_id,
    REPLACE(ref.order_id, '-R', '') AS parent_order_id,
    ref.created_at_ist AS refund_created_at_ist,
    ABS(ref.gmv) AS refund_gmv,
    -- Inherit parent order's city, launch window, and night/day flag
    par.city_clean AS parent_city,
    par.created_at_ist AS parent_created_at_ist,
    par.is_night AS parent_is_night,
    par.is_post_launch AS parent_is_post_launch
FROM orders_deduped ref
INNER JOIN orders_delivered_clean par
    ON REPLACE(ref.order_id, '-R', '') = par.order_id
WHERE ref.status = 'REFUNDED'
  AND ref.is_test = FALSE;
