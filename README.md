# Zippto Night Owl — are late-night orders making or losing money?

**Short answer: no — and the problem is price and store density, not demand.** In the first 56 nights after launch (28 Sep – 22 Nov 2026), Zippto's night service (00:00–04:00 IST) took **29,343 delivered orders (16.9% of orders, 14.4% of GMV)** and lost **₹24.36 on every order — ₹7.15 lakh of contribution margin**, while daytime earned **+₹136.99 lakh** on 144,383 orders (+₹94.88/order). Before the ₹2,300 per store-night fixed cost, night orders contribute **+₹45.87** each; the loss is the cost of keeping 16 stores open on only 32.8 night orders a night (break-even at the ₹25 fee is **38.9**).

A 42,000-customer randomised test of free night delivery made it worse: frequency rose **+14.9%** but faded from +37.9% in week 1 to **+0.9% (p = 0.99) by week 8**, while contribution margin fell **₹24.57 per order** and **₹14.45 per customer** over 8 weeks. There was **no day halo**.

**Decision: end blanket free night delivery. Restore the ₹25 night fee and keep night service only where stores are dense — Bengaluru and Mumbai. Fix density or pause night in Gurugram and Hyderabad.** On today's order mix that turns −₹7.15 L into **+₹0.98 L** over 56 nights (+₹8.13 L) on 19,043 orders.

---

## Deliverables

| Deliverable | Where |
|---|---|
| **Interactive dashboard** (GitHub Pages, no login) | **https://kumar-ankit369.github.io/zippto-night-owl/** |
| **Full analysis report** (24 pages, PDF) | [report/Zippto_Night_Owl_Report.pdf](report/Zippto_Night_Owl_Report.pdf) · [live via dashboard site](https://kumar-ankit369.github.io/zippto-night-owl/report/Zippto_Night_Owl_Report.pdf) |
| **1-page CFO memo** (PDF) | [report/CFO_Memo_1page.pdf](report/CFO_Memo_1page.pdf) · [live via dashboard site](https://kumar-ankit369.github.io/zippto-night-owl/report/CFO_Memo_1page.pdf) |
| **Report + CFO memo in one PDF** (25 pages — single submission file) | [report/Zippto_Night_Owl_Report_and_CFO_Memo.pdf](report/Zippto_Night_Owl_Report_and_CFO_Memo.pdf) · [live via dashboard site](https://kumar-ankit369.github.io/zippto-night-owl/report/Zippto_Night_Owl_Report_and_CFO_Memo.pdf) |
| **Analysis notebook** (executed, tables + charts, runs on the committed processed tables) | [notebook/zippto_night_owl_analysis.ipynb](notebook/zippto_night_owl_analysis.ipynb) |
| **SQL** — cleaning (M1), unit-economics views (M2), 12 questions + 7 companion queries | [sql/01_clean.sql](sql/01_clean.sql) · [sql/02_unit_economics.sql](sql/02_unit_economics.sql) · [sql/03_twelve_questions.sql](sql/03_twelve_questions.sql) |
| **Answer table** (12 reconstructed questions, each with its query block) | [answers/answers_table.md](answers/answers_table.md) · [answers/answers_table.csv](answers/answers_table.csv) |
| **Extended metrics appendix** | [answers/appendix_metrics.md](answers/appendix_metrics.md) · [.csv](answers/appendix_metrics.csv) |
| Data-quality audit (10 steps, rows before/after, evidence) | [answers/dq_audit.csv](answers/dq_audit.csv) · [.json](answers/dq_audit.json) |
| Experiment readout (machine-readable + CSVs) | [answers/experiment_results.json](answers/experiment_results.json) |
| Forecast & halo outputs | [answers/forecast_daily.csv](answers/forecast_daily.csv) · [forecast_summary.csv](answers/forecast_summary.csv) · [forecast_meta.json](answers/forecast_meta.json) · [halo_analysis.csv](answers/halo_analysis.csv) |
| Pipeline, charts and PDF builders | [pipeline/](pipeline/) · [dashboard/build_static.py](dashboard/build_static.py) |

### What I built, in three lines

1. A cleaned DuckDB warehouse (340,249 raw rows → 316,981 delivered orders, 10,005 refunds netted, 8,661 cancellations kept for cancellation KPIs) with every fix, row count and trap documented.
2. An hour-by-hour and city-by-city contribution-margin model, a 12-question answer table (plus 7 companion queries), and a full readout of the free-delivery experiment including novelty, robustness and power.
3. A login-free interactive dashboard with live filters and a deterministic "ask the data" assistant, a 24-page PDF report, a one-page CFO memo and this reproducible pipeline.

---

## The answer in one table

| Metric (post-launch, 56 nights) | Night 00–04 | Day 04–24 |
|---|---:|---:|
| Delivered orders | 29,343 | 144,383 |
| GMV | ₹1.39 Cr | ₹8.31 Cr |
| AOV | ₹475.08 | ₹575.30 |
| Refund rate | 4.62% | 2.99% |
| Net revenue per order | ₹110.87 | ₹136.69 |
| Rider cost per order | ₹58.00 (₹42 at 04–05, 22–23) | ₹34.81 (₹34 at 06–21, ₹42 at 22–23) |
| Packaging per order | ₹7.00 | ₹7.00 |
| Store cost per order | ₹70.23 (₹2,300 ÷ store-night orders) | ₹0.00 |
| **Contribution margin per order** | **−₹24.36** | **+₹94.88** |
| **Contribution margin, 56 nights** | **−₹7.15 L** | **+₹136.99 L** |
| CM per order before store cost | **+₹45.87** | +₹94.88 |
| On-time vs promise | 80.3% (12.5 min vs 15) | 66.3–67.3% (9.1 min vs 10) |

**How contribution margin is computed (M2)**

```
net GMV        = GMV + matched refunds                  (refunds are −R rows netted onto the delivered base order)
net revenue    = 0.22 × (net GMV − discount) + delivery_fee
CM before store= net revenue − rider_cost − ₹7 packaging
CM             = CM before store − store_cost
store_cost     = ₹2,300 per night-enabled store per night ÷ delivered night orders at that store that night   (₹0 in the day)
rider_cost     = by IST hour: ₹58 at 00–03, ₹42 at 04–05 and 22–23, ₹34 otherwise
```

Store cost covers 16 stores × 56 nights = 896 store-nights (₹20,60,800); the truncated 57th night (23 Nov, 0 delivered orders) is excluded. The night window is 00:00–04:00 IST (04:00–06:00 is closed, zero delivered orders).

---

## The 12 questions are reconstructed — and that is disclosed everywhere

**The brief did not contain the list of 12 questions or an answer key** — neither in the brief text nor in the dataset archive (the archive holds only `orders.csv`, `customers.csv`, `stores.csv`, `riders.csv`, `experiment_assignment.csv`, `cost_sheet.json` and `cost_rider_by_hour.csv`). Rather than guess silently, the twelve questions were **reconstructed** to cover every theme the brief names, and **seven companion queries** were added so that plausible variants of the key questions are answered too. This is stated in the report (§03), the dashboard (Method section), `answers/answers_table.md`, `answers/results.json` (`meta.questions_reconstructed = true`) and the notebook.

| # | Reconstructed question | Headline answer |
|---|---|---|
| Q1 | How big is the night business? | 16.9% of orders, 14.4% of GMV, 14.2% of net revenue; a ₹7.15 L CM loss |
| Q2 | How does a night order differ from daytime orders? | Lower AOV (₹475 vs ₹573–576), no fee cushion, ₹70 store cost, 4.62% refunds, 80.3% on-time vs 15-min promise |
| Q3 | Are night orders contribution-margin positive? | **No: −₹24.36/order**; +₹45.87 before store cost |
| Q4 | Which cities make or lose money at night? | Blended: BLR −₹4.69, MUM −₹12.34, GUR −₹53.49, HYD −₹54.67; at the ₹25 fee: BLR +₹7.57, MUM +₹1.33, GUR −₹40.16, HYD −₹40.42 |
| Q5 | What volume does a store need to break even? | 38.9 orders/store-night at the ₹25 fee (50.1 blended, 66.8 with free delivery) vs 32.8 actual |
| **Q5b** | Which stores clear break-even? | **8 of 16** — all 8 Bengaluru + Mumbai stores; GUR/HYD lose ₹36.66–₹45.52/order even at the fee |
| Q6 | What do refunds cost at night? | 4.62% vs 2.99% day; ₹3.79 L refunded, ₹0.83 L net revenue lost; not explained by lateness (Q7b) |
| **Q6b** | What about cancellations? | 4.10% at night vs 2.49% day (1,253 vs 3,684) |
| Q7 | Is night service on time? | 80.3% within a 15-min promise, 12.5 min average; day 66.3–67.3% within 10 min |
| Q8 | Does discounting drive night orders? | NIGHT15: 18.1% of night orders, 2.28% of night GMV, AOV-neutral (₹472.33 vs ₹475.68); not the cause |
| Q9 | Are night users more valuable? | Yes — 6.71 vs 3.97 orders/8 wks, 98.0% vs 80.1% repeat — but they were already heavier before launch (+0.055 day orders/customer) |
| **Q9b** | Do night users come back? | 8,475 of 8,968 (94.5%) order again in a later week |
| Q10 | Did free delivery raise conversion or frequency? | Trial conversion +0.35 pp (p = 0.38, n.s.); night orders/customer +14.9% (p < 0.0001) |
| Q11 | Did free delivery change AOV or margin? | AOV +₹0.99 (p = 0.71, n.s.); CM −₹24.57/order; total CM −₹14.45/customer (CI −₹20.58 to −₹8.31) |
| **Q11b** | Total CM per assigned customer, night + day | Control ₹316.41 vs free ₹301.97: **−₹14.45** (p < 0.0001) |
| Q12 | Is the lift a novelty? | Yes: weekly difference fades from +0.0290 to 0.000 orders/customer (trend −0.00337/wk, p ≈ 5.4×10⁻¹⁴); cost stays −₹3.2 to −₹3.4/customer/week |

*(Q5b, Q6b, Q7b, Q7c, Q8b, Q9b and Q11b are companion queries; the full answers, numbers and SQL block IDs are in [answers/answers_table.md](answers/answers_table.md).)*

---

## Data quality (M1) — ten steps, three traps that would have flipped the answer

Full audit with rows before/after and evidence: [answers/dq_audit.csv](answers/dq_audit.csv). Cleaning code: [sql/01_clean.sql](sql/01_clean.sql).

| # | Issue | Rows affected | Fix |
|---|---|---:|---|
| 1 | Raw ingest | 340,249 | baseline |
| 2 | Test orders (`is_test`, GMV = ₹1) | 917 | drop → 339,332 |
| 3 | Duplicate `order_id` (app + `legacy_pos` copies 5h30m apart, exact copies, city-spelling copies) | 3,685 | keep one row, prefer `app`; 0 GMV conflicts in duplicate groups → 335,647 |
| 4 | Mixed timezones: `legacy_pos` is UTC naive, `app` is IST naive | 100,118 | add +05:30 to `legacy_pos`; **raw hours put 27,289 delivered orders in 00–03 (incl. 3,413 pre-launch) and made the free arm's zero-fee share look 76.8% instead of 100%** |
| 5 | City spellings (13 variants of 4 cities) | 100,952 | map to Bengaluru, Mumbai, Gurugram, Hyderabad; 0 mismatches vs stores/riders |
| 6 | Refund `-R` rows stored as negative-GMV orders | 10,005 | match to the delivered base order (same customer + store, 20–100% of GMV, mean 60%, always +6h), net −₹33.75 L off GMV; **by their own timestamps 2,946 would have looked like night refunds (1,461 pre-launch, 1,251 at night-closed stores)** → 325,642 base orders left (316,981 delivered, 8,661 cancelled) |
| 7 | Cancelled orders | 8,661 | exclude from GMV/CM, keep for cancellation KPIs |
| 8 | Missingness / negative values | — | no negative GMV or fees after refund netting; delivery minutes/promise present for delivered orders |
| 9 | Truncated 57th night (23 Nov, ends 05:03 IST) | 1 night | exclude: 56 full nights, 896 store-nights, minimum 10 orders per store-night |
| 10 | Derived invariants | — | 0 night orders before launch; 0 orders 04:00–06:00; 100% free-arm zero-fee compliance at night, 0% elsewhere (guarded by assertions in the build) |

**Data that does not exist in the zip (so no analysis claims it):** no items/basket table (food cost and item mix cannot be computed), no marketing or overhead data, no store rent/staff beyond the ₹2,300 per store-night in `cost_sheet.json`, no refund or cancellation reason codes, and no visit/session funnel (the experiment measures conversion among 42,000 existing assigned customers, not app-visit conversion).

---

## Experiment readout (M4) — and could it be wrong?

Design: 42,000 customers randomised at launch into **control (20,902)** and **free night delivery (21,098)**; both arms paid ₹15 outside night hours. Eight weeks, intention-to-treat, full assigned-customer panels. Randomisation holds (SRM χ² = 0.91, p = 0.34; all pre-period covariates |SMD| < 0.05, largest 0.031 — two are nominally significant at p < 0.01 only because n = 42,000 makes tiny differences detectable, and CUPED/OLS-adjusted estimates agree; 100% fee compliance at night).

| Outcome (per assigned customer, 8 weeks) | Control | Free delivery | Difference [95% CI] | p |
|---|---:|---:|---:|---:|
| Night trial conversion | 21.18% | 21.53% | +0.35 pp [−0.43, +1.14] | 0.377 |
| Night orders per customer | 0.650 | 0.747 | +0.0966 [+0.067, +0.126] **(+14.9%)** | <0.0001 |
| Night orders per night-active customer | 3.070 | 3.469 | +0.398 | <0.0001 |
| Night GMV per customer | ₹308.51 | ₹355.09 | +₹46.57 | <0.0001 |
| Day orders per customer (halo) | 3.421 | 3.454 | +0.033 [−0.026, +0.091] | 0.275 |
| Day CM per customer | ₹323.68 | ₹328.66 | +₹4.98 [−₹0.99, +₹10.95] | 0.102 |
| **Total CM per customer (night + day)** | **₹316.41** | **₹301.97** | **−₹14.45 [−₹20.58, −₹8.31]** | **<0.0001** |
| Night CM per order (order level) | −₹11.17 | −₹35.74 | **−₹24.57 [−₹26.15, −₹22.99]** | <0.0001 |
| AOV (order level) | ₹474.54 | ₹475.54 | +₹0.99 [−₹4.21, +₹6.19] | 0.708 |
| Delivery fee (order level) | ₹25.00 | ₹0.00 | −₹25.00 | <0.0001 |

**Novelty:** the weekly frequency difference decays from **+37.9% (W1, p < 0.0001)** to **+0.9% (W8, p = 0.994)** — trend −0.00337 orders/customer/week (p ≈ 5.4×10⁻¹⁴); W1–W2 average +0.0252 vs W7–W8 +0.0030. Free-arm night CM per assigned customer stays at −₹3.2 to −₹3.4 every week while control is −₹0.6 to −₹1.1. **The cost never fades; the lift does.** Free delivery would have needed **+71.7% more orders** to break even before store cost.

**Could the result be wrong?** Six checks are in §04b of the report and §4 of the notebook:

- **It is not a randomisation artefact:** SRM p = 0.34, balance, 100% night fee compliance, permutation test p < 0.0005, CUPED (pre-period orders as covariate) unchanged, pre-active customers only +0.083 (p < 0.0001), OLS with city/tenure/pre-AOV unchanged, AOV winsorised unchanged.
- **It is not driven by inactive customers:** per-active-customer night orders +13.0% (p < 0.0001).
- **It is not a data-cleaning artefact:** on raw uncleaned data (UTC not fixed, no dedupe, refunds as orders) the lift would look like +10.6% instead of +14.9% — cleaning makes the lift larger, not smaller.
- **What is genuinely uncertain:** trial conversion is underpowered (MDE 1.12 pp vs +0.35 pp observed); the 8-week window has no pre-launch night baseline (night launched with the experiment); store cost is an allocation (₹2,300 per store-night) and the trial cannot measure the steady-state demand response to restoring a fee (our stress test assumes a 10% dip for 1–2 weeks); no items, marketing or overhead data.

**Scenarios (56 nights, today's order mix held fixed):**

| Scenario | Night orders | Night CM | CM / order | vs status quo |
|---|---:|---:|---:|---:|
| A · Status quo: free delivery for half, 4 cities | 29,343 | −₹7.15 L | −₹24.36 | — |
| B · Charge ₹25 night fee to everyone, 4 cities | 29,343 | −₹3.21 L | −₹10.94 | +₹3.94 L |
| **C · ₹25 fee + exit Gurugram & Hyderabad at night (recommended)** | **19,043** | **+₹0.98 L** | **+₹5.15** | **+₹8.13 L** |
| D · Gurugram & Hyderabad night only | 10,300 | −₹5.57 L | −₹54.07 | +₹1.58 L |

C vs B: saves ₹10.30 L of store cost, forgoes ₹6.11 L of contribution (net +₹4.19 L). If the store-night cost is *not* avoidable, exiting GUR/HYD at night saves nothing — run it as a four-week pilot. Steady-state sensitivity at control ordering rates: fee only, 4 cities, 27,305 orders → −₹4.46 L; fee + BLR/Mumbai, 17,678 orders → +₹0.11 L (thin, hence monitor weekly). **Main risk:** a short demand dip when the fee returns (~5–10% for 1–2 weeks); a 10% dip with fixed store cost still ends at −₹4.99 L vs −₹7.15 L today.

---

## Dashboard and "ask the data"

Live: **https://kumar-ankit369.github.io/zippto-night-owl/** (static HTML/JS, no login, also works from `docs/index.html`).

- **Filters:** city, hour band, week, experiment group — every KPI and chart recomputes live from the 178,663 post-launch order rows bundled as typed arrays.
- **KPIs:** orders, GMV, AOV, contribution margin per order and total, repeat rate, on-time %, plus refunds and cancellations; drill-downs by hour band, city × experiment arm, weekly trend, and the 16-store scorecard.
- **Sections:** Overview, Unit economics, Experiment (outcomes, novelty, robustness, scenarios), Stores, Forecast & halo, Ask the data, Method.
- **Ask the data** is a deterministic, offline intent router (`docs/js/ask.js`, ~30 answer builders): no API key, no network call. It always answers over the full cleaned dataset, independent of the dashboard filters. Try: *"Are night orders profitable?"*, *"Why are night orders losing money?"*, *"What did free delivery do to margin?"*, *"Could the experiment result be wrong?"*, *"Which stores clear break-even?"*, *"Do night users order more during the day?"*, *"What is the 4-week night forecast?"*, *"How was contribution margin computed?"* — or name a city or store ID (e.g. `SMUM03`, `SBEN01`).

---

## Bonus analyses

**Day halo — do night users spend more during the day too?** Night users look like the best customers (6.71 orders in 8 weeks vs 3.97; repeat 98.0% vs 80.1%), but they were **already heavier before night existed**: in the 8 pre-launch weeks future night users placed **+0.055 more day orders per customer** than everyone else. Once selection is removed the halo disappears: raw difference-in-differences **−0.053** (95% CI −0.154 to +0.048, p = 0.30), matched DiD **−0.033**, customer-fixed-effects −0.006/week (p = 0.25), and the randomised experiment shows day orders **+0.033** (p = 0.28) and day CM **+₹4.98** (p = 0.10). **Night demand is additive, not a gateway to extra daytime spend.**

**Four-week night-demand forecast (23 Nov – 20 Dec 2026).** Under the current (free-delivery) regime, 20,000 simulated paths from a damped-trend + day-of-week model (level 510.0 orders/night from the last 4 weeks, slope −0.879%/week, damping 0.8) give **13,994 night orders over 28 nights** — 95% interval 13,441–14,564, 80% interval 13,632–14,363; weekly 3,517 → 3,483; by city: Bengaluru 4,727, Mumbai 4,376, Gurugram 2,505, Hyderabad 2,385. Holdout backtest: **MAPE 3.29%** vs 3.47% seasonal-naive and 3.48% flat mean; bias −6.37 orders/night; 95% daily coverage 100%. Caveats: assumes the current fee regime and 16 stores, excludes holidays, and does not include the demand dip from the recommended fee switch (a 5?10% dip for the first 1?2 weeks would take ~175?700 orders off the 4-week total).

---

## AI judgment (M7) — where AI helped, how it was checked, and where it was wrong

- **Where AI helped (breadth and speed):** drafting the cleaning SQL and timezone fixes, writing the estimator battery (Welch tests, CUPED, TWFE, permutation, power), building the static dashboard and its offline Q&A router, the chart pack, and first drafts of the report and memo. AI was fastest at breadth and at keeping the whole project internally consistent.
- **How outputs were checked:** one source of truth (`answers/results.json`, `answers/experiment_results.json`); the report, memo, notebook and dashboard all reconcile to it; independent recomputation of every headline number from `delivered.parquet` (the notebook ends with six live `PASS` checks; the dashboard's live JS aggregation reconciles to 173,726 delivered orders, GMV ₹9.70 Cr, CM/order +₹74.74, night CM/order −₹24.36); invariants asserted in the warehouse build (0 night orders before launch, 0 orders 04–06, 100% fee compliance at night); SQL queries re-run independently in DuckDB and alternative estimators tried (CUPED, OLS, winsorised AOV, permutation, raw-vs-clean data); the store scorecard cross-checked against the SQL block.
- **One place the AI was wrong (the honest case):** an early store scorecard pooled **all** night orders (control + free delivery) and credited every order with a ₹25 fee before subtracting store cost. It reported **7 of 16 stores profitable**, with **SMUM03 at −₹0.94/order** and Mumbai looking fragile. That was wrong: half of pooled night orders existed only because those customers were randomised to ₹0 delivery, so the calculation charged a fee the experiment itself shows destroys demand and margin, and used those orders to dilute the ₹2,300 store-night cost. The fix (Q5b in `sql/03_twelve_questions.sql`) benchmarks each store on the **control-arm** CM before store cost and divides ₹2,300 by **total** orders at that store-night: **8 of 16 stores clear break-even**, **SMUM03 becomes +₹1.90/order** and **SMUM00 +₹0.54**. The city conclusion (keep Bengaluru + Mumbai, fix or pause Gurugram + Hyderabad) was unchanged, but the count and the store ranking were wrong. The flawed "all orders pay ₹25" variant differs (SBEN01 +₹10.91, SMUM03 −₹0.94, 7/16) and is **not** used anywhere in the deliverables. It is documented in §07 of the report and in the dashboard's Experiment section.
- **Two smaller AI mistakes caught by the same checks:** (1) an event-study week-1 lift computed on active customers only (0.0664) instead of the full assigned-customer panel (0.0290); (2) DuckDB `read_csv_auto` silently parsing mixed timestamps as TIMESTAMPTZ, which broke the string-based +05:30 timezone fix — fixed by ingesting timestamps as VARCHAR, now guarded by the "0 night orders before launch" assertion.

**Lesson:** AI was reliable for arithmetic and breadth, and unreliable on **definitions** — who pays a fee, who belongs in a denominator, which customers a counterfactual applies to. Those framing mistakes produce plausible, polished, wrong tables; the fix is to write the definition down first, compute every headline number two independent ways, and treat every AI-produced table as a claim to reconcile before it goes in a report.

---

## Repository map and reproduction

```
sql/                01_clean.sql, 02_unit_economics.sql, 03_twelve_questions.sql
pipeline/           build_warehouse.py, run_experiment.py, run_analysis.py, make_charts.py,
                    report_common.py, report_sections_a|b|c.py, make_report.py, make_memo.py, make_notebook.py
dashboard/          build_static.py  (builds docs/data/orders_bundle.js from the warehouse + answers/)
docs/               index.html, styles.css, js/{core,economics,experiment,bonus,ask,init}.js,
                    data/orders_bundle.js, report/{Zippto_Night_Owl_Report.pdf, CFO_Memo_1page.pdf}
notebook/           zippto_night_owl_analysis.ipynb  (executed)
answers/            results.json, experiment_results.json, dq_audit.*, answers_table.*, appendix_metrics.*,
                    forecast_*, halo_analysis.csv, experiment_*.csv
report/             Zippto_Night_Owl_Report.pdf, CFO_Memo_1page.pdf, charts/*.png
data/processed/     delivered.parquet, orders.parquet   (committed; the 112 MB DuckDB and raw CSVs are not)
```

**What is committed vs not:** the raw zip/CSVs (≈40 MB CSV, 88 MB zip), the local DuckDB warehouse (`data/processed/zippto.duckdb`, 112 MB — over GitHub's file limit) and exploratory scripts are **not** committed. The two processed parquet tables (27 MB) and the dashboard data bundle (7.5 MB) are committed so the notebook and dashboard work without the raw data.

**Reproduce everything from raw data** (Python 3.11+; packages in [requirements.txt](requirements.txt)):

```bash
# 0. Raw data: download and unzip into data/ (creates data/orders.csv, customers.csv, stores.csv,
#    riders.csv, experiment_assignment.csv, cost_sheet.json, cost_rider_by_hour.csv)
#    https://github.com/neeraj0786/aiopen-r2-datasets/releases/download/v1/zippto_night_owl_v1.zip

python pipeline/build_warehouse.py        # DuckDB warehouse + answers/dq_audit.* + dq_facts.json
python pipeline/run_experiment.py         # answers/experiment_results.json + experiment_*.csv
python pipeline/run_analysis.py           # answers/results.json, answers_table.*, appendix_metrics.*, forecast, halo
python dashboard/build_static.py          # docs/data/orders_bundle.js
python pipeline/make_charts.py            # report/charts/*.png (7 figures)
python pipeline/make_report.py            # report/Zippto_Night_Owl_Report.pdf (24 pages)
python pipeline/make_memo.py              # report/CFO_Memo_1page.pdf (1 page, enforced)
python pipeline/make_submission_pack.py   # report/Zippto_Night_Owl_Report_and_CFO_Memo.pdf (25 pages: report + memo)
jupyter nbconvert --to notebook --execute --inplace notebook/zippto_night_owl_analysis.ipynb
```

The notebook runs standalone on the committed `data/processed/*.parquet` and `answers/*` — no raw zip required. `pipeline/make_notebook.py` regenerates the unexecuted notebook; `pipeline/make_charts.py` needs `reportlab`/`matplotlib`. To view the static dashboard locally, serve `docs/` (e.g. `python -m http.server 8765 --directory docs`) and open `http://localhost:8765/index.html`.

---

## Walkthrough notes — three questions to expect

**1. One cleaning decision I made and why.** The most consequential is **not trusting refund rows as orders**. `REFUNDED` orders appear as separate `-R` rows with negative GMV and their own timestamps (always +6h after the base order). Treated naively, they would have created 10,005 phantom "orders", and 2,946 of them would have landed in the night window by their own timestamp — 1,461 before launch and 1,251 at stores with no night service. I matched each refund to its delivered base order (same customer and store, 20–100% of base GMV, mean 60%) and netted it into `net_gmv` and `is_refunded`, removing the `-R` row as an order. That keeps refunds in the refund rate and out of order counts and store-cost allocation. The second is adding **+05:30 to `legacy_pos` timestamps before any hour logic**: raw hours would have overstated night delivered orders (27,289 vs 29,343 true — a different composition, with 3,413 pre-launch orders misclassified) and would have made the experiment look non-compliant (zero-fee share 76.8% vs 100%). Both fixes are guarded by invariants (no night orders before launch, zero orders 04–06, 100% night compliance in the free arm).

**2. How contribution margin is computed.** Night CM = `0.22 × (GMV + refunds − discount) + delivery fee − rider cost − ₹7 packaging − store cost`, grouped by IST hour. Store cost is ₹2,300 per night-enabled store per night divided by that store-night's delivered night orders (zero in the day). Rider cost comes from `cost_rider_by_hour.csv` by IST hour (₹58 at 00–03, ₹42 at 04–05 and 22–23, ₹34 otherwise). At network level this gives −₹24.36 per night order: net revenue ₹110.87 − rider ₹58 − packaging ₹7 − store ₹70.23. Before store cost, +₹45.87. The same build-up is computed from scratch in the notebook (`per_order`, reconciling to `answers/results.json`) and the dashboard. Key judgement calls are documented: store cost allocation (16 stores × 56 nights = 896 store-nights, ₹2,300 per store-night, minimum 10 orders per store-night), night window 00–04 (04–06 closed, 20–24 counted as day), and refunds netted at the base order.

**3. Could the experiment result be wrong?** The direction and the margin loss are robust (see §04b and the checks above): randomisation holds, compliance is 100%, the loss is mechanical (₹25 fee handed back on 15,754 orders), and alternative estimators (CUPED, OLS, permutation, pre-active customers, winsorised AOV) agree. What could change the *number*, not the decision: (a) **trial conversion is underpowered** — MDE 1.12 pp vs +0.35 pp observed, so a small conversion effect cannot be ruled out; (b) **novelty** means the 8-week average understates the steady-state lift (weeks 7–8 average +0.0030 orders/customer vs +0.0252 in weeks 1–2); (c) **no pre-launch night baseline** — night launched with the experiment, so we compare arms, not before/after; (d) **demand response to restoring the fee** is not measured — our scenario C holds orders fixed and the memo stress-tests a 10% dip; (e) **store cost is an allocation** (₹2,300/store-night), so exiting GUR/HYD only pays if that cost is actually avoidable; (f) **raw, uncleaned data would have shown a smaller lift** (+10.6% vs +14.9%), so cleaning does not manufacture the effect.

---

## Limitations

- 8-week post-launch window; no pre-launch night demand, so no pre/post night baseline (the experiment is the clean comparison; observational night-vs-day cuts are selection-prone).
- Trial conversion underpowered (MDE 1.12 pp); the experiment covers 42,000 existing assigned customers, not new users or app visits.
- Store cost is an allocation (₹2,300 per store-night from `cost_sheet.json`), not a store P&L: no rent, staff, utilities, items/food cost, marketing or overhead data.
- No refund or cancellation reason codes, no rider quality data: the higher night refund (4.62% vs 2.99%) and cancellation (4.10% vs 2.49%) rates are quantified but not causally explained; lateness does not explain them (Q7b).
- Forecast assumes the current fee regime, 16 stores and no holidays; a fee switch would lower the first 1–2 weeks.
- The 12 questions are reconstructed because the brief supplied no list or answer key; seven companion queries cover plausible variants.

---

*Prepared by Ankit Kumar · 21 December 2026 · Data: Zippto Night Owl dataset (56 nights, 28 Sep – 22 Nov 2026) · Dashboard: https://kumar-ankit369.github.io/zippto-night-owl/ · Repo: https://github.com/kumar-ankit369/zippto-night-owl*
