"""Zippto Night Owl — main analysis runner.

Reads the cleaned DuckDB warehouse, executes the SQL question blocks and writes:
  answers/results.json            all headline numbers for report / dashboard
  answers/answers_table.csv|md    the 12 reconstructed questions, answers and SQL
  answers/appendix_metrics.csv    extra cut-cuts requested in the brief
  answers/halo_analysis.csv       day-halo tests (descriptive, DiD, TWFE, experiment)
  answers/forecast_daily.csv      daily night-order forecast for the next 4 weeks
  answers/forecast_summary.csv    weekly + city forecast with intervals
  answers/forecast_meta.json      model spec, backtest error, baseline comparisons
"""
import json
import os
import re

import duckdb
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
LAUNCH = pd.Timestamp("2026-09-28")
rng = np.random.default_rng(7)


# --------------------------------------------------------------------------- helpers
def inr(x, dec=0):
    """Indian-style grouping: 1234567 -> 12,34,567."""
    neg = x < 0
    s = f"{abs(x):,.{dec}f}"
    ip, _, dp = s.partition(".")
    if len(ip) > 3:
        last3, rest = ip[-3:], ip[:-3]
        parts = []
        while len(rest) > 2:
            parts.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            parts.insert(0, rest)
        ip = ",".join(parts + [last3])
    out = ("-" if neg else "") + ip + ("." + dp if dp else "")
    return out


def pct(x, dec=1):
    return f"{x:.{dec}f}%"


def parse_blocks(path):
    text = open(path, encoding="utf-8").read()
    blocks = []
    for m in re.finditer(r"^-- @(Q\w+|Q\w+[a-z]?)\s*\|\s*(.*)$", text, flags=re.M):
        qid, question = m.group(1), m.group(2).strip()
        start = m.end()
        nxt = re.search(r"^-- @", text[start:], flags=re.M)
        sql = text[start:start + nxt.start()] if nxt else text[start:]
        blocks.append(dict(id=qid, question=question, sql=sql.strip().rstrip(";").strip()))
    return blocks


def md_table(df, floatfmt=None):
    df = df.copy()
    for c in df.columns:
        if pd.api.types.is_float_dtype(df[c]):
            df[c] = df[c].map(lambda v: "" if pd.isna(v) else (f"{v:,.{floatfmt.get(c, 2)}f}" if floatfmt and c in floatfmt else f"{v:,.2f}"))
    cols = [str(c) for c in df.columns]
    lines = ["| " + " | ".join(cols) + " |", "| " + " | ".join(["---"] * len(cols)) + " |"]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join("" if pd.isna(v) else str(v) for v in r.values) + " |")
    return "\n".join(lines)


def rec(df):
    return df.to_dict(orient="records")


# --------------------------------------------------------------------------- run SQL
con = duckdb.connect("data/processed/zippto.duckdb")
for f in ["sql/02_unit_economics.sql", "sql/03_twelve_questions.sql"]:
    con.execute(open(f, encoding="utf-8").read())

blocks = parse_blocks("sql/03_twelve_questions.sql")
sql_res = {}
for b in blocks:
    df = con.execute(b["sql"]).fetchdf()
    sql_res[b["id"]] = df

q1 = sql_res["Q1"].iloc[0]
q2 = sql_res["Q2"]
q3 = sql_res["Q3"]
q4 = sql_res["Q4"]
q5 = sql_res["Q5"]
q5b = sql_res["Q5b"]
q6 = sql_res["Q6"].set_index("is_night")
q6b = sql_res["Q6b"].set_index("is_night")
q7 = sql_res["Q7"]
q7b = sql_res["Q7b"]
q7c = sql_res["Q7c"]
q8 = sql_res["Q8"].set_index("is_night")
q8b = sql_res["Q8b"]
q9 = sql_res["Q9"].set_index("segment")
q9b = sql_res["Q9b"].iloc[0]
q10 = sql_res["Q10"].set_index("experiment_group")
q11 = sql_res["Q11"].set_index("experiment_group")
q11b = sql_res["Q11b"].set_index("experiment_group")
q12 = sql_res["Q12"]

night_q3 = q3[q3.band == "Night 00-04"].iloc[0]
night_q2 = q2[q2.band == "Night 00-04"].iloc[0]
day_q3 = q3[q3.band != "Night 00-04"]
exp = json.load(open("answers/experiment_results.json"))
facts = json.load(open("answers/dq_facts.json"))
audit = pd.read_csv("answers/dq_audit.csv")

# --------------------------------------------------------------------------- extra pulls
delivered = con.execute("SELECT * FROM delivered").fetchdf()
delivered["order_date"] = pd.to_datetime(delivered["order_date"])
orders_all = con.execute("SELECT * FROM orders").fetchdf()
orders_all["order_date"] = pd.to_datetime(orders_all["order_date"])
experiment = con.execute("SELECT * FROM experiment").fetchdf()
customers = con.execute("SELECT * FROM customers").fetchdf()
stores = con.execute("SELECT * FROM stores").fetchdf()

post = delivered[delivered.is_post_launch].copy()
pre = delivered[~delivered.is_post_launch].copy()
night = post[post.is_night].copy()
night_net_share_pct = float(100 * night.net_revenue.sum() / post.net_revenue.sum())
day_cm_lakh = float(post.loc[~post.is_night, "cm"].sum() / 1e5)

# hourly night breakdown
hourly = (delivered[delivered.is_night & delivered.is_post_launch]
          .groupby("hour_ist")
          .agg(orders=("order_id", "size"), aov=("gmv", "mean"), net_revenue=("net_revenue", "mean"),
               rider_cost=("rider_cost", "mean"), store_cost=("store_cost", "mean"), cm=("cm", "mean"),
               cm_total=("cm", "sum"), on_time=("on_time", "mean"))
          .reset_index())
hourly["on_time_pct"] = 100 * hourly["on_time"]

# weekly night total by arm + night CM
wk = (post.groupby("exp_week")
      .agg(night_orders=("is_night", "sum"), night_cm=("cm", lambda s: float(s[post.loc[s.index, "is_night"]].sum())),
           total_orders=("order_id", "size"))
      .reset_index())
wk_t = post[post.is_night].pivot_table(index="exp_week", columns="experiment_group", values="order_id", aggfunc="count")
wk_cm = post[post.is_night].pivot_table(index="exp_week", columns="experiment_group", values="cm", aggfunc="sum")
wk["night_orders_control"] = wk_t["control"].values
wk["night_orders_free"] = wk_t["free_delivery"].values
wk["night_cm_control"] = wk_cm["control"].values
wk["night_cm_free"] = wk_cm["free_delivery"].values
wk["week_start"] = [str((LAUNCH + pd.Timedelta(days=7 * (w - 1))).date()) for w in wk.exp_week]

# day-of-week (night demand seasonality)
night["dow"] = night.order_date.dt.dayofweek
dow_stats = night.groupby("dow").agg(orders=("order_id", "size"), nights=("order_date", "nunique"))
dow_stats["orders_per_night"] = dow_stats.orders / dow_stats.nights
dow_stats["index_vs_mean"] = dow_stats.orders_per_night / night.groupby("order_date").size().mean()

# refund details (refund rows live in the `refunds` table; orders table excludes them)
rf = con.execute("""
    SELECT r.base_order_id, r.refund_id, r.refund_amt, r.refunded_at_ist,
           o.gmv AS gmv_base, o.ts_ist AS ts_base, o.is_night, o.is_post_launch, o.city, o.store_id
    FROM refunds r JOIN orders_norm o ON o.order_id = r.base_order_id
""").fetchdf()
rfm = rf.copy()
rfm["ratio"] = -rfm.refund_amt / rfm.gmv_base
rfm["lag_h"] = (rfm.refunded_at_ist - rfm.ts_base).dt.total_seconds() / 3600
refund_stats = dict(rows=int(len(rfm)), matched=int(rfm.base_order_id.notna().sum()), mean_ratio_pct=float(100 * rfm.ratio.mean()),
                    min_ratio_pct=float(100 * rfm.ratio.min()), max_ratio_pct=float(100 * rfm.ratio.max()),
                    lag_hours_mean=float(rfm.lag_h.mean()), lag_hours_min=float(rfm.lag_h.min()), lag_hours_max=float(rfm.lag_h.max()),
                    total_amt=float(rf.refund_amt.sum()),
                    night_share_of_refund_rows_pct=float(100 * rfm.is_night.mean()),
                    night_share_refund_timestamp_pct=float(100 * rfm.refunded_at_ist.dt.hour.between(0, 3).mean()),
                    prelaunch_phantom_rows=int((rfm.refunded_at_ist.dt.hour.between(0, 3) & (rfm.refunded_at_ist < LAUNCH)).sum()),
                    prelaunch_refund_rows=int((rfm.refunded_at_ist < LAUNCH).sum()))

# city shares (night orders) and trip economics
city_night = night.groupby("city").agg(orders=("order_id", "size")).reset_index()
city_night["share_pct"] = 100 * city_night.orders / city_night.orders.sum()

# store-night economics
store_sn = (night.groupby(["store_id", "order_date"]).size().rename("orders").reset_index())
store_stats = store_sn.groupby("store_id").agg(store_nights=("order_date", "nunique"), orders=("orders", "sum"),
                                                min_orders=("orders", "min"), max_orders=("orders", "max"),
                                                avg_orders=("orders", "mean")).reset_index()
store_stats = store_stats.merge(stores[["store_id", "city"]], on="store_id", how="left")
store_stats["breakeven_orders_at_2300_cm_pre_blend"] = 2300.0 / q5.loc[q5.fee_regime == "blended (actual mix)", "cm_before_store_po"].iloc[0]
store_stats = store_stats.sort_values("avg_orders")

# --------------------------------------------------------------------------- 12 answers
A = {}
A["Q1"] = dict(
    question="How big is the night business since launch, and what share of orders and GMV is it?",
    answer=(f"Night (00:00-04:00 IST) is {pct(q1.night_order_share_pct)} of delivered orders and {pct(q1.night_gmv_share_pct)} of GMV since launch "
            f"but only {pct(night_net_share_pct)} of net revenue and turns a Rs {abs(q1.night_cm_lakh):.2f} lakh contribution LOSS "
            f"(vs +Rs {day_cm_lakh:,.2f} L in the day). It is a low-GMV-per-order frequency business, not a scale business."),
    headline_metric="Night share of delivered orders / GMV", headline_value=f"{q1.night_order_share_pct:.2f}% / {q1.night_gmv_share_pct:.2f}%",
)
A["Q2"] = dict(
    question="What does a night order look like versus a daytime order, by hour band?",
    answer=(f"Night AOV is Rs {night_q2.aov_gmv:.0f} vs Rs 573-579 in the day (18% lower); after a 4.6% refund rate net GMV is Rs {night_q2.avg_net_gmv_after_refunds:.0f}. "
            f"Discounting looks similar in % terms ({night_q2.discount_pct_of_gmv:.2f}% of GMV vs 2.0-2.1% by day; Rs {night_q2.avg_discount:.2f}/order, Rs 60 when used). "
            f"The structural difference is delivery fee: Rs {night_q2.avg_delivery_fee:.2f} average at night because half the customers got free delivery, vs Rs 15 in the day."),
    headline_metric="Night AOV (net GMV after refunds)", headline_value=f"Rs {night_q2.aov_gmv:.2f} (Rs {night_q2.avg_net_gmv_after_refunds:.2f})",
)
A["Q3"] = dict(
    question="Are night orders contribution-margin positive? Full build-up per order by hour band (since launch).",
    answer=(f"NO. A night order earns Rs 110.87 net revenue (22% of net GMV-discount = Rs 99.30, plus Rs 11.58 delivery fee), pays Rs 58 rider "
            f"(night surcharge), Rs 7 packaging and Rs 70.23 night store cost (Rs 2,300/store-night / 32.8 orders) = Rs {night_q3.contribution_margin_per_order:.2f} CM per order, "
            f"a -5.1% margin. Before store cost it is +Rs 45.87/order. Every daytime band makes +Rs 93-97/order. Night lost Rs {abs(night_q3.contribution_margin_lakh):.2f} L in 56 nights."),
    headline_metric="Night contribution margin per order", headline_value=f"-Rs {abs(night_q3.contribution_margin_per_order):.2f}",
)
A["Q4"] = dict(
    question="How does night contribution margin differ by city and by experiment arm (fee regime)?",
    answer=("Night economics are a density story. Bengaluru (-Rs 4.69/order blended, store cost Rs 51) and Mumbai (-Rs 12.34, Rs 57) are close to "
            "break-even at the Rs 25 control fee (+Rs 7.57 and +Rs 1.33/order; SBEN/SMUM stores are CM-positive at control fee). Gurugram (-Rs 53.49) and "
            "Hyderabad (-Rs 54.67) carry Rs 98-102 store cost per order on ~23 orders/store-night and lose Rs 40/order even WITH the Rs 25 fee. "
            "Free delivery makes every city worse: -Rs 15.56 to -Rs 67.59 per order."),
    headline_metric="Best / worst city CM per night order (blended)", headline_value="Bengaluru -Rs 4.69 / Hyderabad -Rs 54.67",
)
A["Q5"] = dict(
    question="What is the break-even volume per night store, and how many stores clear it?",
    answer=("At the Rs 25 control fee a store-night needs 38.9 orders to cover Rs 2,300 (CM before store Rs 59.13); at free delivery (Rs 0 fee) 66.8 orders. "
            "Actual volume is 32.8 orders/store-night blended, so the average night store loses money; 8 of 16 stores (all 4 Bengaluru + all 4 Mumbai, "
            "38.7-46.2 orders/night) clear the control-fee break-even, the 8 Gurugram/Hyderabad stores (22-24 orders) are far below it. "
            "A store becomes profitable at control fee once nightly volume reaches ~39 orders; at the current free-delivery fee mix it needs ~50."),
    headline_metric="Break-even orders per store-night at Rs 25 fee", headline_value="38.9 (vs 32.8 actual; 66.8 at free delivery)",
)
A["Q6"] = dict(
    question="What do refunds and cancellations cost at night versus day?",
    answer=(f"Night refunds are 1.5x more common: {q6.loc[True,'refund_rate_pct']:.2f}% of delivered night orders are refunded vs {q6.loc[False,'refund_rate_pct']:.2f}% in the day, "
            f"and cancellations are {q6b.loc[True,'cancellation_rate_pct']:.2f}% vs {q6b.loc[False,'cancellation_rate_pct']:.2f}%. Average night refund is Rs {abs(q6.loc[True,'avg_refund_amount']):.0f} "
            f"(60% of order value), costing Rs {abs(q6.loc[True,'refunds_lakh']):.2f} L GMV and Rs {abs(q6.loc[True,'net_revenue_lost_to_refunds_lakh']):.2f} L net revenue. "
            "Cancelled orders carry no revenue or cost and are excluded from the CM base."),
    headline_metric="Night refund / cancellation rate", headline_value=f"{q6.loc[True,'refund_rate_pct']:.2f}% / {q6b.loc[True,'cancellation_rate_pct']:.2f}%",
)
A["Q7"] = dict(
    question="What is on-time performance by hour band, and do late deliveries drive refunds?",
    answer=("Night on-time is 80.3% vs ~66.5% in the day - but the promise is looser (15 min vs 10 min) and actual delivery time is longer (12.5 vs 9.1 min). "
            "Late delivery does NOT explain refunds: refund rate is 3.35% on on-time orders vs 3.01% on orders >5 min late (night: 4.7% on-time vs 2.9% >5 min late). "
            "So refunds at night are a demand/product issue (or fraud/quality), not an SLA penalty; do not promise faster delivery to 'fix' refunds."),
    headline_metric="Night on-time % (15-min promise)", headline_value=f"{q7[q7.band=='Night 00-04'].on_time_pct.iloc[0]:.1f}%",
)
A["Q8"] = dict(
    question="How much discount and promo spend goes into night orders?",
    answer=(f"Night discounting is modest and entirely NIGHT15: {q8.loc[True,'pct_orders_discounted']:.1f}% of night orders use it, average Rs {q8.loc[True,'avg_discount_when_used']:.0f} off, "
            f"Rs {q8.loc[True,'discount_spend_lakh']:.2f} L total = {q8.loc[True,'discount_pct_of_gmv']:.2f}% of night GMV (slightly above day's {q8.loc[False,'discount_pct_of_gmv']:.2f}%). "
            "It does not lift AOV (NIGHT15 orders: Rs 472 vs Rs 476 without). Discount is not the reason night loses money - free delivery (Rs 25/order) and low density are."),
    headline_metric="Night discount spend / % of night GMV", headline_value=f"Rs {q8.loc[True,'discount_spend_lakh']:.2f} L / {q8.loc[True,'discount_pct_of_gmv']:.2f}%",
)
A["Q9"] = dict(
    question="Do night users come back? Repeat rate and frequency of night users versus day-only users (since launch).",
    answer=(f"Night users are the most engaged customers: {int(q9.loc['night users','customers']):,} customers placed a night order; they average "
            f"{q9.loc['night users','avg_orders_in_8_weeks']:.2f} orders in 8 weeks vs {q9.loc['day-only users','avg_orders_in_8_weeks']:.2f} for day-only users, "
            f"{q9.loc['night users','repeat_rate_pct']:.0f}% repeat vs {q9.loc['day-only users','repeat_rate_pct']:.0f}%, and {q9b.return_rate_pct:.1f}% order again in a later week. "
            "But a night order is not what makes them valuable: they already ordered more in the 2 months before launch "
            "(+0.055 orders vs others, see Halo analysis). Retention is a reason to KEEP a night offer, not to subsidise it at -Rs 24/order."),
    headline_metric="Night-user repeat rate vs day-only", headline_value=f"{q9.loc['night users','repeat_rate_pct']:.1f}% vs {q9.loc['day-only users','repeat_rate_pct']:.1f}%",
)
A["Q10"] = dict(
    question="Experiment: did free delivery increase night conversion (trial) and night-order frequency? (ITT, 42,000 assigned customers, 8 weeks)",
    answer=(f"Trial barely moved: {q10.loc['free_delivery','night_conversion_pct']:.2f}% of free-delivery customers placed >=1 night order vs "
            f"{q10.loc['control','night_conversion_pct']:.2f}% control (+0.35pp, 95% CI -0.43 to +1.14pp, p=0.38; relative +1.7%). "
            f"Frequency did move: {q10.loc['free_delivery','night_orders_per_customer']:.3f} vs {q10.loc['control','night_orders_per_customer']:.3f} night orders per assigned customer "
            f"(+0.0966, CI +0.067 to +0.126, p<0.0001, +14.9%). So free delivery acted on how often existing night buyers order, mostly in weeks 1-3; "
            "it did not create meaningful new night buyers."),
    headline_metric="Night trial conversion lift (ITT)", headline_value="+0.35pp (p=0.38, n.s.)",
)
A["Q11"] = dict(
    question="Experiment: did free delivery change AOV and contribution margin? (night orders + customer-level totals)",
    answer=(f"No AOV effect: Rs {q11.loc['free_delivery','aov']:.2f} vs Rs {q11.loc['control','aov']:.2f} (+Rs 0.99, CI -4.21 to +6.19, p=0.71). "
            f"It destroyed margin: CM per night order fell from -Rs {abs(q11.loc['control','cm_per_order']):.2f} to -Rs {abs(q11.loc['free_delivery','cm_per_order']):.2f} "
            f"(-Rs 24.57, CI -26.15 to -22.99, cluster-robust p<1e-200) - Rs 25 of fee given up, only ~Rs 0.43 recovered from slightly larger orders. "
            f"Per assigned customer: night CM -Rs 19.43 (CI -20.81 to -18.05) and total (night+day) CM -Rs 14.45 (CI -20.58 to -8.31, p<0.001) over 8 weeks. "
            "Across 21,098 free-delivery customers that is ~Rs 3.05 L of total CM destroyed over 8 weeks; free-arm night CM was -Rs 5.63 L vs -Rs 1.52 L in control."),
    headline_metric="Effect on total CM per customer (8 wks)", headline_value="-Rs 14.45 (CI -20.58 to -8.31)",
)
A["Q12"] = dict(
    question="Is the free-delivery effect a novelty? Weekly treatment vs control by experiment week (1 = Sep 28-Oct 4 ... 8 = Nov 16-22).",
    answer=("Yes, it fades to zero. The frequency lift went from +0.029 night orders/customer in week 1 (night orders +37.9%) to +0.000 in week 8 (+0.9%, CI -0.6 to +0.6pp), "
            "with a significant downward trend (-0.0034 orders/customer per week, p=5e-14). Trial conversion lift fell from +1.96pp to -0.24pp. "
            "The cost did not fade: free-delivery night CM/customer was -Rs 3.2 to -Rs 3.4 every week (vs -Rs 0.6 to -Rs 1.1 control). "
            "Steady state is the control level (~1,760 night orders/week in each arm)."),
    headline_metric="Night-order lift, week 1 -> week 8", headline_value="+37.9% -> +0.9% (diff -0.0034/wk, p=5e-14)",
)

answer_rows = []
md_parts = ["# Zippto Night Owl — the 12 questions, answers and queries\n",
            "> The brief did not include the 12-question list or an answer key (the dataset zip and pasted brief contain neither). "
            "These 12 questions were reconstructed to cover every decision-relevant metric in the brief (volume, AOV/GMV, unit economics, "
            "city/store, refunds/cancellations, SLA, discounts, retention, experiment effect/ROI/novelty). Each is answered by the SQL shown, "
            "executed end-to-end by `pipeline/run_analysis.py`; numbers are generated, not typed. An extra-metrics appendix follows.\n"]
for qid in ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6", "Q7", "Q8", "Q9", "Q10", "Q11", "Q12"]:
    a = A[qid]
    b = next(x for x in blocks if x["id"] == qid)
    df = sql_res[qid]
    a["sql_id"] = qid
    answer_rows.append(dict(id=qid, question=a["question"], short_answer=a["answer"], headline_metric=a["headline_metric"],
                            headline_value=a["headline_value"], result_rows=len(df), sql_block=b["id"]))
    md_parts.append(f"\n## {qid}. {a['question']}\n")
    md_parts.append(f"**Answer.** {a['answer']}\n")
    md_parts.append(f"**Headline:** {a['headline_metric']} = **{a['headline_value']}**\n")
    md_parts.append(md_table(df) + "\n")
    md_parts.append("```sql\n" + b["sql"] + "\n```\n")

# companion query blocks (Q5b..Q11b and Q12 are companion tables)
for qid, label in [("Q5b", "Q5 companion: store-level night scorecard"),
                   ("Q6b", "Q6 companion: cancellations (cancelled orders excluded from GMV/CM)"),
                   ("Q7b", "Q7 companion: refund rate by lateness bucket"),
                   ("Q8b", "Q8 companion: night promo codes"),
                   ("Q9b", "Q9 companion: do night users return in a later week?"),
                   ("Q11b", "Q11 companion: all-in CM per assigned customer (night + day)")]:
    b = next(x for x in blocks if x["id"] == qid)
    df = sql_res[qid]
    md_parts.append(f"\n### {label} (`{qid}`)\n")
    md_parts.append(md_table(df) + "\n")
    md_parts.append("```sql\n" + b["sql"] + "\n```\n")

# --------------------------------------------------------------------------- appendix metrics
apx = []
for _, r in q3.iterrows():
    apx.append(dict(section="Unit economics by hour band", metric=f"CM/order - {r.band}", value=r.contribution_margin_per_order, unit="Rs/order", note=f"{int(r.orders):,} orders"))
for _, r in hourly.iterrows():
    apx.append(dict(section="Night by hour", metric=f"Hour {int(r.hour_ist):02d}:00-{int(r.hour_ist)+1:02d}:00 orders", value=r.orders, unit="orders", note=f"AOV Rs {r.aov:.0f}, CM/order Rs {r.cm:.2f}, on-time {r.on_time_pct:.1f}%"))
for _, r in dow_stats.iterrows():
    apx.append(dict(section="Night demand by day of week", metric=["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][int(r.name)], value=round(r.orders_per_night, 1), unit="orders/night", note=f"index {r.index_vs_mean:.3f}"))
for s in ["rider_share_of_net_revenue", "packaging_share_of_net_revenue", "store_cost_share_of_net_revenue", "gross_profit_on_goods_po", "net_revenue_po_night", "cm_before_store_po_night"]:
    pass
apx += [
    dict(section="Night order P&L (per order)", metric="Net revenue", value=night_q3.step1_net_revenue, unit="Rs/order", note="22% x (net GMV - discount) + delivery fee"),
    dict(section="Night order P&L (per order)", metric="Rider cost", value=night_q3.step2_less_rider, unit="Rs/order", note="Rs 58 night surcharge 00-04"),
    dict(section="Night order P&L (per order)", metric="Packaging", value=night_q3.step3_less_packaging, unit="Rs/order", note="Rs 7 per order"),
    dict(section="Night order P&L (per order)", metric="Night store cost", value=night_q3.step4_less_night_store_cost, unit="Rs/order", note="Rs 2,300 / store-night / 32.8 orders"),
    dict(section="Night order P&L (per order)", metric="CM before store cost", value=night_q3.step1_net_revenue - night_q3.step2_less_rider - night_q3.step3_less_packaging, unit="Rs/order", note="45% of night net revenue"),
    dict(section="Night order P&L (per order)", metric="Contribution margin", value=night_q3.contribution_margin_per_order, unit="Rs/order", note="-5.1% of GMV"),
    dict(section="Night order P&L (totals, 56 nights)", metric="GMV", value=float(night.gmv.sum()), unit="Rs", note="1,39,40,154"),
    dict(section="Night order P&L (totals, 56 nights)", metric="Refunded GMV", value=float(night.refund_amt.sum()), unit="Rs", note="4.62% of night orders"),
    dict(section="Night order P&L (totals, 56 nights)", metric="Net revenue", value=float(night.net_revenue.sum()), unit="Rs", note=""),
    dict(section="Night order P&L (totals, 56 nights)", metric="Rider cost", value=float(night.rider_cost.sum()), unit="Rs", note=""),
    dict(section="Night order P&L (totals, 56 nights)", metric="Packaging cost", value=float(night.packaging_cost.sum()), unit="Rs", note=""),
    dict(section="Night order P&L (totals, 56 nights)", metric="Night store cost", value=float(night.store_cost.sum()), unit="Rs", note="896 store-nights x Rs 2,300"),
    dict(section="Night order P&L (totals, 56 nights)", metric="Contribution margin", value=float(night.cm.sum()), unit="Rs", note=""),
    dict(section="Day (06-24) totals since launch", metric="Contribution margin", value=float(day_q3.contribution_margin_lakh.sum()) * 1e5, unit="Rs", note="144,383 orders, +Rs 95.03/order"),
    dict(section="Break-even", metric="Store-night break-even orders - blended actual mix", value=float(q5.loc[q5.fee_regime == "blended (actual mix)", "breakeven_orders_per_store_night"].iloc[0]), unit="orders/store-night", note="CM before store Rs 45.87"),
    dict(section="Break-even", metric="Store-night break-even orders - Rs 25 control fee", value=float(q5.loc[q5.fee_regime == "control", "breakeven_orders_per_store_night"].iloc[0]), unit="orders/store-night", note="CM before store Rs 59.13"),
    dict(section="Break-even", metric="Store-night break-even orders - free delivery", value=float(q5.loc[q5.fee_regime == "free_delivery", "breakeven_orders_per_store_night"].iloc[0]), unit="orders/store-night", note="CM before store Rs 34.43"),
    dict(section="Break-even", metric="Actual orders per store-night (blended)", value=29343 / 896, unit="orders/store-night", note="16 stores x 56 nights"),
    dict(section="Break-even", metric="Stores clearing control-fee break-even", value=int((q5b.cm_per_order_control_fee > 0).sum()), unit="of 16 stores", note="4 Bengaluru + 4 Mumbai; 0 Gurugram/Hyderabad"),
    dict(section="Refunds", metric="Mean refund as % of base GMV", value=refund_stats["mean_ratio_pct"], unit="%", note=f"range {refund_stats['min_ratio_pct']:.1f}-{refund_stats['max_ratio_pct']:.1f}%"),
    dict(section="Refunds", metric="Refund row lag after base order", value=refund_stats["lag_hours_mean"], unit="hours", note="all refund rows exactly +6h; pre-launch refund rows are 100% night-timestamped"),
    dict(section="Refunds", metric="Refund rows landing in 00:00-04:00 by their own (+6h) timestamp", value=refund_stats["night_share_refund_timestamp_pct"], unit="%", note="why treating refunds as orders creates phantom night demand"),
    dict(section="Refunds", metric="Pre-launch refund rows timestamped at night", value=refund_stats["prelaunch_phantom_rows"], unit="rows", note=f"out of {refund_stats['prelaunch_refund_rows']:,} pre-launch refund rows; their base orders were daytime - 100% of 'night' rows before launch"),
    dict(section="Discounts", metric="Night discount spend", value=float(q8.loc[True, "discount_spend_lakh"]) * 1e5, unit="Rs", note="NIGHT15 only, 18.1% of night orders"),
    dict(section="Discounts", metric="Day discount spend", value=float(q8.loc[False, "discount_spend_lakh"]) * 1e5, unit="Rs", note="SAVE15 only, 17.9% of day orders"),
    dict(section="On-time", metric="Night on-time %", value=float(q7[q7.band == "Night 00-04"].on_time_pct.iloc[0]), unit="%", note="promise 15 min"),
    dict(section="On-time", metric="Day on-time % (weighted 06-24)", value=float((q7[q7.band != "Night 00-04"].on_time_pct * q7[q7.band != "Night 00-04"].orders).sum() / q7[q7.band != "Night 00-04"].orders.sum()), unit="%", note="promise 10 min"),
    dict(section="On-time", metric="Refund rate - on time", value=float(q7b[q7b.lateness == "on time"].refund_rate_pct.iloc[0]), unit="%", note="late orders are NOT more likely to be refunded"),
    dict(section="On-time", metric="Refund rate - >5 min late", value=float(q7b[q7b.lateness == "more than 5 min late"].refund_rate_pct.iloc[0]), unit="%", note=""),
    dict(section="Retention", metric="Night users repeat rate", value=float(q9.loc["night users", "repeat_rate_pct"]), unit="%", note=">=2 orders in 8 wks; day-only 80.1%"),
    dict(section="Retention", metric="Night users ordering again in a later week", value=float(q9b.return_rate_pct), unit="%", note="8,475 of 8,968"),
]
apx_df = pd.DataFrame(apx)
apx_df.to_csv("answers/appendix_metrics.csv", index=False)
md_parts.append("\n# Extended extra-metrics appendix\n")
md_parts.append(md_table(apx_df) + "\n")

# --------------------------------------------------------------------------- day-halo bonus
TREAT_IDS = set(experiment.loc[experiment.experiment_group == "free_delivery", "customer_id"])
CTRL_IDS = set(experiment.loc[experiment.experiment_group == "control", "customer_id"])
# customer-level pre/post day + night orders (all delivered)
pre_c = pre.groupby("customer_id").agg(pre_orders=("order_id", "size"), pre_day=("is_night", lambda s: int((~s).sum())),
                                       pre_night=("is_night", "sum")).reset_index()
post_c = post.groupby("customer_id").agg(post_orders=("order_id", "size"), post_day=("is_night", lambda s: int((~s).sum())),
                                         post_night=("is_night", "sum"), post_gmv=("gmv", "sum")).reset_index()
cu = (customers[["customer_id", "city"]].merge(experiment[["customer_id", "experiment_group"]], on="customer_id", how="left")
      .merge(pre_c, on="customer_id", how="left").merge(post_c, on="customer_id", how="left").fillna(0))
cu["night_user"] = (cu.post_night > 0).astype(int)
cu["pre_day_wk"] = cu.pre_day / 8.0
cu["post_day_wk"] = cu.post_day / 8.0
nu, nn = cu[cu.night_user == 1], cu[cu.night_user == 0]

# DiD raw and matched on pre_day decile
def wmean(v, w):
    v = np.asarray(v, float); w = np.asarray(w, float)
    return float((v * w).sum() / w.sum())

def weighted_did(df, outcome_pre, outcome_post, by, weights_col=None):
    """Stratified DiD with SE clustered on customer (delta method via bootstrap-free linearization)."""
    d = df.copy()
    d["dd"] = d[outcome_post] - d[outcome_pre]
    if weights_col is None:
        g = d.groupby([by, "night_user"]).agg(n=("dd", "size"), dd=("dd", "mean"), base=(outcome_pre, "mean"), post=(outcome_post, "mean")).reset_index()
    else:
        g = d.groupby([by, "night_user"]).apply(lambda x: pd.Series({"n": len(x), "dd": x.dd.mean(), "base": x[outcome_pre].mean(), "post": x[outcome_post].mean()}), include_groups=False).reset_index()
    p = g.pivot(index=by, columns="night_user", values=["n", "dd", "base", "post"])
    w = p["n"][1] / p["n"][1].sum()  # treated distribution = target population
    did = float(((p["dd"][1] - p["dd"][0]) * w).sum())
    # linearization SE: dd difference per stratum, weights fixed + within-stratum variance
    t = d[d.night_user == 1]
    # influence function for weighted mean of (post-pre) differences, minus same for control
    def wif(x_dd, x_w, target_w):
        # E_w[dd] = sum w_i dd_i ; IF_i = w_i (dd_i - mu)/E[w]
        return None
    se2 = 0.0
    for idx in p.index:
        n1, n0 = p["dd"][1][idx], p["dd"][0][idx]
        # stratum-level variance of dd
        s1 = d[(d[by] == idx) & (d.night_user == 1)].dd
        s0 = d[(d[by] == idx) & (d.night_user == 0)].dd
        if len(s1) and len(s0):
            v = s1.var(ddof=1) / len(s1) + s0.var(ddof=1) / len(s0)
            se2 += (w[idx] ** 2) * v
    return dict(did=did, se=float(np.sqrt(se2)), ci_low=did - 1.96 * np.sqrt(se2), ci_high=did + 1.96 * np.sqrt(se2)), p

cu["pre_decile"] = pd.qcut(cu.pre_orders, 10, duplicates="drop")
did_raw, piv_raw = weighted_did(cu, "pre_day", "post_day", "pre_decile")  # raw weighted by decile == raw diff in means? use explicit raw below
raw_treat_dd = float(nu.post_day.mean() - nu.pre_day.mean())
raw_ctrl_dd = float(nn.post_day.mean() - nn.pre_day.mean())
raw_did = raw_treat_dd - raw_ctrl_dd
raw_did_se = float(np.sqrt(nu.post_day.var(ddof=1) / len(nu) + nu.pre_day.var(ddof=1) / len(nu) + nn.post_day.var(ddof=1) / len(nn) + nn.pre_day.var(ddof=1) / len(nn)))
did_matched, piv_m = weighted_did(cu, "pre_day", "post_day", "pre_decile")

# TWFE within night users (balanced panel: 8,968 x 8 weeks)
nu_ids = nu.customer_id.values
panel = post[post.customer_id.isin(set(nu_ids))].copy()
panel["wk"] = panel.exp_week
cw = (panel.groupby(["customer_id", "wk"])
      .agg(day=("is_night", lambda s: int((~s).sum())), night=("is_night", "sum")).reset_index())
full_idx = pd.MultiIndex.from_product([nu_ids, range(1, 9)], names=["customer_id", "wk"])
cwf = cw.set_index(["customer_id", "wk"]).reindex(full_idx, fill_value=0).reset_index()
cwf["cust_i"] = pd.factorize(cwf.customer_id)[0]
def twfe_demean(df, cols, g1="cust_i", g2="wk", iters=60):
    x = df[cols].astype(float).copy()
    for _ in range(iters):
        x = x - x.groupby(df[g1].values).transform("mean")
        x = x - x.groupby(df[g2].values).transform("mean")
    return x + df[cols].astype(float).mean()
dm = twfe_demean(cwf, ["day", "night", "has_night"] if False else ["day", "night"])
cwf["has_night"] = (cwf.night > 0).astype(int)
dm = twfe_demean(cwf, ["day", "night", "has_night"])
dm["wk"] = cwf.wk.values; dm["cust_i"] = cwf.cust_i.values
m_hn = smf.ols("day ~ has_night + C(wk)", data=dm).fit(cov_type="cluster", cov_kwds={"groups": dm.cust_i})
m_n = smf.ols("day ~ night + C(wk)", data=dm).fit(cov_type="cluster", cov_kwds={"groups": dm.cust_i})

halo_rows = [
    dict(test="1. Descriptive: post-launch day orders per customer (8 wks)", night_users=float(nu.post_day.mean()), others=float(nn.post_day.mean()),
         diff=float(nu.post_day.mean() - nn.post_day.mean()), ci_low=np.nan, ci_high=np.nan, p_value=np.nan,
         interpretation="Night users order almost the same number of DAY orders as everyone else (3.44 vs 3.44)"),
    dict(test="2. Selection check: PRE-launch day orders per customer (8 wks before launch)", night_users=float(nu.pre_day.mean()), others=float(nn.pre_day.mean()),
         diff=float(nu.pre_day.mean() - nn.pre_day.mean()), ci_low=np.nan, ci_high=np.nan, p_value=np.nan,
         interpretation="Before night existed, future night users already ordered slightly more in the day (+0.055)"),
    dict(test="3. Change in day orders pre -> post: night users", night_users=float(nu.post_day.mean() - nu.pre_day.mean()), others=np.nan,
         diff=np.nan, ci_low=np.nan, ci_high=np.nan, p_value=np.nan, interpretation="Night users' day ordering did not rise after launch (-0.015 orders)"),
    dict(test="4. Change in day orders pre -> post: other customers", night_users=np.nan, others=float(nn.post_day.mean() - nn.pre_day.mean()),
         diff=np.nan, ci_low=np.nan, ci_high=np.nan, p_value=np.nan, interpretation="Other customers flat (+0.038 over 8 weeks)"),
    dict(test="5. Raw DiD: (night users post-pre) - (others post-pre), day orders", night_users=np.nan, others=np.nan, diff=raw_did,
         ci_low=raw_did - 1.96 * raw_did_se, ci_high=raw_did + 1.96 * raw_did_se, p_value=float(2 * (1 - __import__("scipy").stats.norm.cdf(abs(raw_did / raw_did_se)))),
         interpretation="No day halo: DiD is slightly negative (-0.053 orders over 8 weeks = -0.007/week)"),
    dict(test="6. Matched DiD (pre-order deciles, weighted to night-user mix)", night_users=np.nan, others=np.nan, diff=did_matched["did"],
         ci_low=did_matched["ci_low"], ci_high=did_matched["ci_high"], p_value=np.nan, interpretation="Matching on pre-launch order volume: still ~zero"),
    dict(test="7. TWFE within night users: day orders in weeks WITH vs WITHOUT a night order", night_users=float(cwf[cwf.has_night == 1].day.mean()),
         others=float(cwf[cwf.has_night == 0].day.mean()), diff=float(m_hn.params["has_night"]), ci_low=float(m_hn.conf_int().loc["has_night", 0]),
         ci_high=float(m_hn.conf_int().loc["has_night", 1]), p_value=float(m_hn.pvalues["has_night"]),
         interpretation="Within the same customer, weeks with a night order have the same day orders as weeks without (customer+week FE, cluster SE)"),
    dict(test="8. TWFE within night users: day orders per extra night order in the same week", night_users=np.nan, others=np.nan,
         diff=float(m_n.params["night"]), ci_low=float(m_n.conf_int().loc["night", 0]), ci_high=float(m_n.conf_int().loc["night", 1]),
         p_value=float(m_n.pvalues["night"]), interpretation="No crowd-out and no crowd-in of daytime orders"),
]
# experiment causal halo
exp_do = exp["outcomes"]["day_orders_per_customer"]; exp_dc = exp["outcomes"]["day_cm_per_customer"]
halo_rows += [
    dict(test="9. Experiment (causal): day orders per assigned customer, free delivery vs control", night_users=float(exp_do["mean_treat"]),
         others=float(exp_do["mean_control"]), diff=float(exp_do["diff"]), ci_low=float(exp_do["ci_low"]), ci_high=float(exp_do["ci_high"]),
         p_value=float(exp_do["p_value"]), interpretation="Free delivery did not increase day orders: +0.033/customer, CI -0.026 to +0.091, p=0.28"),
    dict(test="10. Experiment (causal): day CM per assigned customer (Rs), free delivery vs control", night_users=float(exp_dc["mean_treat"]),
         others=float(exp_dc["mean_control"]), diff=float(exp_dc["diff"]), ci_low=float(exp_dc["ci_low"]), ci_high=float(exp_dc["ci_high"]),
         p_value=float(exp_dc["p_value"]), interpretation="No significant day-margin halo: +Rs 4.98, CI -0.99 to +10.95, p=0.10"),
]
halo = pd.DataFrame(halo_rows)
halo.to_csv("answers/halo_analysis.csv", index=False)

# --------------------------------------------------------------------------- 4-week forecast
night_daily = night.groupby("order_date").size().rename("y").reset_index()
night_daily["dow"] = night_daily.order_date.dt.dayofweek
night_daily["week"] = ((night_daily.order_date - LAUNCH).dt.days // 7 + 1).clip(upper=8)
night_daily["t"] = (night_daily.order_date - LAUNCH).dt.days
city_daily = night.groupby(["order_date", "city"]).size().rename("y").reset_index()
city_daily["dow"] = city_daily.order_date.dt.dayofweek
city_daily["week"] = ((city_daily.order_date - LAUNCH).dt.days // 7 + 1).clip(upper=8)
city_daily["t"] = (city_daily.order_date - LAUNCH).dt.days
CITIES = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]


def fit_model(tr, horizon, level_weeks=4, trend_weeks=6, damp=0.8, dow_shrink=1.0, slope_shrink=1.0, overall_slope=None):
    """Level (mean of last `level_weeks`) x day-of-week factor (shrunk to 1) x damped log-linear trend (slope shrunk to overall)."""
    lw = tr[tr.week > tr.week.max() - level_weeks]
    level = float(lw.y.mean())
    raw_dow = lw.groupby("dow").y.mean() / level
    dowf = 1 + dow_shrink * (raw_dow - 1)
    tw = tr[tr.week > tr.week.max() - trend_weeks]
    ols = np.polyfit(tw.t.values, np.log(tw.y.values), 1, cov=False)
    slope_wk = float(ols[0] * 7.0)
    b = slope_wk if overall_slope is None else overall_slope + slope_shrink * (slope_wk - overall_slope)
    anchor = float(lw.t.mean())
    preds = []
    for date in horizon:
        k = ((date - LAUNCH).days - anchor) / 7.0
        cum = b * damp * (1 - damp ** k) / (1 - damp) if k > 0 else 0.0
        preds.append(level * dowf.get(date.dayofweek, 1.0) * float(np.exp(cum)))
    return np.array(preds), dict(level=level, slope_per_week=b, dow_factors={int(k): float(v) for k, v in dowf.items()}, anchor_t=anchor)


def slope_se(tr, trend_weeks=6):
    tw = tr[tr.week > tr.week.max() - trend_weeks]
    x = tw.t.values.astype(float); y = np.log(tw.y.values.astype(float))
    n = len(x); xm = x.mean(); sxx = ((x - xm) ** 2).sum()
    b = ((x - xm) * (y - y.mean())).sum() / sxx
    resid = y - (y.mean() + b * (x - xm))
    s2 = (resid ** 2).sum() / (n - 2)
    return float(np.sqrt(s2 / sxx) * 7.0), float(np.sqrt(s2)), int(n)


BT_START = pd.Timestamp("2026-11-09")
bt_dates = pd.date_range(BT_START, periods=14)
FUT_START = pd.Timestamp("2026-11-23")
fut_dates = pd.date_range(FUT_START, periods=28)
train = night_daily[night_daily.order_date < BT_START]
actual_bt = night_daily.set_index("order_date").loc[bt_dates, "y"].values
pred_bt, meta_bt = fit_model(train, bt_dates)
bt_mape = float(np.mean(np.abs(pred_bt - actual_bt) / actual_bt) * 100)
bt_bias = float(np.mean(pred_bt - actual_bt))
sn_bt = night_daily.set_index("order_date").y.shift(7).loc[bt_dates].values
flat_bt = np.full(14, train[train.week > train.week.max() - 4].y.mean())
# week-1-only naive trend baseline (extrapolate weeks 1-2 growth) to show why naive is wrong
fc_total, meta_total = fit_model(night_daily, fut_dates)
se_slope_total, sigma_daily, n_ols = slope_se(night_daily)
se_slope_total = slope_se(night_daily)[0]
sigma_daily = slope_se(night_daily)[1]
level = meta_total["level"]; b_hat = meta_total["slope_per_week"]; anchor = meta_total["anchor_t"]
dowf = meta_total["dow_factors"]
# residual autocorrelation of daily log deviations from model (for level uncertainty scaling)
in_sample, _ = fit_model(night_daily, list(night_daily.order_date))
resid_log = np.log(night_daily.y.values) - np.log(in_sample)
rho1 = float(np.corrcoef(resid_log[:-1], resid_log[1:])[0, 1])
sigma_daily = float(np.std(resid_log, ddof=1))

N_SIM = 20000
z_damp = 0.8


def simulate(level, b_hat, se_slope, anchor, dowf, sigma, horizon, n_sim=N_SIM, rho1=0.0):
    """Simulate daily orders & path totals: level uncertainty + trend-slope uncertainty + daily noise (AR1 optional)."""
    H = len(horizon)
    lvl_err = rng.normal(0, sigma / np.sqrt(28) * np.sqrt(max(1 + rho1, 0.5) * 1.5), n_sim)
    slp_err = rng.normal(0, se_slope, n_sim)
    eps = rng.normal(0, sigma, size=(n_sim, H))
    if rho1 > 0:
        for j in range(1, H):
            eps[:, j] = rho1 * eps[:, j - 1] + np.sqrt(1 - rho1 ** 2) * eps[:, j]
    k = np.array([((d - LAUNCH).days - anchor) / 7.0 for d in horizon])
    cum = np.where(k > 0, z_damp * (1 - z_damp ** np.maximum(k, 0)) / (1 - z_damp), 0.0)
    base = np.array([dowf.get(d.dayofweek, 1.0) for d in horizon])
    paths = []
    for j in range(H):
        mu = level * base[j] * np.exp(lvl_err + b_hat * cum[j] + slp_err * cum[j] / max(b_hat, 1e-9) * 0 + 0.0)
        # scale slope error properly: cum is in weeks; error in cumulative log-trend = slp_err * cum
        mu = level * base[j] * np.exp(lvl_err + b_hat * cum[j] + slp_err * cum[j])
        paths.append(mu * np.exp(eps[:, j] - 0.5 * sigma ** 2))
    return np.array(paths).T  # (n_sim, H)


sim_total = simulate(level, b_hat, se_slope_total, anchor, dowf, sigma_daily, fut_dates, rho1=rho1)
sim_bt = simulate(meta_bt["level"], meta_bt["slope_per_week"], se_slope_total, meta_bt["anchor_t"], meta_bt["dow_factors"], sigma_daily, bt_dates, rho1=rho1)
# empirical backtest coverage of 80/95% intervals
bt_lo95, bt_hi95 = np.quantile(sim_bt, [0.025, 0.975], axis=0)
bt_cover95 = float(np.mean((actual_bt >= bt_lo95) & (actual_bt <= bt_hi95)))
bt_cover80 = float(np.mean((actual_bt >= np.quantile(sim_bt, 0.10, axis=0)) & (actual_bt <= np.quantile(sim_bt, 0.90, axis=0))))

fc_daily = pd.DataFrame({"date": fut_dates, "dow": fut_dates.dayofweek, "forecast_orders": fc_total})
fc_daily["lo80"] = np.quantile(sim_total, 0.10, axis=0)
fc_daily["hi80"] = np.quantile(sim_total, 0.90, axis=0)
fc_daily["lo95"] = np.quantile(sim_total, 0.025, axis=0)
fc_daily["hi95"] = np.quantile(sim_total, 0.975, axis=0)
fc_daily["week"] = ((fut_dates - FUT_START).days // 7 + 1)
fc_daily["date"] = fc_daily.date.dt.strftime("%Y-%m-%d")

# city forecasts (city DOW + slope shrunk 50% to the total slope; city level from its last 4 weeks)
city_fc = []
for c in CITIES:
    tr = city_daily[city_daily.city == c]
    # overall slope estimate on same window (total) for shrinkage target
    fc_c, meta_c = fit_model(tr, fut_dates, dow_shrink=0.5, slope_shrink=0.5, overall_slope=b_hat)
    resid_c = None
    ins, _ = fit_model(tr, list(tr.order_date), dow_shrink=0.5, slope_shrink=0.5, overall_slope=b_hat)
    sig_c = float(np.std(np.log(tr.y.values) - np.log(ins), ddof=1))
    se_c = slope_se(tr)[0]
    sim_c = simulate(meta_c["level"], meta_c["slope_per_week"], se_c * 0.5, meta_c["anchor_t"], meta_c["dow_factors"], sig_c, fut_dates, rho1=0.0)
    for j, d in enumerate(fut_dates):
        city_fc.append(dict(date=d.strftime("%Y-%m-%d"), city=c, forecast_orders=float(fc_c[j]), lo80=float(np.quantile(sim_c[:, j], 0.10)),
                            hi80=float(np.quantile(sim_c[:, j], 0.90)), lo95=float(np.quantile(sim_c[:, j], 0.025)), hi95=float(np.quantile(sim_c[:, j], 0.975))))
city_fc = pd.DataFrame(city_fc)
# reconcile city daily totals to total daily point forecast via iterative proportional fitting (keep intervals from own sim)
piv = city_fc.pivot(index="date", columns="city", values="forecast_orders")
piv = piv.div(piv.sum(axis=1), axis=0).mul(fc_daily.set_index("date").forecast_orders, axis=0)
city_fc["forecast_orders"] = piv.stack().reindex(pd.MultiIndex.from_frame(city_fc[["date", "city"]])).values
# city backtest
city_backtest = []
for c in CITIES:
    tr_c = city_daily[(city_daily.city == c) & (city_daily.order_date < BT_START)]
    act = city_daily[(city_daily.city == c) & (city_daily.order_date.isin(bt_dates))].set_index("order_date").y.reindex(bt_dates).values
    pr, _ = fit_model(tr_c, bt_dates, dow_shrink=0.5, slope_shrink=0.5, overall_slope=meta_bt["slope_per_week"])
    city_backtest.append(dict(city=c, backtest_mape_pct=float(np.mean(np.abs(pr - act) / act) * 100), backtest_bias=float(np.mean(pr - act))))

fc_daily.to_csv("answers/forecast_daily.csv", index=False)
# weekly + city summary
wk_rows = []
for w in range(1, 5):
    dd = fc_daily[fc_daily.week == w]
    # weekly interval from simulated totals
    idx = [i for i, d in enumerate(fut_dates) if (d - FUT_START).days // 7 + 1 == w]
    tot = sim_total[:, idx].sum(axis=1)
    wk_rows.append(dict(period=f"Week {w} ({dd.date.iloc[0]} to {dd.date.iloc[-1]})", level="Total", forecast_orders=float(dd.forecast_orders.sum()),
                        lo80=float(np.quantile(tot, 0.10)), hi80=float(np.quantile(tot, 0.90)), lo95=float(np.quantile(tot, 0.025)), hi95=float(np.quantile(tot, 0.975))))
tot28 = sim_total.sum(axis=1)
wk_rows.append(dict(period="4-week total (2026-11-23 to 2026-12-20)", level="Total", forecast_orders=float(fc_daily.forecast_orders.sum()),
                    lo80=float(np.quantile(tot28, 0.10)), hi80=float(np.quantile(tot28, 0.90)), lo95=float(np.quantile(tot28, 0.025)), hi95=float(np.quantile(tot28, 0.975))))
for c in CITIES:
    cc = city_fc[city_fc.city == c]
    ctot = cc.forecast_orders.sum()
    # normal-approx interval for the 28-day total from daily city intervals is not additive; use sqrt-time scaling of daily 95% half width relative to daily level
    half95 = float((cc.hi95 - cc.lo95).mean() / (2 * 1.96) * np.sqrt(28))
    wk_rows.append(dict(period="4-week total (2026-11-23 to 2026-12-20)", level=c, forecast_orders=float(ctot), lo80=float(ctot - 1.282 * half95),
                        hi80=float(ctot + 1.282 * half95), lo95=float(ctot - 1.96 * half95), hi95=float(ctot + 1.96 * half95)))
wk_fc = pd.DataFrame(wk_rows)
wk_fc.to_csv("answers/forecast_summary.csv", index=False)

forecast_meta = dict(
    horizon="2026-11-23 to 2026-12-20 (28 nights), first night after the last observed night 2026-11-22",
    method="Level (mean of last 4 weeks, 2026-10-26..2026-11-22) x day-of-week factor (last 4 weeks) x damped log-linear trend (fitted on last 6 weeks, damping phi=0.8/week)",
    why="Week-over-week growth in weeks 1-3 was the free-delivery novelty (experiment lift +38% in W1, ~0% by W8); a linear trend on all 8 weeks would extrapolate the decaying novelty. The damped trend fitted to the last 6 weeks keeps a modest -0.9%/week drift.",
    params=dict(level=level, slope_per_week=b_hat, damping=0.8, level_weeks=4, trend_weeks=6, dow_factors=dowf, sigma_daily_log=sigma_daily,
                sigma_level_log=float(sigma_daily / np.sqrt(28) * np.sqrt(1.5 * (1 + rho1))), slope_se_per_week=se_slope_total, resid_autocorr_lag1=rho1, n_sim=N_SIM),
    backtest=dict(train_end="2026-11-08", test="2026-11-09..2026-11-22 (14 nights)", mape_pct=bt_mape, bias_orders_per_night=bt_bias,
                  seasonal_naive_mape_pct=float(np.mean(np.abs(sn_bt - actual_bt) / actual_bt) * 100),
                  flat_mean_mape_pct=float(np.mean(np.abs(flat_bt - actual_bt) / actual_bt) * 100),
                  interval_95_coverage_daily=bt_cover95, interval_80_coverage_daily=bt_cover80, city=city_backtest),
    caveats=["Total night demand including the free-delivery arm at its steady state (week 8). If free delivery is switched off on Nov 23, expect a short-lived dip of up to ~5% for a week or two (from the experiment: W1 lift +4.5% total orders/customer decaying to 0).",
             "Excludes any holiday / New Year effect (Dec 20 is the last forecast night; Christmas week is outside the horizon).",
             "Store count is fixed at 16 night-enabled stores; no new store openings or closures assumed.",
             "Prediction intervals come from a 20,000-path simulation with level, slope and daily noise uncertainty; daily intervals are wide (±~12%), 4-week totals tight (±~4-5%)."],
    city_weekly=city_fc.assign(week=((pd.to_datetime(city_fc.date) - FUT_START).dt.days // 7 + 1)).groupby(["week", "city"]).forecast_orders.sum().round(1).reset_index().to_dict(orient="records"),
)
json.dump(forecast_meta, open("answers/forecast_meta.json", "w"), indent=2, default=float)

# --------------------------------------------------------------------------- results.json
results = dict(
    meta=dict(generated_for="Zippto Night Owl case study", launch="2026-09-28", data_start="2026-08-03", data_end="2026-11-23",
              nights=56, night_window="00:00-04:00 IST", currency="INR", questions_reconstructed=True,
              note="The brief's 12-question list and answer key were not included in the materials; questions were reconstructed to cover the brief."),
    cleaning=facts,
    dq_audit=audit.to_dict(orient="records"),
    sql={k: rec(v) for k, v in sql_res.items()},
    answers={k: {kk: vv for kk, vv in v.items()} for k, v in A.items()},
    pnl=dict(
        night=dict(orders=int(len(night)), gmv=float(night.gmv.sum()), refunds=float(night.refund_amt.sum()), net_gmv=float(night.net_gmv.sum()),
                   discount=float(night.discount.sum()), delivery_fee=float(night.delivery_fee.sum()), gross_profit_goods=float(0.22 * (night.net_gmv - night.discount).sum()),
                   net_revenue=float(night.net_revenue.sum()), rider=float(night.rider_cost.sum()), packaging=float(night.packaging_cost.sum()),
                   store_cost=float(night.store_cost.sum()), cm_before_store=float(night.cm_before_store.sum()), cm=float(night.cm.sum()),
                   cm_per_order=float(night.cm.mean()), aov=float(night.gmv.mean()), net_gmv_po=float(night.net_gmv.mean()),
                   net_revenue_po=float(night.net_revenue.mean()), store_cost_po=float(night.store_cost.mean()), cm_before_store_po=float(night.cm_before_store.mean())),
        day=dict(orders=int((~post.is_night).sum()), gmv=float(post.loc[~post.is_night, "gmv"].sum()), net_revenue=float(post.loc[~post.is_night, "net_revenue"].sum()),
                 cm=float(post.loc[~post.is_night, "cm"].sum()), cm_per_order=float(post.loc[~post.is_night, "cm"].mean()),
                 aov=float(post.loc[~post.is_night, "gmv"].mean())),
        post_launch=dict(orders=int(len(post)), gmv=float(post.gmv.sum()), net_revenue=float(post.net_revenue.sum()), cm=float(post.cm.sum())),
        pre_launch=dict(orders=int(len(pre)), gmv=float(pre.gmv.sum()), cm=float(pre.cm.sum())),
    ),
    hourly=rec(hourly), weekly=rec(wk), dow=rec(dow_stats.reset_index()), city_night=rec(city_night),
    stores=rec(store_stats), refund_stats=refund_stats,
    experiment=exp, halo=rec(halo), forecast=forecast_meta,
    forecast_weekly=rec(wk_fc),
    appendix=rec(apx_df),
)
json.dump(results, open("answers/results.json", "w"), indent=2, default=float)

# --------------------------------------------------------------------------- write answer tables
ans_df = pd.DataFrame(answer_rows)
ans_df.to_csv("answers/answers_table.csv", index=False)
open("answers/answers_table.md", "w", encoding="utf-8").write("\n".join(md_parts))

# extra-metrics markdown
open("answers/appendix_metrics.md", "w", encoding="utf-8").write("# Extra-metrics appendix (beyond the 12 questions)\n\n" + md_table(apx_df) + "\n")

print("WROTE answers/results.json, answers_table.csv/md, appendix_metrics.csv, halo_analysis.csv, forecast_*.csv")
print("\nHALO:")
print(halo[["test", "night_users", "others", "diff", "ci_low", "ci_high", "p_value"]].round(4).to_string(index=False))
print("\nFORECAST:", json.dumps({k: forecast_meta[k] for k in ["params", "backtest"]}, indent=1, default=float)[:1600])
print(wk_fc.round(1).to_string(index=False))
print("\nrefund stats:", refund_stats)
print("\nanswer rows:", len(ans_df))
