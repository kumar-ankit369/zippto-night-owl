-- =====================================================================
-- Zippto Night Owl — 01_clean.sql
-- Raw CSVs -> cleaned, analysis-ready tables in DuckDB.
-- Run order: 01_clean.sql -> 02_unit_economics.sql -> 03_twelve_questions.sql
-- Every step here is mirrored with row counts in answers/dq_audit.csv
-- =====================================================================

-- ---------- 0. RAW INGEST ---------------------------------------------
CREATE OR REPLACE TABLE raw_orders AS
SELECT * FROM read_csv('data/orders.csv', header = true, columns = {
    'order_id':'VARCHAR','customer_id':'VARCHAR','store_id':'VARCHAR','rider_id':'VARCHAR',
    'city':'VARCHAR','created_at':'VARCHAR','source_system':'VARCHAR','status':'VARCHAR',
    'gmv':'DOUBLE','discount':'DOUBLE','delivery_fee':'DOUBLE','promo_code':'VARCHAR',
    'promised_minutes':'INTEGER','delivered_minutes':'DOUBLE','is_test':'BOOLEAN'});
CREATE OR REPLACE TABLE raw_customers AS
SELECT * FROM read_csv_auto('data/customers.csv', header = true);
CREATE OR REPLACE TABLE raw_stores AS
SELECT * FROM read_csv_auto('data/stores.csv', header = true);
CREATE OR REPLACE TABLE raw_riders AS
SELECT * FROM read_csv_auto('data/riders.csv', header = true);
CREATE OR REPLACE TABLE raw_experiment AS
SELECT * FROM read_csv_auto('data/experiment_assignment.csv', header = true);
CREATE OR REPLACE TABLE raw_rider_cost AS
SELECT * FROM read_csv_auto('data/cost_rider_by_hour.csv', header = true);

CREATE OR REPLACE TABLE cost_sheet AS
SELECT 0.22 AS gross_margin_on_goods, 7.0 AS packaging_cost_per_order,
       2300.0 AS night_store_cost_per_store_per_night_inr;

-- ---------- 1. REMOVE TEST ORDERS (917 rows) -------------------------
-- Test orders have is_test = TRUE, GMV = 1.0, no customer record, and no
-- experiment assignment. They are synthetic probes, not demand.
CREATE OR REPLACE TABLE orders_notest AS
SELECT * FROM raw_orders WHERE NOT is_test;

-- ---------- 2. DEDUPE BY order_id (3,685 rows removed) ----------------
-- 3,685 non-test order_ids appear twice:
--   * 1,543 are the same order ingested by both `app` (IST, naive) and
--     `legacy_pos` (UTC, trailing Z) -> timestamps differ by exactly 5h30m.
--   * 1,127 are exact same-source duplicate rows.
--   * 1,015 are same-source duplicates except a different city spelling.
-- All business fields except city spelling / created_at / source agree
-- inside every duplicate group (0 GMV conflicts), so keeping one row per
-- order_id loses nothing. Prefer the app row (it already carries IST);
-- timezone is normalised next.
CREATE OR REPLACE TABLE orders_dedup AS
WITH staged AS (
    SELECT *,
           CAST(replace(created_at, 'Z', '') AS TIMESTAMP) AS ts_raw,
           ends_with(created_at, 'Z')                       AS is_utc,
           (source_system = 'legacy_pos')                   AS prefer_drop,
           row_number() OVER (PARTITION BY order_id ORDER BY (source_system = 'legacy_pos'),
                                                             created_at) AS rn
    FROM orders_notest
)
SELECT * EXCLUDE (prefer_drop, rn)
FROM staged
WHERE rn = 1;

-- ---------- 3. TIMEZONE: legacy_pos UTC -> IST (+05:30) ---------------
-- PROOF it is UTC: 1,543 duplicate pairs (same order_id, app vs legacy_pos)
-- differ by exactly 5h30m, and after conversion 100.0% of free_delivery
-- night orders have delivery_fee = 0 vs 76.8% on raw timestamps.
CREATE OR REPLACE TABLE orders_ist AS
SELECT * EXCLUDE (ts_raw, is_utc),
       ts_raw + CASE WHEN is_utc THEN INTERVAL '5 hours 30 minutes'
                     ELSE INTERVAL '0 minutes' END                    AS ts_ist,
       is_utc                                                         AS was_utc
FROM orders_dedup;

-- ---------- 4. NORMALISE CITY SPELLINGS (13 -> 4) ---------------------
CREATE OR REPLACE TABLE orders_norm AS
SELECT * EXCLUDE (city),
       CASE lower(trim(city))
            WHEN 'bengaluru' THEN 'Bengaluru'
            WHEN 'bangalore' THEN 'Bengaluru'
            WHEN 'blr'       THEN 'Bengaluru'
            WHEN 'mumbai'    THEN 'Mumbai'
            WHEN 'bombay'    THEN 'Mumbai'
            WHEN 'gurugram'  THEN 'Gurugram'
            WHEN 'gurgaon'   THEN 'Gurugram'
            WHEN 'hyderabad' THEN 'Hyderabad'
            WHEN 'hyd'       THEN 'Hyderabad'
       END AS city,
       CAST(ts_ist AS DATE)                                            AS order_date,
       CAST(hour(ts_ist) AS INTEGER)                                   AS hour_ist,
       (hour(ts_ist) BETWEEN 0 AND 3)                                  AS is_night,
       CAST(date_trunc('week', ts_ist) AS DATE)                        AS week_start,   -- Monday
       CAST(floor(date_diff('day', DATE '2026-08-03', CAST(ts_ist AS DATE)) / 7) + 1 AS INTEGER) AS week_idx,
       (ts_ist >= TIMESTAMP '2026-09-28 00:00:00')                     AS is_post_launch,
       CAST(floor(date_diff('day', TIMESTAMP '2026-09-28 00:00:00', ts_ist) / 7) + 1 AS INTEGER) AS exp_week
FROM orders_ist;

-- city must always agree with the store master (0 mismatches)
CREATE OR REPLACE TABLE stores AS
SELECT store_id, city, night_enabled FROM raw_stores;
CREATE OR REPLACE TABLE riders AS SELECT * FROM raw_riders;
CREATE OR REPLACE TABLE customers AS SELECT * FROM raw_customers;
CREATE OR REPLACE TABLE experiment AS SELECT * FROM raw_experiment;

-- ---------- 5. REFUNDS: negative rows are reversals, not orders -------
-- 10,005 rows have status REFUNDED, gmv < 0, delivery_fee = 0, and an
-- order_id of the form Oxxxxxxx-R. Every one matches a DELIVERED base order
-- (100%), same customer and store, amount = 20-100% of the base GMV
-- (mean 60%), recorded exactly 6 hours after the order. They are therefore
-- resolved onto the base order as an adjustment (net_gmv = gmv + refund_amt)
-- and NOT counted as orders, not timestamped at the refund time
-- (which would create phantom 00:00-06:00 "night orders" at night-closed stores).
CREATE OR REPLACE TABLE refunds AS
SELECT replace(order_id, '-R', '') AS base_order_id,
       order_id                    AS refund_id,
       gmv                         AS refund_amt,
       customer_id, store_id, ts_ist AS refunded_at_ist
FROM orders_norm
WHERE status = 'REFUNDED';

CREATE OR REPLACE TABLE refunds_agg AS
SELECT base_order_id, SUM(refund_amt) AS refund_amt, COUNT(*) AS n_refund_rows
FROM refunds GROUP BY 1;

-- ---------- 6. ORDER-GRAIN TABLE (delivered + cancelled) --------------
-- Cancelled orders never reached the customer: zero revenue, zero cost.
-- They stay in the table with status CANCELLED for cancellation-rate KPIs
-- but are excluded from GMV / AOV / margin.
CREATE OR REPLACE TABLE orders AS
SELECT o.order_id, o.customer_id, o.store_id, o.rider_id, o.city, o.ts_ist, o.was_utc,
       o.source_system, o.status, o.gmv, o.discount, o.delivery_fee,
       COALESCE(o.promo_code, 'NONE') AS promo_code, o.promised_minutes, o.delivered_minutes,
       o.order_date, o.hour_ist, o.is_night, o.week_start, o.week_idx, o.is_post_launch,
       o.exp_week,
       COALESCE(r.refund_amt, 0.0)      AS refund_amt,
       (COALESCE(r.refund_amt, 0.0) < 0) AS is_refunded,
       o.gmv + COALESCE(r.refund_amt, 0.0) AS net_gmv,
       e.experiment_group,
       s.night_enabled,
       CASE WHEN o.status = 'DELIVERED'
            THEN CAST(o.delivered_minutes <= o.promised_minutes AS INTEGER) END AS on_time
FROM orders_norm o
LEFT JOIN refunds_agg r ON r.base_order_id = o.order_id
LEFT JOIN experiment e  ON e.customer_id = o.customer_id
LEFT JOIN stores s      ON s.store_id = o.store_id
WHERE o.status <> 'REFUNDED';

-- ---------- 7. DELIVERED ORDERS + UNIT ECONOMICS ----------------------
-- Cost sheet:
--   net revenue            = 22% x (net GMV - discount) + delivery fee
--   rider cost             = cost_rider_by_hour[hour IST]
--   packaging              = Rs 7 per order
--   night store cost       = Rs 2,300 per night-enabled store-night,
--                            spread over that store-night's DELIVERED night orders
--                            (56 nights: 2026-09-28 .. 2026-11-22)
--   contribution margin    = net revenue - rider - packaging - night store cost
CREATE OR REPLACE TABLE delivered AS
WITH base AS (
    SELECT o.*, ch.rider_cost_per_order AS rider_cost
    FROM orders o
    JOIN raw_rider_cost ch ON ch.hour = o.hour_ist
    WHERE o.status = 'DELIVERED'
), sn AS (
    SELECT store_id, order_date, COUNT(*) AS store_night_orders
    FROM base
    WHERE is_night
    GROUP BY 1, 2
)
SELECT b.* EXCLUDE (rider_cost),
       b.rider_cost,
       cs.packaging_cost_per_order                              AS packaging_cost,
       CASE WHEN b.is_night AND b.night_enabled
            THEN cs.night_store_cost_per_store_per_night_inr / sn.store_night_orders
            ELSE 0.0 END                                        AS store_cost,
       sn.store_night_orders,
       cs.gross_margin_on_goods * (b.net_gmv - b.discount) + b.delivery_fee AS net_revenue,
       cs.gross_margin_on_goods * (b.net_gmv - b.discount) + b.delivery_fee
           - b.rider_cost - cs.packaging_cost_per_order         AS cm_before_store,
       cs.gross_margin_on_goods * (b.net_gmv - b.discount) + b.delivery_fee
           - b.rider_cost - cs.packaging_cost_per_order
           - CASE WHEN b.is_night AND b.night_enabled
                  THEN cs.night_store_cost_per_store_per_night_inr / sn.store_night_orders
                  ELSE 0.0 END                                  AS cm
FROM base b
LEFT JOIN sn ON sn.store_id = b.store_id AND sn.order_date = b.order_date
CROSS JOIN cost_sheet cs;

-- ---------- 8. HOUR BANDS ---------------------------------------------
CREATE OR REPLACE TABLE dim_band AS
SELECT * FROM (VALUES
    (0, 3,  'Night 00-04',    1),
    (4, 5,  'Closed 04-06',   2),
    (6, 11, 'Morning 06-12',  3),
    (12, 15,'Afternoon 12-16',4),
    (16, 19,'Evening 16-20',  5),
    (20, 23,'Late 20-24',     6)
) AS t(hour_from, hour_to, band, band_order);

CREATE OR REPLACE TABLE dim_city AS
SELECT * FROM (VALUES ('Bengaluru', 1), ('Mumbai', 2), ('Gurugram', 3), ('Hyderabad', 4)) AS t(city, city_order);
