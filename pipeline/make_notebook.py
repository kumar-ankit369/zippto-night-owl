"""Generate the executed-ready analysis notebook (run nbconvert afterwards to embed outputs)."""
from __future__ import annotations

import os

import nbformat as nbf

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "notebook", "zippto_night_owl_analysis.ipynb")

cells: list[tuple[str, str]] = []
md = lambda s: cells.append(("md", s.strip("\n")))  # noqa: E731
code = lambda s: cells.append(("code", s.strip("\n")))  # noqa: E731

# ------------------------------------------------------------------ 0. title
md(r"""
# Zippto Night Owl — are late-night orders making or losing money?

**Analysis notebook · Ankit Kumar · 21 December 2026**

This notebook is the reproducible walkthrough behind the 24-page report and the 1-page CFO memo. It runs entirely on the committed processed tables (`data/processed/delivered.parquet`, `orders.parquet`), the charts in `report/charts/` and the validated answer files (`answers/results.json`, `answers/experiment_results.json`). No raw-data zip, network access or login is needed.

**Sections**

1. Data quality — ten cleaning steps and the three traps that would have flipped the answer
2. Unit economics — contribution margin per order, night vs day
3. The 12 questions — reconstructed explicitly (no question list or answer key was supplied)
4. Experiment readout — free delivery vs control, 42,000 customers, 8 weeks
5. Recommendation and scenarios
6. Bonus analyses — day halo and the 4-week night-demand forecast
7. AI judgment, limitations and where everything lives

> **Definitions in one line.** Night = delivered 00:00–04:00 IST. Net revenue = `0.22 × (net GMV − discount) + delivery fee`, where `net GMV = GMV + matched refunds`. Contribution margin (CM) = net revenue − rider cost (by IST hour: ₹58 at 00–03, ₹42 at 04–05 and 22–23, ₹34 otherwise) − ₹7 packaging − store cost (₹2,300 per night-enabled store per night ÷ that store-night's delivered night orders; zero in the day).
""")

# ------------------------------------------------------------------ setup
code(r"""
import json
import os

import duckdb
import pandas as pd
from IPython.display import Image, display

ROOT = os.path.abspath("..") if os.path.basename(os.getcwd()).lower() == "notebook" else os.getcwd()
ANS = os.path.join(ROOT, "answers")
PROC = os.path.join(ROOT, "data", "processed")
CHARTS = os.path.join(ROOT, "report", "charts")

pd.set_option("display.max_colwidth", 90)
pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 30)

R = json.load(open(os.path.join(ANS, "results.json"), encoding="utf-8"))
E = json.load(open(os.path.join(ANS, "experiment_results.json"), encoding="utf-8"))

# In-memory DuckDB over the committed parquet tables (identical schema to data/processed/zippto.duckdb)
con = duckdb.connect()
con.execute(f"CREATE VIEW delivered AS SELECT * FROM read_parquet('{PROC}/delivered.parquet')")
con.execute(f"CREATE VIEW orders AS SELECT * FROM read_parquet('{PROC}/orders.parquet')")
con.execute("CREATE TABLE dim_band (hour_from INT, hour_to INT, band VARCHAR, band_order INT)")
con.executemany(
    "INSERT INTO dim_band VALUES (?,?,?,?)",
    [(0, 3, "Night 00-04", 1), (4, 5, "Closed 04-06", 2), (6, 11, "Morning 06-12", 3),
     (12, 15, "Afternoon 12-16", 4), (16, 19, "Evening 16-20", 5), (20, 23, "Late 20-24", 6)],
)


def q(sql: str) -> pd.DataFrame:
    # Run SQL against the in-memory warehouse and return a DataFrame
    return con.execute(sql).df()


def chart(name: str, width: int = 820) -> None:
    display(Image(filename=os.path.join(CHARTS, name), width=width))


n_post = q("SELECT COUNT(*) AS n FROM delivered WHERE is_post_launch").iloc[0, 0]
n_night = q("SELECT COUNT(*) AS n FROM delivered WHERE is_post_launch AND is_night").iloc[0, 0]
first, last = q("SELECT MIN(ts_ist) AS first, MAX(ts_ist) AS last FROM delivered WHERE is_post_launch").iloc[0]
print(f"Post-launch delivered orders : {n_post:,}  ({n_night:,} night, {n_night / n_post:.1%})")
print(f"Delivered-order window (IST) : {first:%d %b %Y %H:%M} to {last:%d %b %Y %H:%M}")
print(f"Answer files: launch {R['meta']['launch']} | {R['meta']['nights']} nights | 12 questions reconstructed = {R['meta']['questions_reconstructed']}")
""")

# ------------------------------------------------------------------ 1. DQ
md(r"""
## 1 · Data quality (M1)

`sql/01_clean.sql` turns **340,249 raw rows into 316,981 delivered orders**. Every step, with rows before/after, is in `answers/dq_audit.csv`. The three traps below are the ones that would have changed the answer if left in:

| Trap | Rows | What it would have done | Fix |
|---|---:|---|---|
| **Mixed timezones** | 100,118 `legacy_pos` rows | Raw timestamps put **27,289 delivered orders in 00–03**, including **3,413 before launch**, and made the free-delivery arm's zero-fee share look like **76.8%** instead of 100% | Add +05:30 to UTC `legacy_pos` timestamps; `app` rows are already IST |
| **Refund rows stored as negative-GMV orders** | 10,005 `-R` rows | By their own timestamp (+6h after the order) **2,946 look like night refunds** — 1,461 pre-launch, 1,251 at stores with no night service | Match each refund to its delivered base order; net **₹33.75 L** off GMV; never treat refunds as orders |
| **Test orders** | 917 rows | `is_test = true` rows with GMV = ₹1 inflate counts and destroy averages | Drop before anything else |
| Duplicate `order_id` | 3,685 | Double-counts orders (app + legacy_pos copies 5h30m apart, exact copies, city-spelling copies) | Deduplicate on `order_id`, preferring the `app` row; 0 GMV conflicts inside duplicate groups |
| City spellings | 100,952 | 13 variants of 4 cities break every city cut | Map to Bengaluru, Mumbai, Gurugram, Hyderabad; 0 mismatches vs stores and riders |
| Cancelled orders | 8,661 | No revenue, no cost, but they belong in cancellation KPI denominators | Excluded from GMV/CM; kept for cancellation rates |
| Truncated 57th night | 1 night | Raw file ends 05:03 IST on 23 Nov with 0 delivered orders | Excluded: 56 full store-nights (16 stores × 56 nights = 896) |

Cancelled orders are not in `delivered`; for them the notebook uses the validated aggregates in `answers/results.json`.
""")

code(r"""
audit = pd.read_csv(os.path.join(ANS, "dq_audit.csv"))
display(audit[["step", "issue", "rows_before", "rows_affected", "rows_after", "fix"]])

c = R["cleaning"]
nv = c["naive"]
print("Cleaning funnel")
print(f"  raw rows ................ {c['raw_rows']:,}")
print(f"  test rows dropped ....... {c['test_rows']:,}")
print(f"  duplicates removed ...... {c['dedup_removed']:,}")
print(f"  legacy_pos -> IST (+5:30) {c['utc_rows']:,}")
print(f"  city spellings fixed .... {c['noncanon']:,}")
print(f"  refund rows netted ...... {c['refund_rows']:,}  (total {c['refund_amt_total']:,.0f})")
print(f"  delivered / refunded / cancelled ... {c['delivered_n']:,} / {c['refunded_delivered']:,} / {c['cancelled_n']:,}")
print(f"  store-nights ............ {c['store_nights']:,}  (store cost {c['store_cost_total']:,.0f})")
print(f"  min orders per store-night ... {c['min_store_night']}")
print()
print("Trap checks")
print(f"  raw timestamps alone -> {nv['naive_night_delivered']:,} 'night' delivered orders (true: {n_night:,}), incl. {nv['prelaunch_misclassified']:,.0f} pre-launch")
free_night_zero = [m for m in E["manipulation_check"] if m["experiment_group"] == "free_delivery" and m["is_night"]][0]["zero_fee_share"]
print(f"  free arm zero-fee share from raw timestamps: {nv['naive_free_zero_share']:.1%} (true: {free_night_zero:.0%})")
print(f"  phantom night refunds by own timestamp: {c['phantom_night_refunds']} = {c['phantom_prelaunch']} pre-launch + {c['phantom_closed_store']} at night-closed stores")
""")

# ------------------------------------------------------------------ 2. unit economics
md(r"""
## 2 · Unit economics (M2)

A night order sells for ₹475.08 on average, refunds ₹0.24 per order less than daytime, earns ₹110.87 of net revenue, then pays a ₹58 rider surcharge, ₹7 packaging and ₹70.23 of store cost. **It loses ₹24.36.** Before the fixed store cost it contributes **+₹45.87** — the product is viable; the fee giveaway and the store footprint are not.

The break-even volume at a ₹25 fee is **38.9 orders per store-night**; the network actually runs at **32.8** (29,343 ÷ 896 store-nights). Store cost is the swing line: −₹70.23 per order at night vs ₹0 in the day.
""")

code(r"""
pnl = q('''
SELECT CASE WHEN is_night THEN 'Night 00-04' ELSE 'Day 04-24' END AS segment,
       COUNT(*)              AS orders,
       SUM(gmv)              AS gmv,
       SUM(refund_amt)       AS refunds,
       SUM(discount)         AS discount,
       SUM(delivery_fee)     AS delivery_fee,
       SUM(net_revenue)      AS net_revenue,
       SUM(rider_cost)       AS rider_cost,
       SUM(packaging_cost)   AS packaging_cost,
       SUM(store_cost)       AS store_cost,
       SUM(cm_before_store)  AS cm_before_store,
       SUM(cm)               AS cm
FROM delivered
WHERE is_post_launch
GROUP BY 1
ORDER BY 1 DESC
''')
idx = pnl.set_index("segment")
per_order = idx.drop(columns="orders").div(idx["orders"], axis=0).round(2)
per_order.insert(0, "orders", idx["orders"])
tot = pnl.drop(columns=["segment", "orders"]).sum().div(pnl["orders"].sum()).round(2)
tot["orders"] = pnl["orders"].sum()
per_order.loc["Total"] = tot

print("56-night totals (Rs)")
display(pnl.assign(gmv_lakh=(pnl["gmv"] / 1e5).round(2), refunds_lakh=(pnl["refunds"] / 1e5).round(2),
                   cm_lakh=(pnl["cm"] / 1e5).round(2))[["segment", "orders", "gmv_lakh", "refunds_lakh", "store_cost", "cm_lakh"]])

print("Per-order build-up (Rs)")
display(per_order[["orders", "gmv", "refunds", "discount", "delivery_fee", "net_revenue", "rider_cost",
                   "packaging_cost", "store_cost", "cm_before_store", "cm"]].T)

# reconcile against the validated answer file
assert abs(per_order.loc["Night 00-04", "cm"] - R["pnl"]["night"]["cm"] / R["pnl"]["night"]["orders"]) < 0.01
assert abs(per_order.loc["Day 04-24", "cm"] - R["pnl"]["day"]["cm"] / R["pnl"]["day"]["orders"]) < 0.01
print("Reconciled with answers/results.json: night CM/order", per_order.loc["Night 00-04", "cm"], "| day CM/order", per_order.loc["Day 04-24", "cm"])
""")

code(r"""
# Hour-band contribution margin, directly from the 316,981-row delivered table
band = q('''
SELECT b.band_order, b.band,
       COUNT(*)                                   AS orders,
       ROUND(AVG(d.gmv), 2)                       AS aov,
       ROUND(AVG(d.delivery_fee), 2)              AS fee,
       ROUND(AVG(d.store_cost), 2)                AS store_cost_po,
       ROUND(AVG(d.cm_before_store), 2)           AS cm_before_store_po,
       ROUND(AVG(d.cm), 2)                        AS cm_po,
       ROUND(SUM(d.cm) / 1e5, 2)                  AS cm_total_lakh,
       ROUND(AVG(d.on_time) * 100, 1)             AS on_time_pct
FROM delivered d
JOIN dim_band b ON d.hour_ist BETWEEN b.hour_from AND b.hour_to
WHERE d.is_post_launch
GROUP BY 1, 2
ORDER BY 1
''')
display(band)
""")

code(r"""
chart("chart_pnl_waterfall.png", 800)
""")

code(r"""
chart("chart_cm_by_hour.png", 860)
""")

# ------------------------------------------------------------------ 3. 12 questions
md(r"""
## 3 · The 12 questions (reconstructed — disclosed)

**The brief did not include the list of twelve questions or an answer key** (neither in the brief text nor in the dataset archive). Rather than guess silently, the twelve questions were **reconstructed** to cover every theme the brief names — size, unit economics, city, break-even, refunds, SLA, discounts, retention, experiment conversion, experiment margin and novelty — and **seven companion queries** (Q5b, Q6b, Q7b, Q7c, Q8b, Q9b, Q11b) were added so that plausible variants of the key questions are answered too. This is disclosed in the report, README, dashboard and `answers/answers_table.md`; the SQL for every block is in `sql/03_twelve_questions.sql`.

| # | Theme | Companion queries |
|---|---|---|
| Q1 | Size of the night occasion | — |
| Q2 | Night order vs daytime bands | — |
| Q3 | Night vs day unit economics | — |
| Q4 | City economics | — |
| Q5 | Break-even orders per store-night | **Q5b** store scorecard (control-fee benchmark) |
| Q6 | Refunds | **Q6b** cancellations |
| Q7 | On-time performance | **Q7b** lateness vs refunds, **Q7c** city SLA |
| Q8 | Discounts (NIGHT15) | **Q8b** NIGHT15 AOV effect |
| Q9 | Night users vs day-only users | **Q9b** return rate |
| Q10 | Experiment: conversion and frequency | — |
| Q11 | Experiment: AOV and margin | **Q11b** total CM per assigned customer |
| Q12 | Novelty: is the lift fading? | — |
""")

code(r"""
rows = []
for i in range(1, 13):
    a = R["answers"][f"Q{i}"]
    rows.append({"Q": f"Q{i}", "Reconstructed question": a["question"], "Answer (cleaned data)": a["answer"],
                 "Headline metric": a["headline_metric"], "Value": a["headline_value"]})
qa = pd.DataFrame(rows)
for r in rows:
    print(f"{r['Q']}  {r['Reconstructed question']}")
    print(f"    -> {r['Answer (cleaned data)']}")
    print(f"    [{r['Headline metric']}: {r['Value']}]\n")
""")

code(r"""
# Q4 — night economics by city (from the warehouse and from the validated answer file)
city_live = q('''
SELECT city, COUNT(*) AS night_orders, ROUND(AVG(gmv), 2) AS aov,
       ROUND(AVG(cm_before_store), 2) AS cm_before_store_po,
       ROUND(AVG(cm), 2) AS cm_per_order_blended,
       ROUND(SUM(cm) / 1e5, 2) AS total_night_cm_lakh
FROM delivered
WHERE is_post_launch AND is_night
GROUP BY 1
ORDER BY night_orders DESC
''')
display(city_live)

q4 = pd.DataFrame(R["sql"]["Q4"])
display(q4[["city", "night_orders", "aov", "cm_per_order_blended", "cm_per_order_control",
            "cm_per_order_free_delivery", "total_night_cm_lakh"]].sort_values("night_orders", ascending=False))
""")

code(r"""
# Q5b — store scorecard at the Rs 25 fee, control-arm benchmark (the authoritative definition)
q5b = pd.DataFrame(R["sql"]["Q5b"]).sort_values("cm_per_order_control_fee", ascending=False)
q5b["positive"] = q5b["cm_per_order_control_fee"] > 0
display(q5b[["store_id", "city", "night_orders", "orders_per_store_night", "cm_before_store_control",
             "breakeven_orders_at_control_fee", "night_store_cost_per_order", "cm_per_order_control_fee",
             "store_night_cm_control_fee_lakh"]].round(2))
print(f"Stores clearing break-even at the Rs 25 fee: {int(q5b['positive'].sum())} of {len(q5b)}")
print("Positive stores:", ", ".join(q5b.loc[q5b["positive"], "store_id"]))
chart("chart_store_scorecard.png", 840)
""")

# ------------------------------------------------------------------ 4. experiment
md(r"""
## 4 · Experiment readout (M4)

**Design.** 42,000 existing customers were randomised at launch: **20,902 control** (paid the normal ₹25 night delivery fee) and **21,098 free delivery** (₹0 night fee); both arms paid ₹15 outside night hours. The window is 8 weeks (28 Sep – 22 Nov 2026), analysed by intention to treat on the full assigned panel. Compliance after cleaning is 100% at night and 0% zero-fee elsewhere. Assignment is balanced (SRM χ² = 0.91, p = 0.34; all pre-period covariates |SMD| < 0.05, largest 0.031 — any-pre-order and tenure are nominally significant at p < 0.01 only because n = 42,000 makes tiny differences detectable, and CUPED/OLS-adjusted estimates agree).

**Findings.**
- **Conversion barely moved:** night trial conversion 21.53% vs 21.18%, **+0.35 pp** (95% CI −0.43 to +1.14 pp, p = 0.38). The trial is underpowered for conversion (MDE 1.12 pp).
- **Frequency rose, then faded:** night orders per customer **+14.9%** (+0.0966, p < 0.0001), but the weekly lift fell from **+37.9% in week 1 to +0.9% (p = 0.99) in week 8** (trend −0.0034 orders/customer/week, p ≈ 5×10⁻¹⁴).
- **Margin fell every week:** night CM per order **−₹24.57** (p < 0.0001); total CM per assigned customer **−₹14.45** (95% CI −₹20.58 to −₹8.31) over 8 weeks. AOV was flat (+₹0.99, p = 0.71); free delivery would have needed **+71.7% more orders** to break even before store cost.
- **No day halo:** day orders per customer +0.033 (CI −0.026 to +0.091, p = 0.28); day CM +₹4.98 (CI −₹0.99 to +₹10.95, p = 0.10).
""")

code(r"""
print("Sample-ratio mismatch and compliance")
srm = E["srm"]
print(f"  control {srm['n_control']:,} vs free delivery {srm['n_treat']:,} | chi2 = {srm['chi2']:.3f}, p = {srm['p_value']:.3f}")
display(pd.DataFrame(E["balance"]).round(3))
display(pd.DataFrame(E["manipulation_check"]))
""")

code(r"""
labels = {
    "night_trial_conversion": "Night trial conversion (>=1 night order)",
    "night_orders_per_customer": "Night orders per customer",
    "night_gmv_per_customer": "Night GMV per customer (Rs)",
    "night_cm_per_customer": "Night CM per customer (Rs)",
    "day_orders_per_customer": "Day orders per customer (halo)",
    "day_cm_per_customer": "Day CM per customer (Rs)",
    "total_cm_per_customer": "Total CM per customer, night + day (Rs)",
}
rows = []
for k, lab in labels.items():
    o = E["outcomes"][k]
    ctrl = o["rate_control"] if o.get("rate_control") is not None else o["mean_control"]
    trt = o["rate_treat"] if o.get("rate_treat") is not None else o["mean_treat"]
    rows.append({"Outcome per assigned customer (8 weeks)": lab, "Control": ctrl, "Free delivery": trt,
                 "Difference": o["diff"], "CI low": o["ci_low"], "CI high": o["ci_high"], "p": o["p_value"],
                 "Rel. lift %": o["rel_lift_pct"]})
outcomes = pd.DataFrame(rows).set_index("Outcome per assigned customer (8 weeks)")
display(outcomes.round(4))
""")

code(r"""
rows = []
for k in ["gmv", "net_gmv", "discount", "delivery_fee", "net_revenue", "cm_before_store", "cm", "rider_cost", "store_cost", "refund_rate"]:
    o = E["order_level"][k]
    ctrl = o.get("control_mean", o.get("rate_control"))
    trt = o.get("treat_mean", o.get("rate_treat"))
    rows.append({"Night order outcome (order level)": k, "Control (Rs 25)": ctrl, "Free delivery (Rs 0)": trt,
                 "Difference": o["diff"], "CI low": o["ci_low"], "CI high": o["ci_high"], "p": o.get("p", o.get("p_value"))})
display(pd.DataFrame(rows).set_index("Night order outcome (order level)").round(4))
print("Night orders observed in the experiment:", E["order_level"]["night_orders"])
""")

code(r"""
wk = pd.DataFrame(E["weekly"])
display(wk[["exp_week", "week_start", "night_orders_c", "night_orders_t", "night_orders_lift_pct", "conv_c", "conv_t",
            "orders_per_customer_diff", "orders_ci_low", "orders_ci_high", "orders_p", "cm_per_customer_c",
            "cm_per_customer_t"]].round(4))
tr = E["trend"]
print(f"Weekly difference trend: {tr['coef']:.5f} orders/customer/week (95% CI {tr['ci_low']:.5f} to {tr['ci_high']:.5f}), p = {tr['p']:.2e}")
print(f"W1-W2 average difference: {E['w1_w2_avg']:.4f} | W7-W8 average: {E['w7_w8_avg']:.4f} | joint W1-W6 p = {E['joint_w1_w6_p']:.2e}")
print(f"Trial-conversion minimum detectable effect: {E['mde_conv_pp']:.2f} pp")
""")

code(r"""
chart("chart_experiment_novelty.png", 880)
""")

# ------------------------------------------------------------------ 5. recommendation
md(r"""
## 5 · Recommendation and scenarios (M6)

**Decision: end blanket free night delivery. Restore the ₹25 night fee and keep night service only where stores are dense — Bengaluru and Mumbai. Fix store density or pause night in Gurugram and Hyderabad.**

The four mechanical scenarios hold today's order mix and cost base fixed (no demand response, since the trial cannot measure the steady-state response to a fee):

- **A (status quo)** −₹7.15 L over 56 nights on 29,343 orders.
- **B (restore ₹25 for everyone)** −₹3.21 L: +₹3.94 L directly from the fee on the same orders.
- **C (₹25 fee + exit Gurugram & Hyderabad at night)** **+₹0.98 L** on 19,043 orders: +₹8.13 L vs status quo. Saves ₹10.30 L of store cost, forgoes ₹6.11 L of contribution.
- **D (Gurugram & Hyderabad night only)** −₹5.57 L: what exiting Bengaluru and Mumbai instead would look like.

The recommendation is **C**, rolled out as a fee switch now and a Gurugram/Hyderabad night pause as a four-week pilot. At control ordering rates the fee-only Bengaluru/Mumbai plan is roughly break-even (+₹0.11 L on 17,678 orders) — a reason to move now and watch weekly, not to wait. Main risk: a short demand dip when the fee returns (~5–10% for 1–2 weeks); a 10% dip with fixed store cost still ends at −₹4.99 L vs −₹7.15 L today.
""")

code(r"""
sc = pd.DataFrame(E["scenarios"])
sc["cm_lakh"] = (sc["cm"] / 1e5).round(2)
sc["cm_per_order"] = sc["cm_per_order"].round(2)
sc["vs_status_quo_lakh"] = (sc["cm"] - E["scenarios"][0]["cm"]).div(1e5).round(2)
display(sc[["scenario", "orders", "gmv", "net_revenue", "rider", "packaging", "store_cost", "cm_lakh", "cm_per_order", "vs_status_quo_lakh"]])
chart("chart_scenarios.png", 820)
""")

# ------------------------------------------------------------------ 6. bonus
md(r"""
## 6 · Bonus analyses

### 6.1 Day halo — do night users also spend more in the day?

Night users look like the best customers (6.71 orders in 8 weeks vs 3.97 for day-only users; 98.0% repeat vs 80.1%). But they were already heavier **before night existed**: future night users placed **+0.055 more day orders per customer** in the 8 pre-launch weeks. Once that selection is removed, the halo is zero: raw difference-in-differences **−0.053** (CI −0.154 to +0.048, p = 0.30), matched DiD **−0.033**, customer-fixed-effects estimates ≈ −0.006 per week, and the randomised experiment shows day orders **+0.033** (p = 0.28) and day CM **+₹4.98** (p = 0.10). **Night demand is additive, not a gateway to extra daytime spend.**

### 6.2 Four-week night-demand forecast (23 Nov – 20 Dec 2026)

The forecast is built on the last four weeks of the current (free-delivery) regime: level 510.0 orders/night, day-of-week factors 0.956–1.029, and a damped log-linear trend of −0.879%/week (φ = 0.8). Twenty thousand simulated paths give **13,994 night orders over 28 nights** (80% interval 13,632–14,363; 95% interval 13,441–14,564), about 3,498 a week and 500 a night. A 4-week holdout backtest gives **MAPE 3.29%** (seasonal-naive 3.47%, flat mean 3.48%). The forecast assumes the current fee regime, 16 stores and no holidays, and excludes any demand response to the recommended fee switch.
""")

code(r"""
halo = pd.read_csv(os.path.join(ANS, "halo_analysis.csv"))
display(halo.round(4))
""")

code(r"""
fw = pd.DataFrame(R["forecast_weekly"])
print("Four-week forecast, total (orders, with 80% and 95% intervals):")
display(fw[fw["level"] == "Total"][["period", "forecast_orders", "lo80", "hi80", "lo95", "hi95"]].round(0))
print("Four-week totals by city:")
display(fw[fw["level"] != "Total"][["level", "forecast_orders", "lo80", "hi80", "lo95", "hi95"]].round(0))
fd = pd.read_csv(os.path.join(ANS, "forecast_daily.csv"), parse_dates=["date"])
print("Nightly detail (first 7 of 28 nights):")
display(fd[["date", "dow", "week", "forecast_orders", "lo80", "hi80", "lo95", "hi95"]].head(7).round(0))
bt = R["forecast"]["backtest"]
print(f"Backtest (4-week holdout, 14 nights): MAPE {bt['mape_pct']:.2f}% | seasonal-naive {bt['seasonal_naive_mape_pct']:.2f}% | flat {bt['flat_mean_mape_pct']:.2f}% | bias {bt['bias_orders_per_night']:+.2f} orders/night | 95% daily coverage {bt['interval_95_coverage_daily']:.0%}")
chart("chart_forecast.png", 840)
""")

# ------------------------------------------------------------------ 7. AI / limits
md(r"""
## 7 · AI judgment, limitations and where everything lives

**Where AI helped.** Breadth: drafting the cleaning SQL, the estimator battery (Welch tests, CUPED, TWFE, permutation), the dashboard, the chart pack and the first drafts of this report — all kept internally consistent by the pipeline and the reconciliation checks.

**Where AI was wrong (the honest case).** An early store scorecard pooled **all** night orders (control + free delivery) and credited every order with a ₹25 fee, then subtracted store cost. It reported **7 of 16 stores profitable**, with SMUM03 at **−₹0.94/order** and Mumbai looking fragile. That was wrong: half of pooled night orders existed only because those customers were randomised to ₹0 delivery, so the calculation charged a fee the experiment shows destroys demand and margin. The fix (Q5b) benchmarks each store on the **control-arm** CM before store cost and subtracts ₹2,300 ÷ total orders that store-night: **8 of 16 stores clear break-even**, SMUM03 becomes **+₹1.90/order** and SMUM00 **+₹0.54**. Two smaller AI mistakes caught by the same checks: an event-study week-1 lift computed on active customers only (0.0664) instead of the full assigned panel (0.0290), and DuckDB `read_csv_auto` silently turning mixed timestamps into TIMESTAMPTZ so the timezone fix did not apply — fixed by reading timestamps as VARCHAR, now guarded by a "0 night orders before launch" assertion.

**Limitations.** 8-week window; no pre-launch night baseline (night launched with the experiment); trial conversion underpowered (MDE 1.12 pp vs +0.35 pp observed); observational halo estimates are selection-prone; ₹2,300 per store-night is an allocation assumption, not a store P&L; no items, marketing, overhead, refund/ cancellation reason codes or visit funnel; forecast excludes holidays and the fee response.

| Artefact | Location |
|---|---|
| Full report (24 pages, PDF) | `report/Zippto_Night_Owl_Report.pdf` · live at `docs/report/` on the dashboard site |
| One-page CFO memo (PDF) | `report/CFO_Memo_1page.pdf` |
| Interactive dashboard (no login) | `https://kumar-ankit369.github.io/zippto-night-owl/` (source in `docs/`) |
| SQL: cleaning, views, 12 questions | `sql/01_clean.sql`, `sql/02_unit_economics.sql`, `sql/03_twelve_questions.sql` |
| Answer table | `answers/answers_table.md` (and `appendix_metrics.md`) |
| Experiment readout | `answers/experiment_results.json` + CSVs in `answers/` |
| Forecast & halo | `answers/forecast_daily.csv`, `forecast_summary.csv`, `halo_analysis.csv` |
| Reproduce from raw data | `python pipeline/build_warehouse.py` → `cd pipeline; python run_experiment.py; cd ..` → `python pipeline/run_analysis.py` |
""")

code(r"""
# Final reconciliation: every headline number quoted above against answers/results.json
n = R["pnl"]["night"]
d = R["pnl"]["day"]
checks = {
    "Night orders": (n_night, n["orders"]),
    "Night CM total (Rs)": (round(float(pnl.loc[pnl["segment"] == "Night 00-04", "cm"].iloc[0]), 1), round(n["cm"], 1)),
    "Day CM total (Rs)": (round(float(pnl.loc[pnl["segment"] == "Day 04-24", "cm"].iloc[0]), 1), round(d["cm"], 1)),
    "Night CM per order (Rs)": (round(float(per_order.loc["Night 00-04", "cm"]), 2), round(n["cm"] / n["orders"], 2)),
    "Experiment total CM per customer (Rs)": (round(E["outcomes"]["total_cm_per_customer"]["diff"], 2), -14.45),
    "Scenario C CM (Rs)": (round(E["scenarios"][2]["cm"], 0), 98154.0),
}
for name, (live, expected) in checks.items():
    ok = abs(live - expected) < 0.01 if isinstance(live, float) else live == expected
    print(f"  {'PASS' if ok else 'FAIL'}  {name}: live={live}  answer-file={expected}")
print("\nAll checks passed." if all((abs(a - b) < 0.01 if isinstance(a, float) else a == b) for a, b in checks.values()) else "\nCHECK FAILED")
""")

nb = nbf.v4.new_notebook()
nb["cells"] = [nbf.v4.new_markdown_cell(src) if kind == "md" else nbf.v4.new_code_cell(src) for kind, src in cells]
nb["metadata"] = {
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python", "version": "3.14"},
    "title": "Zippto Night Owl — analysis notebook",
}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as fh:
    nbf.write(nb, fh)
print("wrote", OUT, "cells:", len(cells))
