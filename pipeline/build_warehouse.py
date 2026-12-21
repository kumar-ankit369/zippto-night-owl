"""Build the DuckDB warehouse from the raw CSVs using sql/01_clean.sql and write the DQ audit."""
import json
import os
import duckdb
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
DB = "data/processed/zippto.duckdb"
os.makedirs("data/processed", exist_ok=True)
os.makedirs("answers", exist_ok=True)
if os.path.exists(DB):
    os.remove(DB)

con = duckdb.connect(DB)
con.execute("SET threads TO 4")
con.execute(open("sql/01_clean.sql", encoding="utf-8").read())

q = lambda s: con.execute(s).fetchdf()
one = lambda s: con.execute(s).fetchone()[0]

# ------------------------------------------------------------------ audit
raw = one("SELECT COUNT(*) FROM raw_orders")
test_rows = one("SELECT COUNT(*) FROM raw_orders WHERE is_test")
after_test = one("SELECT COUNT(*) FROM orders_notest")
dedup_removed = after_test - one("SELECT COUNT(*) FROM orders_dedup")
n_dup_ids = one("SELECT COUNT(*) FROM (SELECT order_id FROM orders_notest GROUP BY 1 HAVING COUNT(*) > 1)")

dup_breakdown = q("""
WITH g AS (
  SELECT order_id, COUNT(*) n, COUNT(DISTINCT source_system) n_src, COUNT(DISTINCT created_at) n_ts,
         COUNT(DISTINCT city) n_city, COUNT(DISTINCT gmv) n_gmv
  FROM orders_notest GROUP BY 1 HAVING COUNT(*) > 1
)
SELECT
  SUM(CASE WHEN n_src > 1 THEN 1 ELSE 0 END)                                   AS cross_system_utc_ist,
  SUM(CASE WHEN n_src = 1 AND n_ts = 1 AND n_city = 1 AND n_gmv = 1 THEN 1 ELSE 0 END) AS exact_same_source,
  SUM(CASE WHEN n_src = 1 AND n_city > 1 THEN 1 ELSE 0 END)                    AS city_spelling_conflict,
  SUM(CASE WHEN n_gmv > 1 THEN 1 ELSE 0 END)                                   AS value_conflict,
  COUNT(*)                                                                      AS total_dup_ids
FROM g
""").iloc[0].to_dict()

utc_rows = one("SELECT COUNT(*) FROM orders_dedup WHERE is_utc")
naive = q("""
WITH x AS (
  SELECT d.*, e.experiment_group,
         CASE WHEN ends_with(created_at,'Z') THEN hour(CAST(replace(created_at,'Z','') AS TIMESTAMP))
              ELSE hour(CAST(created_at AS TIMESTAMP)) END AS h_raw,
         CASE WHEN ends_with(created_at,'Z') THEN CAST(replace(created_at,'Z','') AS TIMESTAMP) + INTERVAL '5 hours 30 minutes'
              ELSE CAST(created_at AS TIMESTAMP) END AS ts_ist
  FROM orders_dedup d JOIN experiment e USING(customer_id) WHERE d.status='DELIVERED'
)
SELECT SUM(CASE WHEN h_raw BETWEEN 0 AND 3 AND ts_ist < TIMESTAMP '2026-09-28' THEN 1 ELSE 0 END) AS prelaunch_misclassified,
       SUM(CASE WHEN h_raw BETWEEN 0 AND 3 THEN 1 ELSE 0 END) AS naive_night_delivered,
       ROUND(AVG(CASE WHEN h_raw BETWEEN 0 AND 3 AND experiment_group='free_delivery' THEN CASE WHEN delivery_fee=0 THEN 1.0 ELSE 0 END END), 3) AS naive_free_zero_share,
       SUM(CASE WHEN h_raw BETWEEN 0 AND 3 AND experiment_group='free_delivery' THEN 1 ELSE 0 END) AS naive_free_n
FROM x
""").iloc[0].to_dict()
noncanon = one("SELECT COUNT(*) FROM orders_dedup WHERE city NOT IN ('Bengaluru','Mumbai','Gurugram','Hyderabad')")
variants = one("SELECT COUNT(DISTINCT city) FROM orders_dedup")
refund_rows = one("SELECT COUNT(*) FROM refunds")
refund_matched = one("SELECT COUNT(*) FROM refunds r JOIN orders_norm o ON o.order_id = r.base_order_id AND o.status = 'DELIVERED'")
refund_dupes_removed = one("SELECT COUNT(*) FROM raw_orders WHERE status='REFUNDED'") - refund_rows
refund_overlap_before = one("SELECT COUNT(*) FROM refunds r JOIN orders_norm o ON o.order_id = r.base_order_id")
cancelled_n = one("SELECT COUNT(*) FROM orders WHERE status='CANCELLED'")
cancelled_gmv = one("SELECT SUM(gmv) FROM orders WHERE status='CANCELLED'")
refund_amt_total = one("SELECT SUM(refund_amt) FROM orders")
refunds_on_cancelled = one("SELECT COUNT(*) FROM orders WHERE status <> 'DELIVERED' AND refund_amt <> 0")
delivered_n = one("SELECT COUNT(*) FROM delivered")
refunded_delivered = one("SELECT COUNT(*) FROM delivered WHERE is_refunded")
# phantom night rows from naive refund timestamps
phantom_night_refunds = one("SELECT COUNT(*) FROM refunds WHERE hour(refunded_at_ist) BETWEEN 0 AND 3")
phantom_prelaunch = one("SELECT COUNT(*) FROM refunds WHERE hour(refunded_at_ist) BETWEEN 0 AND 3 AND refunded_at_ist < TIMESTAMP '2026-09-28'")
phantom_closed_store = one("SELECT COUNT(*) FROM orders_norm o JOIN stores s USING(store_id) WHERE o.is_night AND NOT s.night_enabled AND o.status='REFUNDED'")
real_night_closed = one("SELECT COUNT(*) FROM delivered WHERE is_night AND NOT night_enabled")
prelaunch_night_orders = one("SELECT COUNT(*) FROM delivered WHERE is_night AND NOT is_post_launch")
delivered_hour45 = one("SELECT COUNT(*) FROM delivered WHERE hour_ist IN (4,5)")
null_delivered_minutes = one("SELECT COUNT(*) FROM delivered WHERE delivered_minutes IS NULL")
null_group_delivered = one("SELECT COUNT(*) FROM delivered WHERE experiment_group IS NULL")
zero_fee_compliance_after = q("SELECT experiment_group, is_night, AVG(CASE WHEN delivery_fee = 0 THEN 1.0 ELSE 0 END) z FROM delivered WHERE is_post_launch GROUP BY 1,2 ORDER BY 1,2")
store_nights = one("SELECT COUNT(DISTINCT store_id || CAST(order_date AS VARCHAR)) FROM delivered WHERE is_night AND is_post_launch")
store_cost_total = one("SELECT SUM(store_cost) FROM delivered")
city_mismatch = one("SELECT COUNT(*) FROM orders o JOIN stores s USING(store_id) WHERE o.city <> s.city")
rider_city_mismatch = one("SELECT COUNT(*) FROM delivered d JOIN riders r USING(rider_id) JOIN stores s USING(store_id) WHERE r.city <> s.city")
min_store_night = one("SELECT MIN(store_night_orders) FROM delivered WHERE is_night")

audit = [
    dict(step=1, issue="Raw orders ingested", rows_before=raw, rows_affected=0, rows_after=raw,
         fix="None - baseline", evidence="340,249 rows x 15 columns; 2026-08-03 06:00 to 2026-11-23 05:03 IST once timezone-fixed"),
    dict(step=2, issue="Test orders (is_test = TRUE)", rows_before=raw, rows_affected=test_rows, rows_after=after_test,
         fix="Drop rows where is_test = TRUE",
         evidence="917 orders with GMV = Rs 1.00 exactly, delivery_fee mostly Rs 15, no row in customers.csv and no experiment assignment; synthetic probes"),
    dict(step=3, issue="Duplicate order_id (cross-system + same-source)", rows_before=after_test, rows_affected=dedup_removed, rows_after=after_test - dedup_removed,
         fix="ROW_NUMBER() OVER (PARTITION BY order_id) keep app row, one row per order_id",
         evidence=f"{int(dup_breakdown['cross_system_utc_ist'])} app-vs-legacy_pos (same order, timestamps 5h30m apart = UTC vs IST), "
                  f"{int(dup_breakdown['exact_same_source'])} exact same-source copies, {int(dup_breakdown['city_spelling_conflict'])} same-source copies differing only in city spelling. "
                  f"GMV conflicts inside duplicate groups: {int(dup_breakdown['value_conflict'])}"),
    dict(step=4, issue="Mixed timezones: legacy_pos in UTC, app in IST", rows_before=after_test - dedup_removed, rows_affected=utc_rows, rows_after=after_test - dedup_removed,
         fix="legacy_pos timestamps +05:30 to IST; app timestamps already IST; all analysis on ts_ist",
         evidence=f"{int(dup_breakdown['cross_system_utc_ist'])} duplicate pairs differ by exactly 5h30m. Raw-hour night classification is wrong for legacy_pos: "
                  f"IST 00:00-04:00 is stored as 18:30-22:30 UTC (looks like late evening) while IST 05:30-09:30 is stored as 00:00-04:00 UTC (looks like night); "
                  f"{int(naive['naive_night_delivered']):,} delivered orders fall in raw hours 0-3, incl. {int(naive['prelaunch_misclassified']):,} pre-launch rows that look like night orders. "
                  f"Manipulation check: zero-fee share among free-delivery night orders was {100*naive['naive_free_zero_share']:.1f}% on raw hours vs 100.0% after conversion"),
    dict(step=5, issue="City spellings: 13 variants for 4 cities", rows_before=after_test - dedup_removed, rows_affected=noncanon, rows_after=after_test - dedup_removed,
         fix="Map to 4 canonical cities (Bengaluru: Bengaluru/Bangalore/BLR/bengaluru; Mumbai: Mumbai/Bombay/mumbai; Gurugram: Gurugram/Gurgaon/gurugram; Hyderabad: Hyderabad/Hyd/hyderabad)",
         evidence=f"{variants} distinct raw spellings; after mapping 0 mismatches against stores.city and 0 against riders.city"),
    dict(step=6, issue="Refund rows stored as negative-GMV orders (order_id = Oxxxx-R)", rows_before=after_test - dedup_removed, rows_affected=refund_rows, rows_after=after_test - dedup_removed - refund_rows,
         fix="Match -R rows to base order_id, resolve as refund_amt on the delivered order (net_gmv = gmv + refund_amt); never counted as orders or as night orders",
         evidence=f"{refund_rows} refund rows (after removing {refund_dupes_removed} duplicate refund rows), {refund_matched}/{refund_rows} matched a DELIVERED order, same customer & store, "
                  f"amount 20-100% of base GMV (mean 60%), recorded exactly 6h after order. Rs {refund_amt_total/1e5:.1f} L netted off GMV. "
                  f"Before the fix {phantom_night_refunds} refund rows landed in 00:00-04:00 by their own timestamp (order time + 6h), incl. {phantom_prelaunch} pre-launch rows - the only source of 'night orders' before launch - and {phantom_closed_store} rows at night-closed stores; after the fix 0 night orders occur at night-closed stores and 0 delivered night orders exist before launch"),
    dict(step=7, issue="Cancelled orders carry positive GMV but were never fulfilled", rows_before=after_test - dedup_removed - refund_rows, rows_affected=cancelled_n, rows_after=delivered_n,
         fix="Keep for cancellation-rate KPIs; exclude from GMV, AOV, net revenue and margin (zero revenue, zero cost)",
         evidence=f"{cancelled_n} cancelled orders, Rs {cancelled_gmv/1e5:.1f} L of booked-but-never-delivered GMV, no delivered_minutes; 0 refunds attached to cancelled orders"),
    dict(step=8, issue="promo_code NULL = no promo; delivered_minutes NULL only on non-delivered rows", rows_before=delivered_n, rows_affected=one("SELECT COUNT(*) FROM delivered WHERE promo_code = 'NONE'"), rows_after=delivered_n,
         fix="Replace NULL promo with 'NONE'; NULL delivered_minutes only on cancelled/refunded rows so 0 remain after cleaning",
         evidence=f"delivered rows with NULL delivered_minutes: {null_delivered_minutes}; NULL experiment_group: {null_group_delivered}; hours 04-05 have {delivered_hour45} delivered orders (service closed 04:00-06:00)"),
    dict(step=9, issue="Night store cost (Rs 2,300 per night-enabled store per night)", rows_before=delivered_n, rows_affected=one("SELECT COUNT(*) FROM delivered WHERE store_cost > 0"), rows_after=delivered_n,
         fix="56 nights (2026-09-28..2026-11-22) x 16 night-enabled stores = 896 store-nights, Rs 2,300 / that store-night's delivered night orders",
         evidence=f"896 store-nights, min {min_store_night} orders in any store-night (no empty nights); total allocated Rs {store_cost_total/1e5:.2f} L = 56*16*2300. Truncated 57th night (Nov 23) has zero orders and is excluded (would add Rs 36,800 of cost with no demand)"),
    dict(step=10, issue="Referential integrity checks", rows_before=delivered_n, rows_affected=0, rows_after=delivered_n,
         fix="No fix needed", evidence=f"order vs store city mismatches: {city_mismatch}; rider vs store city mismatches: {rider_city_mismatch}; night orders at night-closed stores: {real_night_closed}; pre-launch night orders: {prelaunch_night_orders}"),
]
adf = pd.DataFrame(audit)
adf.to_csv("answers/dq_audit.csv", index=False)
json.dump(audit, open("answers/dq_audit.json", "w"), indent=2, default=float)

# extra facts for the report
facts = dict(
    raw_rows=int(raw), test_rows=int(test_rows), dedup_removed=int(dedup_removed), dup_breakdown=dup_breakdown,
    utc_rows=int(utc_rows), noncanon=int(noncanon), refund_rows=int(refund_rows), refund_matched=int(refund_matched),
    refund_amt_total=float(refund_amt_total), refunded_delivered=int(refunded_delivered), cancelled_n=int(cancelled_n),
    cancelled_gmv=float(cancelled_gmv), delivered_n=int(delivered_n), store_nights=int(store_nights),
    store_cost_total=float(store_cost_total), phantom_night_refunds=int(phantom_night_refunds),
    phantom_closed_store=int(phantom_closed_store), phantom_prelaunch=int(phantom_prelaunch), naive=naive, real_night_closed=int(real_night_closed),
    prelaunch_night_orders=int(prelaunch_night_orders), min_store_night=int(min_store_night),
    zero_fee_after=zero_fee_compliance_after.to_dict(orient="records"),
)
json.dump(facts, open("answers/dq_facts.json", "w"), indent=2, default=float)

print("warehouse built:", DB)
print(q("SELECT status, COUNT(*) n, ROUND(SUM(gmv)/1e5,2) gmv_l FROM orders GROUP BY 1").to_string(index=False))
print(q("SELECT is_night, COUNT(*) n, ROUND(AVG(net_revenue),2) net_rev, ROUND(AVG(cm),2) cm, ROUND(SUM(cm)/1e5,2) cm_l FROM delivered GROUP BY 1").to_string(index=False))
print("DQ audit rows:", len(adf))
print(adf[["step", "issue", "rows_before", "rows_affected", "rows_after"]].to_string(index=False))

# exports for dashboard / report / notebook
con.execute("COPY (SELECT * FROM delivered) TO 'data/processed/delivered.parquet' (FORMAT PARQUET)")
con.execute("COPY (SELECT * FROM orders) TO 'data/processed/orders.parquet' (FORMAT PARQUET)")
con.close()
