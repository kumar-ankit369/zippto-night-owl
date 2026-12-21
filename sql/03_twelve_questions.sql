-- =====================================================================
-- 03_twelve_questions.sql  —  one block per business question
-- Each block starts with:  -- @Qn | question text
-- Blocks without a trailing SELECT (e.g. Q10-Q12) are computed from the
-- returned aggregates in pipeline/run_answers.py for confidence intervals.
-- =====================================================================

-- @Q1 | How big is the night business since launch, and what share of orders and GMV is it?
SELECT COUNT(*)                                                          AS delivered_orders,
       SUM(CASE WHEN is_night THEN 1 ELSE 0 END)                         AS night_orders,
       ROUND(100.0 * AVG(CASE WHEN is_night THEN 1 ELSE 0 END), 2)       AS night_order_share_pct,
       ROUND(SUM(gmv) / 1e7, 3)                                          AS gmv_crore,
       ROUND(SUM(CASE WHEN is_night THEN gmv ELSE 0 END) / 1e7, 3)       AS night_gmv_crore,
       ROUND(100.0 * SUM(CASE WHEN is_night THEN gmv ELSE 0 END) / SUM(gmv), 2) AS night_gmv_share_pct,
       ROUND(SUM(CASE WHEN is_night THEN net_revenue ELSE 0 END) / 1e5, 2)      AS night_net_revenue_lakh,
       ROUND(SUM(CASE WHEN is_night THEN cm ELSE 0 END) / 1e5, 2)               AS night_cm_lakh
FROM delivered
WHERE is_post_launch;

-- @Q2 | What does a night order look like versus a daytime order, by hour band?
SELECT b.band,
       COUNT(*)                                               AS orders,
       ROUND(AVG(d.gmv), 2)                                   AS aov_gmv,
       ROUND(AVG(d.net_gmv), 2)                               AS avg_net_gmv_after_refunds,
       ROUND(AVG(d.discount), 2)                              AS avg_discount,
       ROUND(100.0 * SUM(d.discount) / SUM(d.gmv), 2)         AS discount_pct_of_gmv,
       ROUND(AVG(d.delivery_fee), 2)                          AS avg_delivery_fee,
       ROUND(AVG(d.net_revenue), 2)                           AS net_revenue_per_order
FROM delivered d
JOIN dim_band b ON d.hour_ist BETWEEN b.hour_from AND b.hour_to
WHERE d.is_post_launch
GROUP BY 1, b.band_order
ORDER BY b.band_order;

-- @Q3 | Are night orders contribution-margin positive? Full build-up per order by hour band (since launch).
SELECT b.band,
       COUNT(*)                                        AS orders,
       ROUND(AVG(d.net_revenue), 2)                    AS step1_net_revenue,
       ROUND(AVG(d.rider_cost), 2)                     AS step2_less_rider,
       ROUND(AVG(d.packaging_cost), 2)                 AS step3_less_packaging,
       ROUND(AVG(d.store_cost), 2)                     AS step4_less_night_store_cost,
       ROUND(AVG(d.cm), 2)                             AS contribution_margin_per_order,
       ROUND(SUM(d.cm) / 1e5, 2)                       AS contribution_margin_lakh,
       ROUND(100.0 * SUM(d.cm) / SUM(d.gmv), 1)        AS cm_pct_of_gmv
FROM delivered d
JOIN dim_band b ON d.hour_ist BETWEEN b.hour_from AND b.hour_to
WHERE d.is_post_launch
GROUP BY 1, b.band_order
ORDER BY b.band_order;

-- @Q4 | How does night contribution margin differ by city and by experiment arm (fee regime)?
SELECT city,
       COUNT(*)                                                          AS night_orders,
       ROUND(AVG(gmv), 2)                                                AS aov,
       ROUND(AVG(CASE WHEN experiment_group = 'control' THEN delivery_fee END), 2)       AS control_fee,
       ROUND(AVG(net_revenue), 2)                                        AS net_revenue_po,
       ROUND(AVG(rider_cost + packaging_cost), 2)                        AS rider_plus_packaging_po,
       ROUND(AVG(store_cost), 2)                                         AS night_store_cost_po,
       ROUND(AVG(cm_before_store), 2)                                    AS cm_before_store_po,
       ROUND(AVG(cm), 2)                                                 AS cm_per_order_blended,
       ROUND(AVG(CASE WHEN experiment_group = 'control'      THEN cm END), 2) AS cm_per_order_control,
       ROUND(AVG(CASE WHEN experiment_group = 'free_delivery' THEN cm END), 2) AS cm_per_order_free_delivery,
       ROUND(SUM(cm) / 1e5, 2)                                           AS total_night_cm_lakh,
       ROUND(AVG(delivered_minutes), 1)                                  AS avg_delivery_minutes
FROM delivered
WHERE is_night AND is_post_launch
GROUP BY 1
ORDER BY cm_per_order_blended;

-- @Q5 | What is the break-even volume per night store, and how many stores clear it?
WITH arms AS (
    SELECT experiment_group AS fee_regime,
           ROUND(AVG(cm_before_store), 2)                AS cm_before_store_po,
           ROUND(2300.0 / AVG(cm_before_store), 1)       AS breakeven_orders_per_store_night,
           COUNT(*)                                      AS night_orders
    FROM delivered WHERE is_night GROUP BY 1
), blend AS (
    SELECT 'blended (actual mix)' AS fee_regime,
           ROUND(AVG(cm_before_store), 2)                AS cm_before_store_po,
           ROUND(2300.0 / AVG(cm_before_store), 1)       AS breakeven_orders_per_store_night,
           COUNT(*)                                      AS night_orders
    FROM delivered WHERE is_night
), by_city AS (
    SELECT city || ' (actual mix)' AS fee_regime,
           ROUND(AVG(cm_before_store), 2)                AS cm_before_store_po,
           ROUND(2300.0 / AVG(cm_before_store), 1)       AS breakeven_orders_per_store_night,
           COUNT(*)                                      AS night_orders
    FROM delivered WHERE is_night GROUP BY 1
)
SELECT * FROM arms
UNION ALL SELECT * FROM blend
UNION ALL SELECT * FROM by_city
ORDER BY fee_regime;

-- @Q5b | Store-level night scorecard (control-fee break-even = Rs 2,300 / control cm before store)
WITH sn AS (
    SELECT store_id, order_date, COUNT(*) AS n,
           AVG(CASE WHEN experiment_group = 'control' THEN cm_before_store END) AS cm_pre_control
    FROM delivered WHERE is_night GROUP BY 1, 2
)
SELECT s.store_id, s.city,
       SUM(sn.n)                                                      AS night_orders,
       COUNT(*)                                                       AS nights,
       ROUND(AVG(sn.n), 1)                                            AS orders_per_store_night,
       ROUND(AVG(sn.cm_pre_control), 2)                               AS cm_before_store_control,
       ROUND(2300.0 / AVG(sn.cm_pre_control), 1)                      AS breakeven_orders_at_control_fee,
       ROUND(2300.0 / AVG(sn.n), 2)                                   AS night_store_cost_per_order,
       ROUND(AVG(sn.cm_pre_control) - 2300.0 / AVG(sn.n), 2)         AS cm_per_order_control_fee,
       ROUND(SUM(sn.n * sn.cm_pre_control - 2300.0) / 1e5, 2)        AS store_night_cm_control_fee_lakh
FROM sn JOIN stores s USING (store_id)
GROUP BY 1, 2
ORDER BY cm_per_order_control_fee;

-- @Q6 | What do refunds and cancellations cost at night versus day?
SELECT is_night,
       COUNT(*)                                                               AS delivered_orders,
       SUM(is_refunded::INT)                                                  AS refunded_orders,
       ROUND(100.0 * AVG(is_refunded::INT), 2)                                AS refund_rate_pct,
       ROUND(AVG(CASE WHEN is_refunded THEN refund_amt END), 2)               AS avg_refund_amount,
       ROUND(SUM(refund_amt) / 1e5, 2)                                        AS refunds_lakh,
       ROUND(0.22 * SUM(refund_amt) / 1e5, 2)                                 AS net_revenue_lost_to_refunds_lakh,
       ROUND(AVG(net_gmv), 2)                                                 AS avg_net_gmv_after_refunds
FROM delivered
WHERE is_post_launch
GROUP BY 1;

-- @Q6b | Cancellation rate at night versus day (cancelled orders have no delivered_minutes)
SELECT is_night,
       COUNT(*)                                                               AS attempted_orders,
       SUM((status = 'CANCELLED')::INT)                                       AS cancelled_orders,
       ROUND(100.0 * AVG((status = 'CANCELLED')::INT), 2)                     AS cancellation_rate_pct
FROM orders
WHERE is_post_launch
GROUP BY 1;

-- @Q7 | What is on-time performance by hour band, and do late deliveries drive refunds?
SELECT b.band,
       COUNT(*)                                        AS orders,
       ROUND(100.0 * AVG(d.on_time), 1)                AS on_time_pct,
       ROUND(AVG(d.delivered_minutes), 1)              AS avg_delivered_minutes,
       ROUND(AVG(d.promised_minutes), 1)               AS promised_minutes,
       ROUND(100.0 * AVG(d.is_refunded::INT), 2)       AS refund_rate_pct
FROM delivered d
JOIN dim_band b ON d.hour_ist BETWEEN b.hour_from AND b.hour_to
WHERE d.is_post_launch
GROUP BY 1, b.band_order
ORDER BY b.band_order;

-- @Q7b | Refund rate by lateness bucket (delivered_minutes - promised_minutes)
SELECT CASE WHEN delivered_minutes <= promised_minutes THEN 'on time'
            WHEN delivered_minutes - promised_minutes <= 2 THEN '1-2 min late'
            WHEN delivered_minutes - promised_minutes <= 5 THEN '3-5 min late'
            ELSE 'more than 5 min late' END                 AS lateness,
       COUNT(*)                                             AS orders,
       ROUND(100.0 * AVG(is_refunded::INT), 2)              AS refund_rate_pct,
       ROUND(100.0 * AVG(on_time), 1)                       AS on_time_pct
FROM delivered
WHERE is_post_launch
GROUP BY 1
ORDER BY 2 DESC;

-- @Q7c | Night on-time by city
SELECT city,
       COUNT(*)                           AS night_orders,
       ROUND(100.0 * AVG(on_time), 1)     AS on_time_pct,
       ROUND(AVG(delivered_minutes), 1)   AS avg_delivered_minutes
FROM delivered
WHERE is_night AND is_post_launch
GROUP BY 1
ORDER BY on_time_pct;

-- @Q8 | How much discount and promo spend goes into night orders?
SELECT is_night,
       COUNT(*)                                                        AS orders,
       SUM((discount > 0)::INT)                                        AS discounted_orders,
       ROUND(100.0 * AVG((discount > 0)::INT), 1)                      AS pct_orders_discounted,
       ROUND(AVG(CASE WHEN discount > 0 THEN discount END), 2)         AS avg_discount_when_used,
       ROUND(SUM(discount) / 1e5, 2)                                   AS discount_spend_lakh,
       ROUND(100.0 * SUM(discount) / SUM(gmv), 2)                      AS discount_pct_of_gmv,
       ROUND(100.0 * SUM(CASE WHEN promo_code = 'NIGHT15' THEN discount ELSE 0 END) / NULLIF(SUM(discount), 0), 1) AS pct_discount_from_NIGHT15
FROM delivered
WHERE is_post_launch
GROUP BY 1;

-- @Q8b | Discount by promo code at night (since launch)
SELECT promo_code,
       COUNT(*)                                AS night_orders,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_of_night_orders,
       ROUND(AVG(discount), 2)                 AS avg_discount,
       ROUND(SUM(discount) / 1e5, 2)           AS discount_lakh,
       ROUND(AVG(gmv), 2)                      AS aov
FROM delivered
WHERE is_night AND is_post_launch
GROUP BY 1
ORDER BY night_orders DESC;

-- @Q9 | Do night users come back? Repeat rate and frequency of night users versus day-only users (since launch).
WITH c AS (
    SELECT customer_id,
           COUNT(*)                       AS orders,
           SUM(is_night::INT)             AS night_orders,
           MAX(is_night::INT)             AS any_night,
           COUNT(DISTINCT order_date)     AS active_days,
           SUM(gmv)                       AS gmv
    FROM delivered
    WHERE is_post_launch
    GROUP BY 1
)
SELECT CASE WHEN any_night = 1 THEN 'night users' ELSE 'day-only users' END AS segment,
       COUNT(*)                                        AS customers,
       ROUND(AVG(orders), 2)                           AS avg_orders_in_8_weeks,
       ROUND(AVG(orders) / 8.0, 2)                     AS avg_orders_per_week,
       ROUND(100.0 * AVG((orders >= 2)::INT), 1)       AS repeat_rate_pct,
       ROUND(AVG(night_orders), 2)                     AS avg_night_orders,
       ROUND(AVG(CASE WHEN any_night = 1 THEN night_orders END), 2) AS avg_night_orders_per_night_user,
       ROUND(AVG(active_days), 1)                      AS avg_active_days,
       ROUND(AVG(gmv), 0)                              AS avg_gmv_8w
FROM c
GROUP BY 1
ORDER BY 1;

-- @Q9b | Week-to-week repeat of night users: first-night cohort and whether they order again in a later week
WITH fn AS (
    SELECT customer_id, MIN(exp_week) AS first_night_week, MIN(order_date) AS first_night_date
    FROM delivered WHERE is_night GROUP BY 1
), later AS (
    SELECT DISTINCT f.customer_id, f.first_night_week, f.first_night_date
    FROM fn f
    JOIN delivered d ON d.customer_id = f.customer_id AND d.order_date > f.first_night_date
)
SELECT COUNT(*)                                                                   AS night_users,
       COUNT(l.customer_id)                                                       AS returned_in_later_week,
       ROUND(100.0 * COUNT(l.customer_id) / COUNT(*), 1)                          AS return_rate_pct
FROM fn LEFT JOIN (SELECT DISTINCT customer_id FROM later) l USING (customer_id);

-- @Q10 | Experiment: did free delivery increase night conversion (trial) and night-order frequency? (ITT, 42,000 assigned customers, 8 weeks)
WITH c AS (
    SELECT e.customer_id, e.experiment_group,
           COUNT(d.order_id)                                          AS night_orders,
           MAX(CASE WHEN d.order_id IS NOT NULL THEN 1 ELSE 0 END)    AS any_night,
           COUNT(DISTINCT CASE WHEN d.order_id IS NOT NULL THEN d.exp_week END) AS night_active_weeks,
           COALESCE(SUM(d.gmv), 0)                                    AS night_gmv,
           COALESCE(SUM(d.cm), 0)                                     AS night_cm
    FROM experiment e
    LEFT JOIN delivered d
      ON d.customer_id = e.customer_id AND d.is_night AND d.is_post_launch
    GROUP BY 1, 2
)
SELECT experiment_group,
       COUNT(*)                                                              AS customers,
       SUM(any_night)                                                        AS customers_with_a_night_order,
       ROUND(100.0 * AVG(any_night), 2)                                      AS night_conversion_pct,
       ROUND(AVG(night_orders), 4)                                           AS night_orders_per_customer,
       ROUND(AVG(night_orders) / 8.0, 4)                                     AS night_orders_per_customer_per_week,
       ROUND(AVG(CASE WHEN any_night = 1 THEN night_orders END), 3)          AS night_orders_per_night_customer,
       ROUND(AVG(night_active_weeks), 3)                                     AS night_active_weeks_per_customer,
       ROUND(AVG(night_gmv), 2)                                              AS night_gmv_per_customer,
       ROUND(AVG(night_cm), 2)                                               AS night_cm_per_customer
FROM c
GROUP BY 1
ORDER BY 1;

-- @Q11 | Experiment: did free delivery change AOV and contribution margin? (night orders + customer-level totals)
SELECT experiment_group,
       COUNT(*)                                              AS night_orders,
       ROUND(AVG(gmv), 2)                                    AS aov,
       ROUND(AVG(net_gmv), 2)                                AS avg_net_gmv,
       ROUND(AVG(discount), 2)                               AS avg_discount,
       ROUND(AVG(delivery_fee), 2)                           AS avg_delivery_fee,
       ROUND(AVG(net_revenue), 2)                            AS net_revenue_po,
       ROUND(AVG(cm_before_store), 2)                        AS cm_before_store_po,
       ROUND(AVG(cm), 2)                                     AS cm_per_order,
       ROUND(100.0 * AVG(is_refunded::INT), 2)               AS refund_rate_pct,
       ROUND(SUM(cm) / 1e5, 2)                               AS night_cm_total_lakh,
       ROUND(SUM(delivery_fee) / 1e5, 2)                     AS delivery_fee_revenue_lakh
FROM delivered
WHERE is_night AND is_post_launch
GROUP BY 1
ORDER BY 1;

-- @Q11b | Experiment: all-in contribution margin per assigned customer (night + day) and day-order spillover
WITH c AS (
    SELECT e.customer_id, e.experiment_group,
           COALESCE(SUM(d.cm), 0)                                              AS total_cm,
           COALESCE(SUM(CASE WHEN d.is_night THEN d.cm ELSE 0 END), 0)         AS night_cm,
           COALESCE(SUM(CASE WHEN NOT d.is_night THEN d.cm ELSE 0 END), 0)     AS day_cm,
           COUNT(d.order_id)                                                   AS total_orders,
           COALESCE(SUM((NOT d.is_night)::INT), 0)                             AS day_orders,
           COALESCE(SUM(d.is_night::INT), 0)                                   AS night_orders
    FROM experiment e
    LEFT JOIN delivered d
      ON d.customer_id = e.customer_id AND d.is_post_launch
    GROUP BY 1, 2
)
SELECT experiment_group,
       COUNT(*)                           AS customers,
       ROUND(AVG(total_cm), 2)            AS total_cm_per_customer,
       ROUND(AVG(night_cm), 2)            AS night_cm_per_customer,
       ROUND(AVG(day_cm), 2)              AS day_cm_per_customer,
       ROUND(AVG(total_orders), 4)        AS total_orders_per_customer,
       ROUND(AVG(day_orders), 4)          AS day_orders_per_customer,
       ROUND(AVG(night_orders), 4)        AS night_orders_per_customer
FROM c
GROUP BY 1
ORDER BY 1;

-- @Q12 | Is the free-delivery effect a novelty? Weekly treatment vs control by experiment week (1 = Sep 28-Oct 4 ... 8 = Nov 16-22).
WITH c AS (
    SELECT e.customer_id, e.experiment_group, w.exp_week,
           COALESCE(COUNT(d.order_id), 0) AS night_orders,
           COALESCE(SUM(d.cm), 0)         AS night_cm
    FROM experiment e
    CROSS JOIN (SELECT UNNEST(range(1, 9)) AS exp_week) w
    LEFT JOIN delivered d
      ON d.customer_id = e.customer_id AND d.is_night AND d.exp_week = w.exp_week
    GROUP BY 1, 2, 3
)
SELECT exp_week,
       experiment_group,
       COUNT(*)                                              AS customers,
       SUM((night_orders > 0)::INT)                          AS night_active_customers,
       ROUND(100.0 * AVG((night_orders > 0)::INT), 2)        AS weekly_conversion_pct,
       ROUND(AVG(night_orders), 4)                           AS night_orders_per_customer,
       SUM(night_orders)                                     AS night_orders,
       ROUND(AVG(night_cm), 2)                               AS night_cm_per_customer
FROM c
GROUP BY 1, 2
ORDER BY 1, 2;
