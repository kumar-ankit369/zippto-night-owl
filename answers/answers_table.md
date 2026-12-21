# Zippto Night Owl — the 12 questions, answers and queries

> The brief did not include the 12-question list or an answer key (the dataset zip and pasted brief contain neither). These 12 questions were reconstructed to cover every decision-relevant metric in the brief (volume, AOV/GMV, unit economics, city/store, refunds/cancellations, SLA, discounts, retention, experiment effect/ROI/novelty). Each is answered by the SQL shown, executed end-to-end by `pipeline/run_analysis.py`; numbers are generated, not typed. An extra-metrics appendix follows.


## Q1. How big is the night business since launch, and what share of orders and GMV is it?

**Answer.** Night (00:00-04:00 IST) is 16.9% of delivered orders and 14.4% of GMV since launch but only 14.2% of net revenue and turns a Rs 7.15 lakh contribution LOSS (vs +Rs 136.99 L in the day). It is a low-GMV-per-order frequency business, not a scale business.

**Headline:** Night share of delivered orders / GMV = **16.89% / 14.37%**

| delivered_orders | night_orders | night_order_share_pct | gmv_crore | night_gmv_crore | night_gmv_share_pct | night_net_revenue_lakh | night_cm_lakh |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 173726 | 29,343.00 | 16.89 | 9.70 | 1.39 | 14.37 | 32.53 | -7.15 |

```sql
SELECT COUNT(*)                                                          AS delivered_orders,
       SUM(CASE WHEN is_night THEN 1 ELSE 0 END)                         AS night_orders,
       ROUND(100.0 * AVG(CASE WHEN is_night THEN 1 ELSE 0 END), 2)       AS night_order_share_pct,
       ROUND(SUM(gmv) / 1e7, 3)                                          AS gmv_crore,
       ROUND(SUM(CASE WHEN is_night THEN gmv ELSE 0 END) / 1e7, 3)       AS night_gmv_crore,
       ROUND(100.0 * SUM(CASE WHEN is_night THEN gmv ELSE 0 END) / SUM(gmv), 2) AS night_gmv_share_pct,
       ROUND(SUM(CASE WHEN is_night THEN net_revenue ELSE 0 END) / 1e5, 2)      AS night_net_revenue_lakh,
       ROUND(SUM(CASE WHEN is_night THEN cm ELSE 0 END) / 1e5, 2)               AS night_cm_lakh
FROM delivered
WHERE is_post_launch
```


## Q2. What does a night order look like versus a daytime order, by hour band?

**Answer.** Night AOV is Rs 475 vs Rs 573-579 in the day (18% lower); after a 4.6% refund rate net GMV is Rs 462. Discounting looks similar in % terms (2.28% of GMV vs 2.0-2.1% by day; Rs 10.84/order, Rs 60 when used). The structural difference is delivery fee: Rs 11.58 average at night because half the customers got free delivery, vs Rs 15 in the day.

**Headline:** Night AOV (net GMV after refunds) = **Rs 475.08 (Rs 462.16)**

| band | orders | aov_gmv | avg_net_gmv_after_refunds | avg_discount | discount_pct_of_gmv | avg_delivery_fee | net_revenue_per_order |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Night 00-04 | 29343 | 475.08 | 462.16 | 10.84 | 2.28 | 11.58 | 110.87 |
| Morning 06-12 | 30545 | 573.51 | 562.75 | 11.63 | 2.03 | 15.00 | 136.25 |
| Afternoon 12-16 | 30504 | 579.48 | 568.68 | 11.85 | 2.05 | 15.00 | 137.50 |
| Evening 16-20 | 43957 | 572.92 | 562.76 | 11.65 | 2.03 | 15.00 | 136.24 |
| Late 20-24 | 39377 | 576.11 | 565.99 | 11.78 | 2.05 | 15.00 | 136.92 |

```sql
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
ORDER BY b.band_order
```


## Q3. Are night orders contribution-margin positive? Full build-up per order by hour band (since launch).

**Answer.** NO. A night order earns Rs 110.87 net revenue (22% of net GMV-discount = Rs 99.30, plus Rs 11.58 delivery fee), pays Rs 58 rider (night surcharge), Rs 7 packaging and Rs 70.23 night store cost (Rs 2,300/store-night / 32.8 orders) = Rs -24.36 CM per order, a -5.1% margin. Before store cost it is +Rs 45.87/order. Every daytime band makes +Rs 93-97/order. Night lost Rs 7.15 L in 56 nights.

**Headline:** Night contribution margin per order = **-Rs 24.36**

| band | orders | step1_net_revenue | step2_less_rider | step3_less_packaging | step4_less_night_store_cost | contribution_margin_per_order | contribution_margin_lakh | cm_pct_of_gmv |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Night 00-04 | 29343 | 110.87 | 58.00 | 7.00 | 70.23 | -24.36 | -7.15 | -5.10 |
| Morning 06-12 | 30545 | 136.25 | 34.00 | 7.00 | 0.00 | 95.25 | 29.09 | 16.60 |
| Afternoon 12-16 | 30504 | 137.50 | 34.00 | 7.00 | 0.00 | 96.50 | 29.44 | 16.70 |
| Evening 16-20 | 43957 | 136.24 | 34.00 | 7.00 | 0.00 | 95.24 | 41.87 | 16.60 |
| Late 20-24 | 39377 | 136.92 | 36.98 | 7.00 | 0.00 | 92.95 | 36.60 | 16.10 |

```sql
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
ORDER BY b.band_order
```


## Q4. How does night contribution margin differ by city and by experiment arm (fee regime)?

**Answer.** Night economics are a density story. Bengaluru (-Rs 4.69/order blended, store cost Rs 51) and Mumbai (-Rs 12.34, Rs 57) are close to break-even at the Rs 25 control fee (+Rs 7.57 and +Rs 1.33/order; SBEN/SMUM stores are CM-positive at control fee). Gurugram (-Rs 53.49) and Hyderabad (-Rs 54.67) carry Rs 98-102 store cost per order on ~23 orders/store-night and lose Rs 40/order even WITH the Rs 25 fee. Free delivery makes every city worse: -Rs 15.56 to -Rs 67.59 per order.

**Headline:** Best / worst city CM per night order (blended) = **Bengaluru -Rs 4.69 / Hyderabad -Rs 54.67**

| city | night_orders | aov | control_fee | net_revenue_po | rider_plus_packaging_po | night_store_cost_po | cm_before_store_po | cm_per_order_blended | cm_per_order_control | cm_per_order_free_delivery | total_night_cm_lakh | avg_delivery_minutes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hyderabad | 5061 | 478.21 | 25.00 | 112.12 | 65.00 | 101.80 | 47.12 | -54.67 | -40.42 | -67.59 | -2.77 | 12.50 |
| Gurugram | 5239 | 471.39 | 25.00 | 109.85 | 65.00 | 98.34 | 44.85 | -53.49 | -40.16 | -64.62 | -2.80 | 12.60 |
| Mumbai | 8973 | 472.94 | 25.00 | 110.08 | 65.00 | 57.42 | 45.08 | -12.34 | 1.33 | -23.67 | -1.11 | 12.50 |
| Bengaluru | 10070 | 477.32 | 25.00 | 111.47 | 65.00 | 51.16 | 46.47 | -4.69 | 7.57 | -15.56 | -0.47 | 12.50 |

```sql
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
ORDER BY cm_per_order_blended
```


## Q5. What is the break-even volume per night store, and how many stores clear it?

**Answer.** At the Rs 25 control fee a store-night needs 38.9 orders to cover Rs 2,300 (CM before store Rs 59.13); at free delivery (Rs 0 fee) 66.8 orders. Actual volume is 32.8 orders/store-night blended, so the average night store loses money; 8 of 16 stores (all 4 Bengaluru + all 4 Mumbai, 38.7-46.2 orders/night) clear the control-fee break-even, the 8 Gurugram/Hyderabad stores (22-24 orders) are far below it. A store becomes profitable at control fee once nightly volume reaches ~39 orders; at the current free-delivery fee mix it needs ~50.

**Headline:** Break-even orders per store-night at Rs 25 fee = **38.9 (vs 32.8 actual; 66.8 at free delivery)**

| fee_regime | cm_before_store_po | breakeven_orders_per_store_night | night_orders |
| --- | --- | --- | --- |
| Bengaluru (actual mix) | 46.47 | 49.50 | 10070 |
| Gurugram (actual mix) | 44.85 | 51.30 | 5239 |
| Hyderabad (actual mix) | 47.12 | 48.80 | 5061 |
| Mumbai (actual mix) | 45.08 | 51.00 | 8973 |
| blended (actual mix) | 45.87 | 50.10 | 29343 |
| control | 59.13 | 38.90 | 13589 |
| free_delivery | 34.43 | 66.80 | 15754 |

```sql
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
ORDER BY fee_regime
```


## Q6. What do refunds and cancellations cost at night versus day?

**Answer.** Night refunds are 1.5x more common: 4.62% of delivered night orders are refunded vs 2.99% in the day, and cancellations are 4.10% vs 2.49%. Average night refund is Rs 279 (60% of order value), costing Rs 3.79 L GMV and Rs 0.83 L net revenue. Cancelled orders carry no revenue or cost and are excluded from the CM base.

**Headline:** Night refund / cancellation rate = **4.62% / 4.10%**

| is_night | delivered_orders | refunded_orders | refund_rate_pct | avg_refund_amount | refunds_lakh | net_revenue_lost_to_refunds_lakh | avg_net_gmv_after_refunds |
| --- | --- | --- | --- | --- | --- | --- | --- |
| True | 29343 | 1,357.00 | 4.62 | -279.29 | -3.79 | -0.83 | 462.16 |
| False | 144383 | 4,320.00 | 2.99 | -348.10 | -15.04 | -3.31 | 564.89 |

```sql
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
GROUP BY 1
```


## Q7. What is on-time performance by hour band, and do late deliveries drive refunds?

**Answer.** Night on-time is 80.3% vs ~66.5% in the day - but the promise is looser (15 min vs 10 min) and actual delivery time is longer (12.5 vs 9.1 min). Late delivery does NOT explain refunds: refund rate is 3.35% on on-time orders vs 3.01% on orders >5 min late (night: 4.7% on-time vs 2.9% >5 min late). So refunds at night are a demand/product issue (or fraud/quality), not an SLA penalty; do not promise faster delivery to 'fix' refunds.

**Headline:** Night on-time % (15-min promise) = **80.3%**

| band | orders | on_time_pct | avg_delivered_minutes | promised_minutes | refund_rate_pct |
| --- | --- | --- | --- | --- | --- |
| Night 00-04 | 29343 | 80.30 | 12.50 | 15.00 | 4.62 |
| Morning 06-12 | 30545 | 66.50 | 9.10 | 10.00 | 3.00 |
| Afternoon 12-16 | 30504 | 67.30 | 9.10 | 10.00 | 3.10 |
| Evening 16-20 | 43957 | 66.40 | 9.10 | 10.00 | 2.97 |
| Late 20-24 | 39377 | 66.30 | 9.10 | 10.00 | 2.93 |

```sql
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
ORDER BY b.band_order
```


## Q8. How much discount and promo spend goes into night orders?

**Answer.** Night discounting is modest and entirely NIGHT15: 18.1% of night orders use it, average Rs 60 off, Rs 3.18 L total = 2.28% of night GMV (slightly above day's 2.04%). It does not lift AOV (NIGHT15 orders: Rs 472 vs Rs 476 without). Discount is not the reason night loses money - free delivery (Rs 25/order) and low density are.

**Headline:** Night discount spend / % of night GMV = **Rs 3.18 L / 2.28%**

| is_night | orders | discounted_orders | pct_orders_discounted | avg_discount_when_used | discount_spend_lakh | discount_pct_of_gmv | pct_discount_from_NIGHT15 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| False | 144383 | 25,832.00 | 17.90 | 65.54 | 16.93 | 2.04 | 0.00 |
| True | 29343 | 5,317.00 | 18.10 | 59.82 | 3.18 | 2.28 | 100.00 |

```sql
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
GROUP BY 1
```


## Q9. Do night users come back? Repeat rate and frequency of night users versus day-only users (since launch).

**Answer.** Night users are the most engaged customers: 8,968 customers placed a night order; they average 6.71 orders in 8 weeks vs 3.97 for day-only users, 98% repeat vs 80%, and 94.5% order again in a later week. But a night order is not what makes them valuable: they already ordered more in the 2 months before launch (+0.055 orders vs others, see Halo analysis). Retention is a reason to KEEP a night offer, not to subsidise it at -Rs 24/order.

**Headline:** Night-user repeat rate vs day-only = **98.0% vs 80.1%**

| segment | customers | avg_orders_in_8_weeks | avg_orders_per_week | repeat_rate_pct | avg_night_orders | avg_night_orders_per_night_user | avg_active_days | avg_gmv_8w |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| day-only users | 28612 | 3.97 | 0.50 | 80.10 | 0.00 |  | 3.80 | 2,284.00 |
| night users | 8968 | 6.71 | 0.84 | 98.00 | 3.27 | 3.27 | 6.30 | 3,531.00 |

```sql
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
ORDER BY 1
```


## Q10. Experiment: did free delivery increase night conversion (trial) and night-order frequency? (ITT, 42,000 assigned customers, 8 weeks)

**Answer.** Trial barely moved: 21.53% of free-delivery customers placed >=1 night order vs 21.18% control (+0.35pp, 95% CI -0.43 to +1.14pp, p=0.38; relative +1.7%). Frequency did move: 0.747 vs 0.650 night orders per assigned customer (+0.0966, CI +0.067 to +0.126, p<0.0001, +14.9%). So free delivery acted on how often existing night buyers order, mostly in weeks 1-3; it did not create meaningful new night buyers.

**Headline:** Night trial conversion lift (ITT) = **+0.35pp (p=0.38, n.s.)**

| experiment_group | customers | customers_with_a_night_order | night_conversion_pct | night_orders_per_customer | night_orders_per_customer_per_week | night_orders_per_night_customer | night_active_weeks_per_customer | night_gmv_per_customer | night_cm_per_customer |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| control | 20902 | 4,426.00 | 21.18 | 0.65 | 0.08 | 3.07 | 0.55 | 308.51 | -7.26 |
| free_delivery | 21098 | 4,542.00 | 21.53 | 0.75 | 0.09 | 3.47 | 0.61 | 355.09 | -26.69 |

```sql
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
ORDER BY 1
```


## Q11. Experiment: did free delivery change AOV and contribution margin? (night orders + customer-level totals)

**Answer.** No AOV effect: Rs 475.54 vs Rs 474.54 (+Rs 0.99, CI -4.21 to +6.19, p=0.71). It destroyed margin: CM per night order fell from -Rs 11.17 to -Rs 35.74 (-Rs 24.57, CI -26.15 to -22.99, cluster-robust p<1e-200) - Rs 25 of fee given up, only ~Rs 0.43 recovered from slightly larger orders. Per assigned customer: night CM -Rs 19.43 (CI -20.81 to -18.05) and total (night+day) CM -Rs 14.45 (CI -20.58 to -8.31, p<0.001) over 8 weeks. Across 21,098 free-delivery customers that is ~Rs 3.05 L of total CM destroyed over 8 weeks; free-arm night CM was -Rs 5.63 L vs -Rs 1.52 L in control.

**Headline:** Effect on total CM per customer (8 wks) = **-Rs 14.45 (CI -20.58 to -8.31)**

| experiment_group | night_orders | aov | avg_net_gmv | avg_discount | avg_delivery_fee | net_revenue_po | cm_before_store_po | cm_per_order | refund_rate_pct | night_cm_total_lakh | delivery_fee_revenue_lakh |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| control | 13589 | 474.54 | 461.56 | 10.97 | 25.00 | 124.13 | 59.13 | -11.17 | 4.56 | -1.52 | 3.40 |
| free_delivery | 15754 | 475.54 | 462.67 | 10.73 | 0.00 | 99.43 | 34.43 | -35.74 | 4.68 | -5.63 | 0.00 |

```sql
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
ORDER BY 1
```


## Q12. Is the free-delivery effect a novelty? Weekly treatment vs control by experiment week (1 = Sep 28-Oct 4 ... 8 = Nov 16-22).

**Answer.** Yes, it fades to zero. The frequency lift went from +0.029 night orders/customer in week 1 (night orders +37.9%) to +0.000 in week 8 (+0.9%, CI -0.6 to +0.6pp), with a significant downward trend (-0.0034 orders/customer per week, p=5e-14). Trial conversion lift fell from +1.96pp to -0.24pp. The cost did not fade: free-delivery night CM/customer was -Rs 3.2 to -Rs 3.4 every week (vs -Rs 0.6 to -Rs 1.1 control). Steady state is the control level (~1,760 night orders/week in each arm).

**Headline:** Night-order lift, week 1 -> week 8 = **+37.9% -> +0.9% (diff -0.0034/wk, p=5e-14)**

| exp_week | experiment_group | customers | night_active_customers | weekly_conversion_pct | night_orders_per_customer | night_orders | night_cm_per_customer |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | control | 20902 | 1,382.00 | 6.61 | 0.08 | 1,659.00 | -0.59 |
| 1 | free_delivery | 21098 | 1,809.00 | 8.57 | 0.11 | 2,287.00 | -3.43 |
| 2 | control | 20902 | 1,410.00 | 6.75 | 0.08 | 1,649.00 | -0.65 |
| 2 | free_delivery | 21098 | 1,718.00 | 8.14 | 0.10 | 2,117.00 | -3.36 |
| 3 | control | 20902 | 1,481.00 | 7.09 | 0.09 | 1,779.00 | -0.73 |
| 3 | free_delivery | 21098 | 1,618.00 | 7.67 | 0.10 | 2,012.00 | -3.24 |
| 4 | control | 20902 | 1,410.00 | 6.75 | 0.08 | 1,652.00 | -1.12 |
| 4 | free_delivery | 21098 | 1,579.00 | 7.48 | 0.09 | 1,908.00 | -3.41 |
| 5 | control | 20902 | 1,418.00 | 6.78 | 0.08 | 1,675.00 | -1.05 |
| 5 | free_delivery | 21098 | 1,543.00 | 7.31 | 0.09 | 1,863.00 | -3.43 |
| 6 | control | 20902 | 1,440.00 | 6.89 | 0.08 | 1,703.00 | -0.95 |
| 6 | free_delivery | 21098 | 1,591.00 | 7.54 | 0.09 | 1,934.00 | -3.25 |
| 7 | control | 20902 | 1,415.00 | 6.77 | 0.08 | 1,711.00 | -1.13 |
| 7 | free_delivery | 21098 | 1,517.00 | 7.19 | 0.09 | 1,856.00 | -3.36 |
| 8 | control | 20902 | 1,498.00 | 7.17 | 0.08 | 1,761.00 | -1.04 |
| 8 | free_delivery | 21098 | 1,461.00 | 6.92 | 0.08 | 1,777.00 | -3.21 |

```sql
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
ORDER BY 1, 2
```


### Q5 companion: store-level night scorecard (`Q5b`)

| store_id | city | night_orders | nights | orders_per_store_night | cm_before_store_control | breakeven_orders_at_control_fee | night_store_cost_per_order | cm_per_order_control_fee | store_night_cm_control_fee_lakh |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SGUR00 | Gurugram | 1,269.00 | 56 | 22.70 | 55.98 | 41.10 | 101.50 | -45.52 | -0.58 |
| SHYD00 | Hyderabad | 1,260.00 | 56 | 22.50 | 58.95 | 39.00 | 102.22 | -43.28 | -0.55 |
| SHYD02 | Hyderabad | 1,240.00 | 56 | 22.10 | 60.64 | 37.90 | 103.87 | -43.23 | -0.53 |
| SHYD01 | Hyderabad | 1,263.00 | 56 | 22.60 | 59.38 | 38.70 | 101.98 | -42.60 | -0.53 |
| SGUR03 | Gurugram | 1,322.00 | 56 | 23.60 | 56.53 | 40.70 | 97.43 | -40.90 | -0.55 |
| SGUR02 | Gurugram | 1,308.00 | 56 | 23.40 | 59.72 | 38.50 | 98.47 | -38.75 | -0.50 |
| SHYD03 | Hyderabad | 1,298.00 | 56 | 23.20 | 62.56 | 36.80 | 99.23 | -36.67 | -0.46 |
| SGUR01 | Gurugram | 1,340.00 | 56 | 23.90 | 59.46 | 38.70 | 96.12 | -36.66 | -0.50 |
| SMUM00 | Mumbai | 2,169.00 | 56 | 38.70 | 59.92 | 38.40 | 59.38 | 0.54 | 0.01 |
| SMUM01 | Mumbai | 2,248.00 | 56 | 40.10 | 58.05 | 39.60 | 57.30 | 0.75 | 0.02 |
| SMUM03 | Mumbai | 2,245.00 | 56 | 40.10 | 59.27 | 38.80 | 57.37 | 1.90 | 0.04 |
| SMUM02 | Mumbai | 2,311.00 | 56 | 41.30 | 59.05 | 39.00 | 55.73 | 3.32 | 0.07 |
| SBEN00 | Bengaluru | 2,517.00 | 56 | 44.90 | 57.66 | 39.90 | 51.17 | 6.49 | 0.16 |
| SBEN03 | Bengaluru | 2,471.00 | 56 | 44.10 | 58.67 | 39.20 | 52.12 | 6.54 | 0.17 |
| SBEN02 | Bengaluru | 2,494.00 | 56 | 44.50 | 59.49 | 38.70 | 51.64 | 7.84 | 0.19 |
| SBEN01 | Bengaluru | 2,588.00 | 56 | 46.20 | 60.07 | 38.30 | 49.77 | 10.30 | 0.27 |

```sql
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
ORDER BY cm_per_order_control_fee
```


### Q6 companion: cancellations (cancelled orders excluded from GMV/CM) (`Q6b`)

| is_night | attempted_orders | cancelled_orders | cancellation_rate_pct |
| --- | --- | --- | --- |
| True | 30596 | 1,253.00 | 4.10 |
| False | 148067 | 3,684.00 | 2.49 |

```sql
SELECT is_night,
       COUNT(*)                                                               AS attempted_orders,
       SUM((status = 'CANCELLED')::INT)                                       AS cancelled_orders,
       ROUND(100.0 * AVG((status = 'CANCELLED')::INT), 2)                     AS cancellation_rate_pct
FROM orders
WHERE is_post_launch
GROUP BY 1
```


### Q7 companion: refund rate by lateness bucket (`Q7b`)

| lateness | orders | refund_rate_pct | on_time_pct |
| --- | --- | --- | --- |
| on time | 119702 | 3.35 | 100.00 |
| 1-2 min late | 28828 | 3.08 | 0.00 |
| 3-5 min late | 20211 | 3.08 | 0.00 |
| more than 5 min late | 4985 | 3.01 | 0.00 |

```sql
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
ORDER BY 2 DESC
```


### Q8 companion: night promo codes (`Q8b`)

| promo_code | night_orders | pct_of_night_orders | avg_discount | discount_lakh | aov |
| --- | --- | --- | --- | --- | --- |
| NONE | 24026 | 81.90 | 0.00 | 0.00 | 475.68 |
| NIGHT15 | 5317 | 18.10 | 59.82 | 3.18 | 472.33 |

```sql
SELECT promo_code,
       COUNT(*)                                AS night_orders,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_of_night_orders,
       ROUND(AVG(discount), 2)                 AS avg_discount,
       ROUND(SUM(discount) / 1e5, 2)           AS discount_lakh,
       ROUND(AVG(gmv), 2)                      AS aov
FROM delivered
WHERE is_night AND is_post_launch
GROUP BY 1
ORDER BY night_orders DESC
```


### Q9 companion: do night users return in a later week? (`Q9b`)

| night_users | returned_in_later_week | return_rate_pct |
| --- | --- | --- |
| 8968 | 8475 | 94.50 |

```sql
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
FROM fn LEFT JOIN (SELECT DISTINCT customer_id FROM later) l USING (customer_id)
```


### Q11 companion: all-in CM per assigned customer (night + day) (`Q11b`)

| experiment_group | customers | total_cm_per_customer | night_cm_per_customer | day_cm_per_customer | total_orders_per_customer | day_orders_per_customer | night_orders_per_customer |
| --- | --- | --- | --- | --- | --- | --- | --- |
| control | 20902 | 316.41 | -7.26 | 323.68 | 4.07 | 3.42 | 0.65 |
| free_delivery | 21098 | 301.97 | -26.69 | 328.66 | 4.20 | 3.45 | 0.75 |

```sql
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
ORDER BY 1
```


# Extended extra-metrics appendix

| section | metric | value | unit | note |
| --- | --- | --- | --- | --- |
| Unit economics by hour band | CM/order - Night 00-04 | -24.36 | Rs/order | 29,343 orders |
| Unit economics by hour band | CM/order - Morning 06-12 | 95.25 | Rs/order | 30,545 orders |
| Unit economics by hour band | CM/order - Afternoon 12-16 | 96.50 | Rs/order | 30,504 orders |
| Unit economics by hour band | CM/order - Evening 16-20 | 95.24 | Rs/order | 43,957 orders |
| Unit economics by hour band | CM/order - Late 20-24 | 92.95 | Rs/order | 39,377 orders |
| Night by hour | Hour 00:00-01:00 orders | 12,281.00 | orders | AOV Rs 476, CM/order Rs -24.17, on-time 80.9% |
| Night by hour | Hour 01:00-02:00 orders | 8,796.00 | orders | AOV Rs 473, CM/order Rs -24.41, on-time 80.1% |
| Night by hour | Hour 02:00-03:00 orders | 5,303.00 | orders | AOV Rs 475, CM/order Rs -24.32, on-time 79.4% |
| Night by hour | Hour 03:00-04:00 orders | 2,963.00 | orders | AOV Rs 477, CM/order Rs -25.10, on-time 80.0% |
| Night demand by day of week | Mon | 516.80 | orders/night | index 0.986 |
| Night demand by day of week | Tue | 530.00 | orders/night | index 1.011 |
| Night demand by day of week | Wed | 538.50 | orders/night | index 1.028 |
| Night demand by day of week | Thu | 509.50 | orders/night | index 0.972 |
| Night demand by day of week | Fri | 526.20 | orders/night | index 1.004 |
| Night demand by day of week | Sat | 520.80 | orders/night | index 0.994 |
| Night demand by day of week | Sun | 526.10 | orders/night | index 1.004 |
| Night order P&L (per order) | Net revenue | 110.87 | Rs/order | 22% x (net GMV - discount) + delivery fee |
| Night order P&L (per order) | Rider cost | 58.00 | Rs/order | Rs 58 night surcharge 00-04 |
| Night order P&L (per order) | Packaging | 7.00 | Rs/order | Rs 7 per order |
| Night order P&L (per order) | Night store cost | 70.23 | Rs/order | Rs 2,300 / store-night / 32.8 orders |
| Night order P&L (per order) | CM before store cost | 45.87 | Rs/order | 45% of night net revenue |
| Night order P&L (per order) | Contribution margin | -24.36 | Rs/order | -5.1% of GMV |
| Night order P&L (totals, 56 nights) | GMV | 13,940,154.26 | Rs | 1,39,40,154 |
| Night order P&L (totals, 56 nights) | Refunded GMV | -378,998.28 | Rs | 4.62% of night orders |
| Night order P&L (totals, 56 nights) | Net revenue | 3,253,201.95 | Rs |  |
| Night order P&L (totals, 56 nights) | Rider cost | 1,701,894.00 | Rs |  |
| Night order P&L (totals, 56 nights) | Packaging cost | 205,401.00 | Rs |  |
| Night order P&L (totals, 56 nights) | Night store cost | 2,060,800.00 | Rs | 896 store-nights x Rs 2,300 |
| Night order P&L (totals, 56 nights) | Contribution margin | -714,893.05 | Rs |  |
| Day (06-24) totals since launch | Contribution margin | 13,700,000.00 | Rs | 144,383 orders, +Rs 95.03/order |
| Break-even | Store-night break-even orders - blended actual mix | 50.10 | orders/store-night | CM before store Rs 45.87 |
| Break-even | Store-night break-even orders - Rs 25 control fee | 38.90 | orders/store-night | CM before store Rs 59.13 |
| Break-even | Store-night break-even orders - free delivery | 66.80 | orders/store-night | CM before store Rs 34.43 |
| Break-even | Actual orders per store-night (blended) | 32.75 | orders/store-night | 16 stores x 56 nights |
| Break-even | Stores clearing control-fee break-even | 8.00 | of 16 stores | 4 Bengaluru + 4 Mumbai; 0 Gurugram/Hyderabad |
| Refunds | Mean refund as % of base GMV | 60.01 | % | range 20.0-100.0% |
| Refunds | Refund row lag after base order | 6.00 | hours | all refund rows exactly +6h; pre-launch refund rows are 100% night-timestamped |
| Refunds | Refund rows landing in 00:00-04:00 by their own (+6h) timestamp | 29.45 | % | why treating refunds as orders creates phantom night demand |
| Refunds | Pre-launch refund rows timestamped at night | 1,461.00 | rows | out of 4,295 pre-launch refund rows; their base orders were daytime - 100% of 'night' rows before launch |
| Discounts | Night discount spend | 318,000.00 | Rs | NIGHT15 only, 18.1% of night orders |
| Discounts | Day discount spend | 1,693,000.00 | Rs | SAVE15 only, 17.9% of day orders |
| On-time | Night on-time % | 80.30 | % | promise 15 min |
| On-time | Day on-time % (weighted 06-24) | 66.58 | % | promise 10 min |
| On-time | Refund rate - on time | 3.35 | % | late orders are NOT more likely to be refunded |
| On-time | Refund rate - >5 min late | 3.01 | % |  |
| Retention | Night users repeat rate | 98.00 | % | >=2 orders in 8 wks; day-only 80.1% |
| Retention | Night users ordering again in a later week | 94.50 | % | 8,475 of 8,968 |
