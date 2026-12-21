# Extra-metrics appendix (beyond the 12 questions)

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
