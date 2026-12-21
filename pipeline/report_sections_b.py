"""Report part B: the 12 questions, experiment readout, recommendation."""
from __future__ import annotations

from reportlab.platypus import KeepTogether

from report_common import *

W = 17.7  # cm usable width


def _row(cells, bold_cols=()):
    return [f"<b>{c}</b>" if i in bold_cols else c for i, c in enumerate(cells)]


# ====================================================================== THE 12 QUESTIONS
def sec_questions():
    s = section_page("Twelve reconstructed questions, answered in one table", "03 \u00b7 The 12 questions",
                     "The brief asks for twelve questions and a query behind each answer, but the question list and answer key were not included "
                     "in the materials. The twelve questions below were reconstructed to cover every theme in the brief \u2014 size, order profile, "
                     "unit economics, city, break-even, refunds, SLA, discounts, retention, experiment conversion, experiment margin and novelty "
                     "\u2014 and are answered from the cleaned warehouse. Seven companion queries add plausible variants (store scorecard, "
                     "cancellations, lateness, city SLA, NIGHT15 AOV, return rate, total CM per customer). Full SQL for every block is in "
                     "<b>sql/03_twelve_questions.sql</b>; the machine-readable version is <b>answers/answers_table.md</b>.")
    s.append(callout("What the 12 questions are, and why they are labelled \u201creconstructed\u201d", [
        "The brief text names the themes the answer table must cover but does not list twelve numbered questions; the dataset archive contains "
        "only data files and a cost sheet. Rather than guess silently, the questions are stated here explicitly and the reconstruction is "
        "disclosed in the README, the dashboard method section and the answers table. Each answer cites its query block (Q1\u2013Q12); "
        "companion blocks are numbered Q5b, Q6b, Q7b, Q7c, Q8b, Q9b and Q11b.",
    ], kind="slate"))
    s.append(gap(7))
    rows = [["Q", "Reconstructed question", "Answer (from the cleaned data)", "Headline metric \u00b7 value"]]
    for i in range(1, 13):
        q = f"Q{i}"
        a = ANS_D[q]
        rows.append([
            f"<b>{q}</b>",
            f"<b>{esc(rs_clean(a['question']))}</b>",
            esc(rs_clean(a["answer"])),
            f"<b>{esc(rs_clean(a['headline_value']))}</b><br/><font color='#64748b'>{esc(rs_clean(a['headline_metric']))}</font>",
        ])
    s.append(table(rows, widths=[0.82, 3.6, 9.43, 3.85], aligns=["C", "L", "L", "L"], pad_v=3.8))
    s.append(gap(8))

    # ---------------- selected output tables
    s.append(P("Selected query outputs", "H2"))

    # Q2 order profile
    s.append(P("Q2 \u00b7 What a night order looks like vs the daytime bands", "H3"))
    r2 = [["Hour band", "Orders", "AOV (\u20b9)", "Net GMV / order", "Discount / order", "Delivery fee / order", "Net revenue / order"]]
    for band in BANDS:
        d = Q2[band]
        r2.append([BAND_LABELS[band], inum(d["orders"]), inr(d["aov_gmv"], 2), inr(d["avg_net_gmv_after_refunds"], 2),
                   inr(d["avg_discount"], 2), inr(d["avg_delivery_fee"], 2), inr(d["net_revenue_per_order"], 2)])
    s.append(table(r2, widths=[2.8, 1.7, 1.8, 2.5, 2.5, 2.9, 3.0], aligns=["L", "R", "R", "R", "R", "R", "R"],
                   row_styles={1: {"bg": RED_TINT}}))
    s.append(gap(6))

    # Q6 / Q6b refunds & cancellations
    s.append(P("Q6 and Q6b \u00b7 Refunds and cancellations, night vs day (post-launch, delivered orders)", "H3"))
    r6 = [["Segment", "Delivered orders", "Refunded orders", "Refund rate", "Avg refund (\u20b9)", "Refunds (\u20b9 L)", "Net revenue lost (\u20b9 L)",
           "Attempted orders", "Cancelled", "Cancellation rate"]]
    for flag, label in [(False, "Day"), (True, "Night 00\u201304")]:
        d = Q6[flag]
        c = Q6B[flag]
        r6.append([label, inum(d["delivered_orders"]), inum(d["refunded_orders"]), pct(d["refund_rate_pct"], 2),
                   inr(d["avg_refund_amount"], 2), inr(d["refunds_lakh"], 2), inr(d["net_revenue_lost_to_refunds_lakh"], 2),
                   inum(c["attempted_orders"]), inum(c["cancelled_orders"]), pct(c["cancellation_rate_pct"], 2)])
    s.append(table(r6, widths=[2.2, 1.65, 1.6, 1.45, 1.7, 1.6, 2.05, 1.8, 1.65, 1.95], aligns=["L"] + ["R"] * 9,
                   row_styles={2: {"bg": RED_TINT}}))
    s.append(gap(6))

    # Q7 / Q7b SLA
    s.append(P("Q7, Q7b and Q7c \u00b7 On-time performance and lateness vs refunds", "H3"))
    r7 = [["Hour band", "Orders", "On-time %", "Avg delivered (min)", "Promise (min)", "Refund rate"]]
    for band in BANDS:
        d = Q7[band]
        r7.append([BAND_LABELS[band], inum(d["orders"]), pct(d["on_time_pct"], 1), inum(d["avg_delivered_minutes"], 1),
                   inum(d["promised_minutes"], 0), pct(d["refund_rate_pct"], 2)])
    s.append(table(r7, widths=[3.0, 2.4, 2.5, 3.4, 2.7, 3.7], aligns=["L", "R", "R", "R", "R", "R"], row_styles={1: {"bg": RED_TINT}}))
    s.append(gap(4))
    r7b = [["Lateness (all delivered orders)", "Orders", "Refund rate", "Night-city on-time (Q7c)", "Night orders", "On-time %", "Avg minutes"]]
    cities = {r["city"]: r for r in SQL["Q7c"]}
    lat = SQL["Q7b"]
    city_order = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]
    for i, d in enumerate(lat):
        co = cities[city_order[i]]
        r7b.append([d["lateness"], inum(d["orders"]), pct(d["refund_rate_pct"], 2), co["city"], inum(co["night_orders"]),
                    pct(co["on_time_pct"], 1), inum(co["avg_delivered_minutes"], 1)])
    s.append(table(r7b, widths=[4.3, 1.9, 2.2, 3.0, 2.2, 1.9, 2.2], aligns=["L", "R", "R", "L", "R", "R", "R"]))
    s.append(gap(6))

    # Q8 promo
    s.append(P("Q8 and Q8b \u00b7 Discounts: NIGHT15 is the only night promo and does not lift AOV", "H3"))
    r8 = [["Segment", "Orders", "Discounted orders", "% of orders", "Avg discount when used", "Discount spend (\u20b9 L)", "% of GMV", "% from NIGHT15",
           "NIGHT15 AOV", "No-promo AOV"]]
    q8b = {r["promo_code"]: r for r in SQL["Q8b"]}
    for flag, label in [(False, "Day"), (True, "Night 00\u201304")]:
        d = Q8[flag]
        r8.append([label, inum(d["orders"]), inum(d["discounted_orders"]), pct(d["pct_orders_discounted"], 1), inr(d["avg_discount_when_used"], 2),
                   inr(d["discount_spend_lakh"], 2), pct(d["discount_pct_of_gmv"], 2), pct(d["pct_discount_from_NIGHT15"], 0),
                   inr(q8b["NIGHT15"]["aov"], 2) if flag else "\u2014", inr(q8b["NONE"]["aov"], 2) if flag else "\u2014"])
    s.append(table(r8, widths=[2.0, 1.55, 1.7, 1.45, 2.1, 1.9, 1.45, 1.7, 1.75, 1.75], aligns=["L"] + ["R"] * 9,
                   row_styles={2: {"bg": RED_TINT}}))
    s.append(gap(6))

    # Q9 retention
    s.append(P("Q9 and Q9b \u00b7 Who orders at night? 8,968 night users are heavier, but they already were", "H3"))
    r9 = [["Segment", "Customers", "Avg orders (8 wks)", "Avg orders / week", "Repeat rate", "Avg night orders", "Active days / wk",
           "Avg GMV (8 wks)", "Returned in a later week"]]
    q9b = SQL["Q9b"][0]
    for seg, label in [("day-only users", "Day-only users"), ("night users", "Night users")]:
        d = Q9[seg]
        r9.append([label, inum(d["customers"]), inum(d["avg_orders_in_8_weeks"], 2), inum(d["avg_orders_per_week"], 2),
                   pct(d["repeat_rate_pct"], 1), inum(d["avg_night_orders"], 2) if seg == "night users" else "\u2014",
                   inum(d["avg_active_days"], 1), inr(d["avg_gmv_8w"], 0),
                   f"{inum(q9b['returned_in_later_week'])} ({pct(q9b['return_rate_pct'], 1)})" if seg == "night users" else "\u2014"])
    s.append(table(r9, widths=[2.3, 1.75, 1.8, 1.7, 1.45, 1.75, 1.65, 1.85, 3.45], aligns=["L"] + ["R"] * 8, row_styles={2: {"bg": RED_TINT}}))
    s.append(gap(6))

    # Q10 + Q11b
    s.append(P("Q10 and Q11b \u00b7 Experiment groups: conversion, frequency and contribution margin per assigned customer", "H3"))
    r10 = [["Group", "Customers", "Night buyers", "Trial conv.", "Night orders / cust.", "Orders / night-active", "Active weeks / cust.",
            "Night GMV / cust.", "Night CM / cust.", "Total CM / cust."]]
    for g, label in [("control", "Control (\u20b925 night fee)"), ("free_delivery", "Free delivery (\u20b90)")]:
        a, c = Q10[g], Q11B[g]
        r10.append([label, inum(a["customers"]), inum(a["customers_with_a_night_order"]), pct(a["night_conversion_pct"], 2),
                    inum(a["night_orders_per_customer"], 3), inum(a["night_orders_per_night_customer"], 3),
                    inum(a["night_active_weeks_per_customer"], 3), inr(a["night_gmv_per_customer"], 1),
                    inr(a["night_cm_per_customer"], 2), inr(c["total_cm_per_customer"], 2)])
    s.append(table(r10, widths=[2.55, 1.75, 1.5, 1.75, 1.6, 2.0, 1.8, 1.7, 1.55, 1.5], aligns=["L"] + ["R"] * 9))
    s.append(gap(4))
    r11 = [["Group", "Night orders", "AOV (\u20b9)", "Net revenue / order", "Fee / order", "CM before store / order", "CM / order", "Refund rate",
            "Night CM total (\u20b9 L)"]]
    for g, label in [("control", "Control (\u20b925 fee)"), ("free_delivery", "Free delivery (\u20b90)")]:
        d = Q11[g]
        r11.append([label, inum(d["night_orders"]), inr(d["aov"], 2), inr(d["net_revenue_po"], 2), inr(d["avg_delivery_fee"], 2),
                    inr(d["cm_before_store_po"], 2), inr(d["cm_per_order"], 2), pct(d["refund_rate_pct"], 2), inr(d["night_cm_total_lakh"], 2)])
    s.append(table(r11, widths=[2.9, 1.7, 1.65, 2.0, 1.6, 2.3, 1.7, 1.7, 2.1], aligns=["L"] + ["R"] * 8))
    s.append(P("Full inferential statistics (standard errors, 95% confidence intervals, p-values, CUPED, covariate-adjusted OLS, permutation test) are in "
               "section 04 and in <b>answers/experiment_results.json</b>.", "Small"))
    return s


# ====================================================================== EXPERIMENT
def _outcome_rows():
    O = E["outcomes"]
    rows = [["Outcome (per assigned customer, 8 weeks)", "Control", "Free delivery", "Difference [95% CI]", "Rel. lift", "p"]]

    def add(label, key, kind):
        d = O[key]
        if kind in ("pp", "rate"):
            c, t = d["rate_control"], d["rate_treat"]
        else:
            c, t = d["mean_control"], d["mean_treat"]
        diff, lo, hi, p, rel = d["diff"], d["ci_low"], d["ci_high"], d["p_value"], d["rel_lift_pct"]
        rel_s = pct(rel, 1, True) if not (kind == "money" and c < 0) else "n.m."
        if kind == "pp":
            rows.append([label, pct(c * 100, 2), pct(t * 100, 2), f"{pp(diff * 100)} [{pp(lo * 100)}, {pp(hi * 100)}]",
                         rel_s, pval(p)])
        elif kind == "rate":
            rows.append([label, pct(c * 100, 2), pct(t * 100, 2), f"{neg(diff * 100, 2, 'pp')} [{pp(lo * 100)}, {pp(hi * 100)}]",
                         rel_s, pval(p)])
        elif kind == "money":
            rows.append([label, inr(c, 2), inr(t, 2), f"{neg(diff, 2)} [{inr_s(lo)}, {inr_s(hi)}]", rel_s, pval(p)])
        else:
            rows.append([label, inum(c, 3), inum(t, 3), f"{neg(diff, 4, 'num')} [{inum(lo, 4)}, {inum(hi, 4)}]", rel_s, pval(p)])

    add("<b>Primary:</b> night trial conversion (\u22651 night order)", "night_trial_conversion", "pp")
    add("<b>Night orders per customer</b>", "night_orders_per_customer", "num")
    add("Any order conversion (night or day)", "any_order_conversion", "rate")
    add("Total orders per customer", "total_orders_per_customer", "num")
    add("Day orders per customer", "day_orders_per_customer", "num")
    add("Night GMV per customer (\u20b9)", "night_gmv_per_customer", "money")
    add("Night CM per customer (\u20b9)", "night_cm_per_customer", "money")
    add("Day CM per customer (\u20b9)", "day_cm_per_customer", "money")
    add("<b>Total CM per customer (\u20b9, night + day)</b>", "total_cm_per_customer", "money")
    add("Night orders per night-active customer", "night_orders_per_night_active_customer", "num")
    add("Night active weeks per customer", "night_active_weeks_per_customer", "num")
    return rows


def _order_rows():
    OL = E["order_level"]
    rows = [["Night order outcome (order level)", "Control (\u20b925)", "Free delivery (\u20b90)", "Difference [95% CI]", "p"]]

    def add(label, key, kind="money"):
        d = OL[key]
        if kind == "rate":
            rows.append([label, pct(d["rate_control"] * 100, 2), pct(d["rate_treat"] * 100, 2),
                         f"{neg(d['diff'] * 100, 2, 'pp')} [{pp(d['ci_low'] * 100)}, {pp(d['ci_high'] * 100)}]", pval(d["p_value"])])
        else:
            rows.append([label, inr(d["control_mean"], 2), inr(d["treat_mean"], 2),
                         f"{neg(d['diff'], 2)} [{inr_s(d['ci_low'])}, {inr_s(d['ci_high'])}]", pval(d["p"])])

    add("AOV (GMV)", "gmv")
    add("Net GMV after refunds", "net_gmv")
    add("Discount", "discount")
    add("Delivery fee", "delivery_fee")
    add("Net revenue", "net_revenue")
    add("CM before store", "cm_before_store")
    add("Store cost", "store_cost")
    add("<b>Contribution margin per order</b>", "cm")
    add("Refund rate", "refund_rate", "rate")
    return rows


def _novelty_rows():
    rows = [["Week", "Control orders", "Free orders", "Lift %", "Diff orders / customer [95% CI]", "Free CM / cust.", "Control CM / cust.", "p"]]
    for w in E["weekly"]:
        od = w["orders_per_customer_diff"]
        od_txt = "0.000" if abs(od) < 0.0005 else (("+" if od > 0 else "\u2212") + f"{abs(od):.4f}")
        rows.append([
            f"W{w['exp_week']}", inum(w["night_orders_c"]), inum(w["night_orders_t"]), pct(w["night_orders_lift_pct"], 1, True),
            f"{od_txt} [{inum(w['orders_ci_low'], 4)}, {inum(w['orders_ci_high'], 4)}]",
            inr(w["cm_per_customer_t"], 2), inr(w["cm_per_customer_c"], 2), pval(w["orders_p"]),
        ])
    return rows


def sec_experiment():
    O = E["outcomes"]
    s = section_page("Free delivery bought a temporary frequency bump at \u20b925 an order", "04 \u00b7 Experiment readout (M4)",
                     "Zippto randomised 42,000 existing customers before the 28 September launch: 20,902 saw the \u20b925 night delivery fee "
                     "(control) and 21,098 saw free delivery (\u20b90). Daytime delivery cost \u20b915 in both arms. Over eight weeks free delivery "
                     "did not grow the night-buyer base; it made existing night buyers order more often for a few weeks, and it cut contribution "
                     "margin on every one of those orders.")
    s.append(kpi_strip([
        ("+14.9%", "Night orders / customer", "0.747 vs 0.650; diff +0.0966 [0.0670, 0.1262]", "#0d9488"),
        ("+0.35 pp", "Night trial conversion", "21.53% vs 21.18%; CI \u22120.43 to +1.14 pp, p 0.377 (n.s.)", "#0f172a"),
        ("\u2212\u20b924.57", "CM per night order", "from \u2212\u20b911.17 to \u2212\u20b935.74; cluster-robust p < 0.0001", "#dc2626"),
        ("\u2212\u20b914.45", "Total CM / customer, 8 wks", "CI \u221220.58 to \u22128.31; night CM \u2212\u20b919.43, day CM +₹4.98 (n.s.)", "#dc2626"),
    ]))
    s.append(gap(8))
    s.append(P("Design, estimand and checks", "H2"))
    s.append(P(
        "All 42,000 customers were assigned before night launched and analysed as randomised (intent-to-treat). Weekly outcomes use the full "
        "42,000 \u00d7 8 customer-week panel with zeros for non-ordering weeks, clustered by customer; order-level money outcomes use customer-cluster "
        "robust standard errors. The primary outcome is night trial conversion (\u22651 night order in 8 weeks). Secondary outcomes are night order "
        "frequency, total and day orders, night GMV, night/day/total CM per assigned customer, orders per night-active customer and active weeks. "
        "Order-level outcomes are AOV, net revenue, costs and CM per night order.", "BodyJust"))
    chk = [
        ["Check", "Result", "Verdict"],
        ["Sample-ratio mismatch (SRM)", f"20,902 control vs 21,098 free; expected 21,000 each; \u03c7\u00b2 = {E['srm']['chi2']:.2f}, p = {pval(E['srm']['p_value'])}", "Pass"],
        ["City mix", f"Bengaluru 7,119 / 7,255 \u00b7 Mumbai 6,254 / 6,387 \u00b7 Gurugram 3,798 / 3,729 \u00b7 Hyderabad 3,731 / 3,727; \u03c7\u00b2 p = {pval(E['city_balance']['p_value'])}", "Pass"],
        ["Fee compliance (manipulation)", "At night: control 13,589 orders, 0% zero-fee, mean fee \u20b925.00; free 15,754 orders, 100% zero-fee, mean fee \u20b90.00. Day: 71,512 vs 72,871 orders, 0% zero-fee, mean fee \u20b915.00 both arms.", "Pass"],
        ["Power for trial conversion", f"Baseline 21.18%; minimum detectable effect (80% power, 5% two-sided) = {E['mde_conv_pp']:.2f} pp. Observed +0.35 pp is below MDE.", "Underpowered for small trial effects"],
        ["Power for night frequency", f"SD {E['robustness']['power']['sd_night_orders']:.2f}; MDE {E['robustness']['power']['mde_night_orders_per_customer']:.4f} orders/customer. Observed +0.0966.", "Well powered"],
    ]
    s.append(table(chk, widths=[3.6, 11.5, 2.6], aligns=["L", "L", "L"]))
    s.append(gap(4))
    bal = [["Covariate (pre-launch)", "Control", "Free", "Difference", "SMD", "p"]]
    for d in E["balance"]:
        if "AOV" in d["covariate"]:
            bal.append([d["covariate"].replace("(Rs)", "(\u20b9)"), inr(d["control_mean"], 2), inr(d["treat_mean"], 2), inr_s(d["diff"], 2), inum(d["smd"], 3), pval(d["p_value"])])
        elif "Ordered" in d["covariate"]:
            bal.append([d["covariate"].replace("(Rs)", "(\u20b9)"), pct(d["control_mean"] * 100, 1), pct(d["treat_mean"] * 100, 1), pp(d["diff"] * 100, 2),
                        inum(d["smd"], 3), pval(d["p_value"])])
        else:
            bal.append([d["covariate"].replace("(Rs)", "(\u20b9)"), inum(d["control_mean"], 2), inum(d["treat_mean"], 2), inr_s(d["diff"], 2) if "AOV" in d["covariate"] else inum(d["diff"], 2),
                        inum(d["smd"], 3), pval(d["p_value"])])
    s.append(table(bal, widths=[6.2, 2.4, 2.4, 2.5, 1.9, 2.3], aligns=["L", "R", "R", "R", "R", "R"]))
    s.append(P("All four pre-period covariates have |SMD| < 0.05. Two are nominally significant because n = 42,000 makes tiny differences detectable "
               "(any pre-order +1.0 pp; tenure \u22123 days); CUPED and covariate-adjusted estimates are unchanged (robustness table below).", "Caption"))
    s.append(gap(4))
    s.append(P("Intent-to-treat outcomes (customer level, 8 weeks, n = 20,902 control / 21,098 free)", "H2"))
    s.append(table(_outcome_rows(), widths=[4.9, 1.7, 1.9, 4.6, 1.6, 1.4], aligns=["L", "R", "R", "L", "R", "R"], pad_v=2.6))
    s.append(P("p-values from two-sided Welch tests; CIs are 95%. \u201cRel. lift\u201d is the difference divided by the control mean. Rows stored as "
               "p = 0.0 in experiment_results.json are shown as <0.0001. Customer-cluster SEs for order-level outcomes; customer-cluster SEs for "
               "customer-level outcomes are almost identical to Welch SEs because assignment is at customer level.", "Caption"))
    s.append(gap(5))
    s.append(P("Order-level economics: the \u20b925 fee is the whole story", "H2"))
    s.append(table(_order_rows(), widths=[5.2, 2.2, 2.4, 5.4, 1.4], aligns=["L", "R", "R", "L", "R"], pad_v=2.6))
    s.append(P("Mechanism: the delivery fee falls \u20b925.00 and nothing else moves enough to compensate. AOV rises only \u20b90.99 (p = 0.708), so "
               "net revenue falls \u20b924.70; AOV winsorised difference is +\u20b90.73 (p = 0.775). Refund rate is unchanged (+0.13 pp, p = 0.599). "
               "Store cost per order is unchanged (\u2212\u20b90.13, p = 0.816) because the \u20b92,300 is spread across all orders at that store-night. "
               "Contribution margin per order falls \u20b924.57, of which \u2248\u20b90.43 is recovered through the 22% commission on slightly larger baskets.",
               "Caption"))
    s.append(callout("Free delivery would have needed roughly +72% more night orders just to stand still", [
        "Before store cost, control night orders contribute \u20b959.13 and free-delivery orders \u20b934.43. To hold total night CM before store cost "
        "constant, the free arm would have to generate 59.13 / 34.43 = <b>1.72\u00d7</b> the orders \u2014 a <b>+71.7%</b> lift. It delivered <b>+14.9%</b> "
        "over 8 weeks, falling to roughly +0.9% by week 8. After store cost the free arm loses \u20b935.74 per order on 15,754 orders (\u2212\u20b95.63 L) "
        "versus \u2212\u20b911.17 on 13,589 control orders (\u2212\u20b91.52 L). The experiment is not a close call.",
    ], kind="teal"))
    s.append(KeepTogether([P("Novelty: the lift faded week by week; the cost did not", "H2")] + figure("chart_experiment_novelty.png", 17.0,
                    "Figure 2. Left: weekly difference in night orders per customer (free \u2212 control) with 95% CIs, full assigned-customer panel. "
                    "Right: night CM per assigned customer by week in each arm. W1\u2013W8 = 28 Sep \u2013 22 Nov 2026.")))
    s.append(table(_novelty_rows(), widths=[1.0, 1.95, 1.85, 1.55, 4.45, 1.95, 2.15, 1.45], aligns=["C", "R", "R", "R", "L", "R", "R", "R"], pad_v=2.5))
    tr = E["trend"]
    s.append(P(
        f"Trend in the weekly difference: {tr['coef']:.5f} orders/customer/week (95% CI {tr['ci_low']:.5f} to {tr['ci_high']:.5f}, "
        f"p \u2248 5.4\u00d710<super>\u221214</super>). The W1\u2013W2 average difference is +{E['w1_w2_avg']:.4f} vs +{E['w7_w8_avg']:.4f} in W7\u2013W8; "
        f"joint test W1\u2013W6 p \u2248 2.2\u00d710<super>\u221217</super>. Free-arm orders fall from 2,287 in W1 to 1,777 in W8 while control rises from 1,659 to "
        f"1,761: by W8 the arms run at the same rate. Weekly trial-conversion lift falls from +1.96 pp (CI 1.46 to 2.47) in W1 to \u22120.24 pp "
        f"(\u22120.73 to +0.25) in W8. Meanwhile free-arm night CM per customer stays between \u2212\u20b93.21 and \u2212\u20b93.43 every week, versus "
        f"\u2212\u20b90.59 to \u2212\u20b91.13 in control. Evidence of a novelty effect is overwhelming; there is no sign of a durable frequency gain.", "BodyJust"))
    s.append(gap(4))
    s.append(P("Robustness: alternative estimators and data choices", "H2"))
    rb = E["robustness"]
    adj = E["adjusted"]
    cup = E["cuped"]
    rob = [
        ["Check", "Result", "Read"],
        ["CUPED (pre-period orders as covariate, \u03b8 = 0.0042)", f"Night orders/cust. diff {cup['diff']:.4f} [CI {cup['ci_low']:.4f}, {cup['ci_high']:.4f}] vs raw 0.0966", "Unchanged"],
        ["OLS with city, pre-orders, pre-AOV, tenure", f"Night orders +{adj['night_orders']['coef']:.4f} (p<0.0001); total CM {inr_s(adj['total_cm']['coef'])} (p<0.0001); day orders +{adj['day_orders']['coef']:.4f} (p={pval(adj['day_orders']['p'])})", "Same answer"],
        ["Pre-active customers only (ordered before launch)", f"+{rb['pre_active_customers']['diff']:.4f} [CI {rb['pre_active_customers']['ci_low']:.4f}, {rb['pre_active_customers']['ci_high']:.4f}], p {pval(rb['pre_active_customers']['p_value'])}", "Not driven by inactive customers"],
        ["AOV winsorised (1%/99%)", f"Diff +{inr(rb['aov_winsorised']['diff'], 2)} [CI {inr_s(rb['aov_winsorised']['ci_low'])}, {inr_s(rb['aov_winsorised']['ci_high'])}], p {pval(rb['aov_winsorised']['p'])}", "Null AOV not outlier-driven"],
        ["Permutation test (2,000 re-randomisations of arm labels)", f"Observed diff {rb['permutation_test']['observed_diff']:.4f}; {rb['permutation_test']['n_permutations']} permutations, none as large", "p < 0.0005"],
        ["Raw uncleaned data (no TZ fix, no dedupe, refunds left as rows)", f"Night orders/cust. lift +{rb['raw_uncleaned_night_orders_per_customer']['lift_pct']:.1f}% (control {rb['raw_uncleaned_night_orders_per_customer']['control']:.3f}, free {rb['raw_uncleaned_night_orders_per_customer']['treat']:.3f}) vs +14.9% clean", "Dirty data understates, not creates, the effect"],
    ]
    s.append(table(rob, widths=[4.8, 9.7, 3.2], aligns=["L", "L", "L"], pad_v=2.8))
    s.append(gap(6))
    return s


def sec_experiment_could_be_wrong():
    s = []
    first_callout = callout("What holds up", [
        "\u2022 <b>Randomisation and compliance.</b> SRM p = 0.339; city mix p = 0.492; all |SMD| < 0.05; 100% of free-arm night orders paid \u20b90 "
        "and 0% of control night orders did; daytime fee was \u20b915 in both arms.",
        "\u2022 <b>The margin result is large, precise and mechanical.</b> CM/order \u2212\u20b924.57 (95% CI \u2212\u20b926.15 to \u2212\u20b922.99; "
        "cluster-robust p \u2248 10<super>\u2212203</super>), total CM/customer \u2212\u20b914.45 (CI \u221220.58 to \u22128.31, p < 0.001). It is almost "
        "exactly the \u20b925 fee given up, minus \u20b90.43 of extra commission from a slightly larger basket.",
        "\u2022 <b>Every alternative estimator agrees.</b> CUPED 0.0966, OLS 0.0968, pre-active-only +0.0831, permutation p < 0.001, winsorised "
        "AOV null, raw uncleaned data +10.6% vs clean +14.9%. The cleaning choices do not manufacture the result.",
        "\u2022 <b>The frequency lift has the shape of novelty, not habit.</b> W1 +0.0290 orders/customer, W8 \u22120.00002; trend p \u2248 5\u00d710<super>\u221214</super>; "
        "by W8 both arms order at the same weekly rate while the per-order loss is unchanged.",
    ], kind="teal")
    s.append(KeepTogether([P("Could the experiment result be wrong?", "H2"), first_callout]))
    s.append(gap(5))
    s.append(callout("What could still be wrong \u2014 and why it does not flip the decision", [
        "\u2022 <b>No pre-period night baseline.</b> Night launched with the experiment, so there is no night difference-in-differences or pre-trend "
        "test. Substitutes: city and pre-period order balance, the manipulation check, and the fact that trial conversion and AOV are flat.",
        "\u2022 <b>Trial conversion is underpowered.</b> MDE 1.12 pp vs observed +0.35 pp (CI \u22120.43 to +1.14 pp). A small new-buyer effect is not "
        "excluded, but even the top of the CI is 1.14 pp; a new night buyer would need to generate far more than \u20b9150 of CM to offset the "
        "\u2212\u20b919.43 per-customer night CM loss, and AOV and day orders show no such response.",
        "\u2022 <b>Eight-week window.</b> We cannot rule out a slow habit that appears after week 8. But the benefit has already reached zero by week 8 "
        "while the cost is immediate and linear. A longer holdout would be the right next experiment if management wants to bet on a slow habit.",
        "\u2022 <b>Day halo cannot rescue it.</b> The most favourable day-CM point estimate is +₹4.98/customer (CI \u22120.99 to +10.95, p = 0.102) against "
        "\u2212\u20b919.43 of night CM; even the upper 95% bound is barely half the night loss and not statistically distinguishable from zero.",
        "\u2022 <b>External validity.</b> The test ran on 42,000 existing customers, with 16 stores fixed and 100% fee compliance. New customers, "
        "store closures or partial compliance could behave differently. This is why the fee should be rolled out with weekly monitoring, and why the "
        "store scenario is a separate decision from the fee.",
        "\u2022 <b>No AOV benefit and no cost savings.</b> Store cost per order is unchanged because the \u20b92,300 is fixed per store-night; rider and "
        "packaging costs are unchanged. There is no hidden margin offset.",
    ], kind="amber"))
    s.append(gap(5))
    s.append(P("Verdict: the sign and rough size of the result are robust. The precise estimate is an 8-week intent-to-treat effect on existing "
               "customers whose frequency response faded; the total-CM confidence interval never crosses zero (\u2212\u20b920.58 to \u2212\u20b98.31). "
               "The main uncertainty for the business is not \u201cdid free delivery lose money in the test\u201d \u2014 it did \u2014 but whether the "
               "steady-state order base at a \u20b925 fee matches the control arm\u2019s observed run-rate (see the sensitivity below).", "BodyJust"))
    s.append(gap(5))
    return s


# ====================================================================== RECOMMENDATION
def sec_recommendation():
    s = section_page("Restore the fee, then make the night footprint earn its \u20b92,300 a night", "05 \u00b7 Recommendation and scenarios",
                     "Two decisions, in order: (1) stop paying customers \u20b925 to order at night \u2014 the experiment shows that is a direct "
                     "transfer with no durable volume return; (2) keep night where order density covers the \u20b92,300 store-night cost \u2014 all "
                     "four Bengaluru and all four Mumbai stores do at the \u20b925 fee; the eight Gurugram and Hyderabad stores do not.")
    sc = E["scenarios"]
    rows = [["Scenario (56 nights)", "Night orders", "GMV (\u20b9 L)", "Net revenue (\u20b9 L)", "CM (\u20b9 L)", "CM / order"]]
    labels = ["A. Status quo \u2014 free delivery for half the customers, all 4 cities",
              "B. Charge \u20b925 to everyone, all 4 cities",
              "C. Charge \u20b925 + exit Gurugram and Hyderabad at night (Bengaluru + Mumbai only)",
              "D. Gurugram + Hyderabad night P&amp;L under status quo (subset of A)"]
    for i in range(4):
        d = sc[i]
        rows.append([labels[i], inum(d["orders"]), inum(d["gmv"] / 1e5, 2), inum(d["net_revenue"] / 1e5, 2), neg(d["cm"] / 1e5, 2), neg(d["cm_per_order"], 2)])
    s.append(table(rows, widths=[7.2, 1.6, 1.8, 2.2, 2.3, 2.6], aligns=["L", "R", "R", "R", "R", "R"], row_styles={3: {"bg": TEAL_TINT}, 4: {"bg": RED_TINT}}))
    s.append(P("Scenario E in experiment_scenarios.csv equals C (Bengaluru + Mumbai at \u20b925). Scenarios are mechanical re-pricing: observed "
               "orders are held constant, free-arm orders are priced at \u20b925 (B, C), and Gurugram/Hyderabad orders and their 8 stores\u2019 cost are "
               "removed (C). They are not demand forecasts.", "Caption"))
    s.append(gap(4))
    s.append(callout("Steady-state sensitivity \u2014 the honest range for the fee + footprint scenario", [
        "The free arm\u2019s extra frequency was novelty and had faded to ~0 by week 8. If all 42,000 customers instead settle at the control "
        "arm\u2019s observed ordering rate (13,589 night orders / 20,902 control customers = 0.650/customer over 8 weeks), total night orders at a "
        "\u20b925 fee would be \u2248 27,305 instead of 29,343, and the experiment gives no reason to expect the free-arm extra orders to persist at "
        "\u20b925. On that steady-state base:",
        "\u2022 <b>Fee only, 4 cities:</b> \u2248 27,305 orders \u00d7 \u20b959.13 CM before store \u2212 \u20b920.61 L store cost = <b>\u2212\u20b94.46 L</b> "
        "(vs \u2212\u20b97.15 L status quo: a \u2248\u20b92.7 L improvement).",
        "\u2022 <b>Fee + Bengaluru/Mumbai only:</b> \u2248 17,678 orders \u00d7 \u20b958.88 \u2212 \u20b910.30 L store cost = <b>+\u20b90.11 L</b> "
        "(roughly break-even; vs \u2212\u20b97.15 L status quo: a \u2248\u20b97.3 L improvement).",
        "So the decision is robust to whether the novelty orders persist: the mechanical scenario gives <b>+\u20b90.98 L</b> on 19,043 orders; the "
        "conservative steady-state gives <b>+\u20b90.11 L</b>. Either way, exiting Gurugram and Hyderabad and restoring the fee improves 56-night night "
        "CM by roughly <b>\u20b97\u20138 L</b> versus today. The one number not to quote without the other is \u201c+\u20b90.98 L\u201d.",
    ], kind="amber"))
    s.append(gap(5))
    s.append(P("Action plan", "H2"))
    actions = [
        ["#", "Action", "Why / evidence", "What to watch"],
        ["1", "<b>End free night delivery; restore the \u20b925 night fee for all customers</b> from the next full week.",
         "Free delivery cut CM by \u20b924.57/order and total CM by \u20b914.45/customer; the frequency lift faded to ~0 by W8. Control customers already paid \u20b925 at 0.650 night orders/customer.",
         "Weekly night orders, trial conversion, AOV, fee compliance (target 100%) and night CM/customer for 4\u20138 weeks."],
        ["2", "<b>Keep the 8 Bengaluru and Mumbai stores at night.</b>",
         "All 8 clear break-even at the \u20b925 fee (SBEN01 +₹10.30 \u2026 SMUM00 +₹0.54/order); control CM is +\u20b97.57 (BLR) and +\u20b91.33 (MUM).",
         "Store-level CM and orders/store-night vs 37\u201341 break-even; watch SMUM00/SMUM03, which are marginal."],
        ["3", "<b>Fix density or pause night in the 8 Gurugram and Hyderabad stores.</b>",
         "22\u201324 orders/store-night vs 37\u201341 break-even at \u20b925; \u2212\u20b936.66 to \u2212\u20b945.52/order even with the fee; status-quo subset loses \u2212\u20b95.57 L.",
         "Pilot consolidation into fewer night stores or a clean pause; track any daytime spillover from affected customers and staff implications."],
        ["4", "<b>Keep NIGHT15 for now; review after the fee change.</b>",
         "18.1% of night orders, \u20b93.18 L = 2.28% of night GMV; does not lift AOV (\u20b9472.33 vs \u20b9475.68). Not the cause of losses.",
         "Promo share and AOV after the fee is restored; retire if it does not show a retention or basket benefit."],
        ["5", "<b>Investigate the night refund and cancellation gap separately.</b>",
         "Refunds 4.62% vs 2.99% day; cancellations 4.10% vs 2.49% day; refunds are flat across lateness buckets (3.35% on-time vs 3.01% >5 min late), so not an SLA problem.",
         "Refund reasons, store/rider quality, payment failures; \u2212\u20b93.79 L refunds and \u2212\u20b90.83 L net revenue in 56 nights."],
    ]
    s.append(table(actions, widths=[0.55, 3.9, 7.1, 6.15], aligns=["C", "L", "L", "L"], pad_v=3.0))
    s.append(gap(6))
    s.extend(figure("chart_scenarios.png", 16.2,
                    "Figure 3. Night contribution margin over 56 nights under the mechanical scenarios. Scenario C uses the observed 19,043 "
                    "Bengaluru/Mumbai night orders at \u20b925; the steady-state sensitivity above gives +\u20b90.11 L on 17,678 orders."))
    s.append(P("Guardrails and decision triggers", "H2"))
    s.extend(bullets([
        "<b>Roll out the fee first, alone, and measure.</b> The experiment ran with the fee changing at launch; a live rollout should be monitored "
        "weekly. If night orders in Bengaluru/Mumbai fall by more than ~15% vs the control run-rate for two consecutive weeks (beyond the ~15% "
        "novelty gap already seen between arms), revisit before touching store footprint.",
        "<b>Treat the store exit as a pilot before it is permanent.</b> Pause or consolidate Gurugram/Hyderabad night on a fixed date, keep the "
        "stores\u2019 daytime business, and evaluate night CM plus any day-order change after 4 weeks. The \u20b92,300 store-night cost is avoidable only "
        "if night actually stops; the experiment shows no day halo to lose (day orders +0.033, p = 0.275; day CM +\u20b94.98, p = 0.102).",
        "<b>Do not fund night with discounts or free delivery.</b> NIGHT15 is small and AOV-neutral; free delivery is a \u20b925/order transfer. "
        "If a promotional test is wanted later, test a minimum-basket fee waiver (e.g. free delivery above a basket threshold) rather than a blanket zero fee "
        "\u2014 no AOV lift was observed at \u20b90 fee, so any such test must measure basket lift explicitly.",
        "<b>Watch the fixed-cost assumption.</b> If the \u20b92,300 per store-night is not truly avoidable (e.g. staff already on shift), the case for "
        "pausing stores weakens, though the fee restoration case does not depend on it (it saves ~\u20b94 L directly).",
    ]))
    return s
