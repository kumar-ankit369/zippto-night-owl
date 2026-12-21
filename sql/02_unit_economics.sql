-- =====================================================================
-- 02_unit_economics.sql  —  contribution margin build-up (M2)
-- =====================================================================

-- Night vs day P&L since launch (56 nights, 2026-09-28..2026-11-22)
CREATE OR REPLACE VIEW v_night_pnl AS
SELECT is_night,
       COUNT(*)                                        AS orders,
       SUM(gmv)                                        AS gmv,
       SUM(refund_amt)                                 AS refunds,
       SUM(net_gmv)                                    AS net_gmv,
       SUM(discount)                                   AS discount,
       SUM(delivery_fee)                               AS delivery_fee,
       SUM(0.22 * (net_gmv - discount))                AS gross_profit_on_goods,
       SUM(net_revenue)                                AS net_revenue,
       SUM(rider_cost)                                 AS rider_cost,
       SUM(packaging_cost)                             AS packaging_cost,
       SUM(store_cost)                                 AS store_cost,
       SUM(cm_before_store)                            AS cm_before_store,
       SUM(cm)                                         AS cm
FROM delivered
WHERE is_post_launch
GROUP BY 1;

-- Hour-band build-up
CREATE OR REPLACE VIEW v_band_economics AS
SELECT b.band, b.band_order, d.is_post_launch,
       COUNT(*)                     AS orders,
       AVG(d.gmv)                   AS aov,
       AVG(d.net_gmv)               AS net_gmv_po,
       AVG(d.discount)              AS discount_po,
       AVG(d.delivery_fee)          AS fee_po,
       AVG(d.net_revenue)           AS net_rev_po,
       AVG(d.rider_cost)            AS rider_po,
       AVG(d.packaging_cost)        AS packaging_po,
       AVG(d.store_cost)            AS store_cost_po,
       AVG(d.cm_before_store)       AS cm_before_store_po,
       AVG(d.cm)                    AS cm_po,
       SUM(d.cm)                    AS cm_total,
       AVG(d.on_time)               AS on_time_rate
FROM delivered d
JOIN dim_band b ON d.hour_ist BETWEEN b.hour_from AND b.hour_to
GROUP BY 1, 2, 3;

-- Night economics by city and experiment arm
CREATE OR REPLACE VIEW v_night_city_arm AS
SELECT city, experiment_group,
       COUNT(*)               AS orders,
       AVG(gmv)               AS aov,
       AVG(net_revenue)       AS net_rev_po,
       AVG(rider_cost)        AS rider_po,
       AVG(packaging_cost)    AS packaging_po,
       AVG(store_cost)        AS store_cost_po,
       AVG(cm_before_store)   AS cm_before_store_po,
       AVG(cm)                AS cm_po,
       SUM(cm)                AS cm_total,
       AVG(delivery_fee)      AS fee_po
FROM delivered
WHERE is_night AND is_post_launch
GROUP BY 1, 2;

-- Store-night volume and break-even position
CREATE OR REPLACE VIEW v_store_night AS
WITH sn AS (
    SELECT store_id, city, order_date, COUNT(*) AS orders, AVG(cm_before_store) AS cm_pre
    FROM delivered WHERE is_night GROUP BY 1, 2, 3
)
SELECT store_id, city,
       COUNT(*)                                   AS nights,
       SUM(orders)                                AS night_orders,
       AVG(orders)                                AS orders_per_night,
       AVG(cm_pre)                                AS cm_pre_po,
       2300.0 / AVG(orders)                       AS store_cost_po,
       AVG(cm_pre) - 2300.0 / AVG(orders)         AS cm_po,
       SUM(CASE WHEN cm_pre * orders > 2300 THEN 1 ELSE 0 END) AS nights_cm_positive,
       SUM(orders * cm_pre - 2300.0)              AS store_cm_total
FROM sn
GROUP BY 1, 2;
