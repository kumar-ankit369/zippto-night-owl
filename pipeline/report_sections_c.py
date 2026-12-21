"""Report part C: bonus analyses (day halo, forecast, ask-the-data), AI judgment, limits, appendix."""
from __future__ import annotations

from reportlab.platypus import KeepTogether

from report_common import *


def _n(x, d=3):
    """Signed number or em dash for NaN."""
    if x is None or (isinstance(x, float) and x != x):
        return "—"
    return ("+" if x > 0 else ("−" if x < 0 else "")) + inum(abs(x), d)


def _num(x, d=2):
    if x is None or (isinstance(x, float) and x != x):
        return "—"
    return inum(x, d)


# ====================================================================== BONUS
def sec_bonus():
    s = section_page("Three bonus questions: the day halo, the next four weeks, and asking the data yourself",
                     "06 · Bonus analyses",
                     "Three extras the brief invites: (1) do night users also spend more during the day, or are they simply "
                     "heavier customers? (2) what night demand should operations plan for over the next four weeks? "
                     "(3) an \u201cask the data\u201d interface that answers plain-English questions from the cleaned warehouse "
                     "without a cloud login.")
    s.append(P("6.1  Day halo \u2014 do night users order more during the day too?", "H2"))
    s.append(P(
        "Night users look like the best customers in the file: 8,968 of them average 6.71 orders in 8 weeks versus 3.97 for "
        "day-only users (repeat rate 98.0% vs 80.1%). The question is direction of causality. Eight observational cuts and two "
        "randomised cuts answer it. The observational tests first check whether night users were already different: they were "
        "\u2014 before night launched they placed +0.055 more day orders per customer than everyone else. Once that selection is "
        "removed (difference-in-differences, matching, customer fixed effects) the day halo is zero. The experiment is the "
        "cleanest test: free delivery raised night orders by 14.9% but moved day orders by only +0.033 per customer "
        "(95% CI \u22120.026 to +0.091, p = 0.275) and day CM by +₹4.98 (CI \u2212₹0.99 to +₹10.95, p = 0.102). "
        "Night demand is additive, not a gateway to extra daytime spend.", "BodyJust"))
    s.append(gap(3))
    rows = [["#", "Test", "Result", "95% CI", "p", "What it shows"]]
    row_bg = {}
    for i, h in enumerate(HALO):
        diff = h.get("diff", float("nan"))
        if diff == diff:
            res = _n(diff, 3 if abs(diff) < 1 else 2)
            ci = "—"
            if h.get("ci_low") == h.get("ci_low") and h.get("ci_low") is not None:
                ci = f"[{_n(h['ci_low'], 3)}, {_n(h['ci_high'], 3)}]"
            pv = pval(h.get("p_value")) if h.get("p_value") == h.get("p_value") else "—"
            if i == 9:
                res = inr_s(diff, 2)
                ci = f"[{inr_s(h['ci_low'], 2)}, {inr_s(h['ci_high'], 2)}]"
        else:
            nu, ot = h.get("night_users", float("nan")), h.get("others", float("nan"))
            if nu == nu:
                res = "Night users " + _n(nu, 3)
            else:
                res = "Others " + _n(ot, 3)
            ci, pv = "—", "—"
        test_label = esc(h["test"].split(". ", 1)[1] if ". " in h["test"] else h["test"]).replace("(Rs)", "(\u20b9)")
        read = esc(rs_clean(h["interpretation"]).replace("Rs ", "₹"))
        is_exp = i >= 8
        rows.append([f"<b>{i + 1}</b>", test_label, res, ci, pv, read])
        if is_exp:
            row_bg[i + 1] = {"bg": TEAL_TINT}
    s.append(table(rows, widths=[0.78, 4.1, 1.75, 2.25, 0.95, 7.87], aligns=["C", "L", "R", "C", "R", "L"],
                   pad_v=2.9, row_styles=row_bg))
    s.append(P("Rows 1\u20138 are observational comparisons of 8,968 night users with 33,032 other assigned customers; rows 9\u201310 are the "
               "causal intent-to-treat contrasts from the randomised free-delivery experiment (n = 20,902 control / 21,098 free). "
               "NaN values in the source appear as \u201c—\u201d. Source: <b>answers/halo_analysis.csv</b>.", "Caption"))
    s.append(callout("Day-halo verdict: no halo to lose", [
        "\u2022 <b>The night user is a high-value customer, but was one before night existed.</b> Selection explains the raw gap: "
        "future night users already placed +0.055 more day orders per customer in the 8 pre-launch weeks, and their day orders did not "
        "rise after launch (\u22120.015 orders).",
        "\u2022 <b>Causal test agrees.</b> Free delivery lifted night orders +14.9% and shifted day orders +0.033 (p = 0.275) and day CM "
        "+₹4.98 (p = 0.102). Even the upper 95% bound of day CM (+₹10.95) is far smaller than the \u2212₹19.43 night CM per customer "
        "the subsidy cost. Exiting Gurugram/Hyderabad at night would not put daytime demand at risk.",
    ], kind="teal"))
    s.append(gap(6))

    # ------------------------------------------------ forecast
    s.append(P("6.2  Four-week night-demand forecast (23 November \u2013 20 December 2026)", "H2"))
    s.append(P(
        "The forecast covers the 28 nights after the last observed night (22 November). It is built to answer the operational "
        "question \u201chow many night orders should we staff and provision for?\u201d given the <b>current</b> fee regime (free "
        "delivery still live). It deliberately uses a damped local trend rather than extrapolating the launch growth: weekly "
        "growth in weeks 1\u20133 was the free-delivery novelty, which the experiment shows had decayed to ~0 by week 8. The point "
        "forecast is <b>13,994 night orders over 4 weeks</b> (80% interval 13,632\u201314,363; 95% interval 13,441\u201314,564), "
        "about 3,498 a week or 500 a night, drifting \u22120.9% per week.", "BodyJust"))
    s.append(gap(3))
    s.extend(figure("chart_forecast.png", 17.2,
                    "Figure 4. Night orders per night, 19 Oct \u2013 22 Nov (solid teal; last 5 of 8 weeks shown) and the 28-night "
                    "forecast, 23 Nov \u2013 20 Dec (orange dashed), with 80%/95% prediction bands. The launch spike at 28 Sep is the "
                    "free-delivery experiment, not a seasonal effect."))
    fw = R["forecast_weekly"]
    tot = [r for r in fw if r["level"] == "Total"]
    frows = [["Period", "Forecast night orders", "80% interval", "95% interval"]]
    for r in tot:
        label = r["period"].replace(" (", "<br/>(") if r["period"].startswith("4-week") else r["period"].replace(" (", "<br/>(")
        frows.append([label, inum(r["forecast_orders"], 0),
                      f"{inum(r['lo80'], 0)} \u2013 {inum(r['hi80'], 0)}", f"{inum(r['lo95'], 0)} \u2013 {inum(r['hi95'], 0)}"])
    city_rows = [r for r in fw if r["period"].startswith("4-week") and r["level"] != "Total"]
    city_cell = "<br/>".join(f"{r['level']}: <b>{inum(r['forecast_orders'], 0)}</b> [{inum(r['lo95'], 0)}\u2013{inum(r['hi95'], 0)}]" for r in city_rows)
    s.append(table(frows, widths=[6.4, 3.4, 3.6, 4.3], aligns=["L", "R", "R", "R"],
                   row_styles={5: {"bg": TEAL_TINT}}, pad_v=3.2))
    s.append(P("4-week city totals (95% interval): " + city_cell + ". City forecasts are separate bottom-up models and sum to the "
               "total. Source: <b>answers/forecast_daily.csv</b> (28 nightly rows), <b>forecast_summary.csv</b>, <b>forecast_meta.json</b>.", "Caption"))
    s.append(gap(3))
    bt = FD_BT
    s.append(KeepTogether([P("Backtest and method", "H3"), P(
        f"<b>Method.</b> Level = mean of the last 4 weeks (26 Oct \u2013 22 Nov, 510.0 orders/night); multiplied by a day-of-week "
        f"factor estimated on the last 4 weeks (range 0.956\u20131.029; Wednesday highest, Thursday lowest) and a damped log-linear "
        f"trend fitted on the last 6 weeks (slope \u22120.879% per week, damping \u03c6 = 0.8). Bands come from a 20,000-path simulation "
        f"combining daily noise (\u03c3 = 5.5% in logs), level uncertainty (\u03c3 = 1.4%) and slope uncertainty (\u03c3 = 0.39 pp/week). "
        f"Backtest on a 4-week holdout (train to 8 Nov, test 9\u201322 Nov, 14 nights): <b>MAPE {bt['mape_pct']:.2f}%</b> vs "
        f"{bt['seasonal_naive_mape_pct']:.2f}% for a seasonal-naive benchmark and {bt['flat_mean_mape_pct']:.2f}% for the 4-week "
        f"flat mean; bias " + f"{bt['bias_orders_per_night']:+.1f}".replace("-", "\u2212") + " orders/night (\u2248\u22121.2%); daily 95% interval coverage "
        f"{bt['interval_95_coverage_daily']*100:.0f}%, 80% coverage {bt['interval_80_coverage_daily']*100:.0f}%. By city, "
        + ", ".join(f"{c['city']} {c['backtest_mape_pct']:.1f}%" for c in bt["city"]) + ".", "Body")]))
    s.append(gap(2))
    s.append(P("What the forecast does not know", "H3"))
    s.extend(bullets([
        "<b>Fee changes.</b> The forecast assumes the current (free-delivery) regime continues. If the ₹25 fee is restored on 23 November, "
        "expect a short-lived dip of up to ~5% for one to two weeks, then a return to roughly the control-arm run-rate — that is the "
        "planned scenario, not a base case to plan capacity around.",
        "<b>Holidays and promotions.</b> The window ends on 20 December and excludes Christmas week; no new promo or holiday effect is "
        "modelled. The NIGHT15 promo is already inside the baseline.",
        "<b>Fixed footprint.</b> Store count is held at 16 night-enabled stores. Pausing the eight Gurugram/Hyderabad stores would remove "
        "roughly 2,500 forecast orders from the total over four weeks (the city split above). Daily intervals are wide (about ±12%); "
        "four-week totals are tight (about ±4\u20135%), so plan staffing on weekly totals and cash on the interval.",
    ], style="BulletTight"))
    s.append(gap(6))

    # ------------------------------------------------ ask the data
    s.append(P("6.3  \u201cAsk the data\u201d \u2014 a grounded, offline chat inside the dashboard", "H2"))
    s.append(P(
        "The dashboard includes an <b>Ask the data</b> panel. A question typed in plain English is routed by a deterministic intent "
        "matcher to one of ~30 answer builders. Headline numbers (orders, GMV, AOV, margin, store cost, on-time, refunds, "
        "cancellations, discounts, repeat rate, by hour/city/store) are computed <b>live</b> in the browser from the same cleaned "
        "178,663 post-launch orders the charts use, and always over the <b>full</b> cleaned dataset \u2014 independent of the "
        "dashboard filters, so a filtered view can never produce a wrong \u201call orders\u201d answer. Experiment, day-halo, "
        "forecast and robustness answers come from the precomputed, validated JSON that also feeds this report. It recognises city "
        "and store codes (e.g. \u201chow is SBEN01 doing?\u201d), and it shows the assumptions behind an answer.", "BodyJust"))
    ex = [
        ["Question you can type", "What comes back (from the live data unless noted)"],
        ["\u201cAre night orders profitable?\u201d", "Night CM ₹\u221224.36/order and ₹\u22127.15 L over 56 nights; before store cost +₹45.87; break-even 50.1 orders blended."],
        ["\u201cWhat is the contribution margin of SBEN01?\u201d", "Store drill-down: orders, orders/store-night, CM before store, store cost/order, CM/order at the control fee, 56-night CM."],
        ["\u201cWhich city is best at night?\u201d", "City table with blended, control-fee and free-delivery CM per order; Bengaluru +₹7.57 control, Hyderabad \u2212₹40.42 control."],
        ["\u201cHow did free delivery do on margin?\u201d", "Experiment: CM/order \u2212₹24.57 (CI \u221226.15 to \u221222.99), total CM/customer \u2212₹14.45 (CI \u221220.58 to \u22128.31), trial conversion n.s."],
        ["\u201cCould the experiment be wrong?\u201d", "Robustness card: SRM, compliance, CUPED/OLS/permutation, underpowered conversion, novelty trend, no pre-period night baseline."],
        ["\u201cWhat will night demand be next month?\u201d", "Forecast: 13,994 orders (95% 13,441\u201314,564) with weekly and city split and backtest MAPE 3.29%."],
        ["\u201cWhy are night orders losing money?\u201d", "The bridge: net revenue ₹110.87 \u2212 rider ₹58 \u2212 packaging ₹7 \u2212 store ₹70.23 = \u2212₹24.36; low density (32.8 of 50.1 break-even) and half the orders on a ₹0 fee."],
        ["\u201cWhat are the risks?\u201d", "Demand dip after fee switch, GUR/HYD exit removes 8,724 orders, refunds 4.62% vs 2.99%, 8-week window, allocation assumptions, forecast excludes holidays."],
    ]
    s.append(table(ex, widths=[5.6, 12.1], aligns=["L", "L"], pad_v=2.9))
    s.append(P("Deliberately offline: no LLM API key, no network call, no cloud login, so the public dashboard works for anyone and "
               "cannot hallucinate a number. The trade-off is that the chat handles questions it has an answer builder for, rather than "
               "arbitrary new SQL; when it does not recognise a question it says so and suggests the closest topics. The router source is "
               "<b>docs/js/ask.js</b>; it was tested against 25+ prompts for routing and number agreement with this report.", "Caption"))
    return s


# ====================================================================== AI JUDGMENT
def sec_ai():
    s = section_page("Where AI helped, how every number was checked, and where the AI was wrong",
                     "07 · AI judgment (M7)",
                     "AI (an LLM coding assistant) was used heavily to build this project \u2014 for code, analysis design, charts, "
                     "the dashboard and drafting. That makes the checking the interesting part. Every number in this report was "
                     "recomputed at least twice by independent code paths, and one early AI conclusion was materially wrong and "
                     "had to be overturned.")
    s.append(P("Where AI helped", "H2"))
    help_rows = [
        ["Stage", "What the AI did", "Human / independent check"],
        ["Cleaning", "Drafted SQL to drop test orders, dedupe by order_id, resolve refund rows onto base orders, map city variants and fix the legacy UTC offset.",
         "Row counts reconciled at every step (340,249 \u2192 335,647 \u2192 316,981 delivered); invariants asserted in the warehouse build; refund matching 10,005/10,005."],
        ["Analysis design", "Proposed the unit-economics build-up, the 12-question reconstruction, the scenario grid and the estimator battery (ITT, CUPED, OLS, permutation, TWFE).",
         "Cost sheet definitions re-derived by hand; break-even 2,300 / 59.13 = 38.9 checked; scenario B reconciled as \u2212\u20b97.15 L + 25 \u00d7 15,754 = \u2212\u20b93.21 L."],
        ["Experiment", "Wrote the statsmodels/scipy readout: Welch tests with CIs, SRM/balance checks, manipulation check, weekly event study, trend test, power/MDE.",
         "Estimates cross-checked against a second implementation (order-level vs customer-level; CUPED vs OLS); permutation test with 2,000 relabellings; order-level CM reconciled to \u20b9 by hand."],
        ["Dashboard", "Built the static HTML/JS dashboard and the offline \u201cask the data\u201d router; generated the chart pack.",
         "Headless-browser test reconciles live JS totals to the warehouse (173,726 orders; GMV \u20b99,70,03,805.44; CM +\u20b974.74/order; night 29,343 / \u2212\u20b97.14,893.05); router tested on 25+ prompts."],
        ["Writing", "Drafted SQL comments, README, answers table, this report and the memo.",
         "Every figure traced to answers/results.json or experiment_results.json; charts drawn from the same files; arithmetic spot-checked (e.g. 136.99 L / 144,383 = +\u20b994.88)."],
    ]
    s.append(table(help_rows, widths=[2.0, 7.9, 7.8], aligns=["L", "L", "L"], pad_v=2.9))
    s.append(gap(5))
    s.append(P("How the checks work in practice", "H2"))
    s.extend(bullets([
        "<b>Three independent engines must agree.</b> DuckDB SQL writes the warehouse and answers (results.json); a separate pandas "
        "script runs the experiment (experiment_results.json); the dashboard recomputes orders, GMV, AOV, margin, store cost, refunds "
        "and SLA live in JavaScript from the raw cleaned rows (orders_bundle.js). A Node harness loads the bundle and asserts the browser "
        "aggregations equal the SQL: 173,726 delivered orders, \u20b99,70,03,805.44 GMV, +\u20b974.7418 CM/order overall, and "
        "29,343 night orders with \u2212\u20b97,14,893.05 CM.",
        "<b>Accounting identities are asserted, not assumed.</b> GMV + refunds = net GMV; net revenue = 22% \u00d7 (net GMV \u2212 discount) "
        "+ delivery fee; CM = net revenue \u2212 rider \u2212 packaging \u2212 store cost; store cost sums to exactly \u20b920,60,800 = "
        "896 store-nights \u00d7 \u20b92,300; experiment store cost per order averages to the allocated total; 42,000 assignments with zero "
        "duplicates; zero zero-fee orders outside the free arm at night; zero night orders before launch.",
        "<b>Statistical claims are re-run, not taken on trust.</b> SRM \u03c7\u00b2 = 0.91 (p = 0.339); permutation p &lt; 0.0005; CUPED 0.0966 vs "
        "unadjusted 0.0966 vs OLS 0.0968; Welch and cluster-robust standard errors give the same order-level CM p-value (p < 0.0001); "
        "the power calculation (MDE 1.12 pp for conversion) is stated against the observed +0.35 pp rather than hidden.",
        "<b>End-to-end reproducibility.</b> Every table, chart, dashboard bundle and PDF is regenerated by running the pipeline scripts "
        "in order from the raw CSVs; fixed random seeds (20,000 forecast paths, 2,000 permutations). The raw zip is untouched and excluded from git.",
    ], style="BulletTight"))
    s.append(gap(5))
    wrong_callout = callout("The store scorecard was wrong: it used free-delivery orders to judge the \u20b925 fee", [
        "<b>What the AI first produced.</b> An early store scorecard computed each store's average CM before store cost across "
        "<i>all</i> its night orders (control + free-delivery pooled), then subtracted store cost. It reported <b>7 of 16 stores "
        "profitable</b>, with SMUM03 at \u2212\u20b90.94/order; on that table, only four Bengaluru stores plus three Mumbai stores cleared "
        "break-even and Mumbai looked fragile.",
        "<b>Why it was wrong.</b> Half of the pooled night orders (10,245 of 19,043 in Bengaluru+Mumbai) existed only because those "
        "customers were randomised to \u20b90 delivery. Crediting the store P&amp;L with a \u20b925 fee those orders never paid, and "
        "letting their volume dilute the \u20b92,300 store-night cost, double-counts a subsidy that the experiment itself shows "
        "reduces CM by \u20b924.57 per order. The pooled table was answering \u201cwhat would this store earn if everyone paid \u20b925 "
        "and the free arm's orders stayed?\u201d \u2014 a counterfactual the experiment rejects \u2014 not \u201cwhat does this store "
        "earn under the \u20b925 fee?\u201d.",
        "<b>The correction.</b> The authoritative Q5b benchmarks each store-night on the average CM before store cost of its "
        "<i>control-arm</i> orders (customers actually paying \u20b925), then subtracts \u20b92,300 / total orders that store-night. "
        "Result: <b>8 of 16 stores clear break-even</b>; SMUM03 becomes <b>+\u20b91.90/order</b> (not \u2212\u20b90.94); SMUM00 +₹0.54; "
        "the 56-night totals for the eight Bengaluru/Mumbai stores are positive and the eight Gurugram/Hyderabad stores are \u2212\u20b936.66 "
        "to \u2212\u20b945.52 per order. The city conclusion (\u201ckeep all 8 Bengaluru/Mumbai stores, fix or pause all 8 "
        "Gurugram/Hyderabad stores\u201d) is unchanged, but the margin of safety at SMUM00/MUM03 and the store-level ranking were wrong.",
        "<b>How it was caught.</b> Cross-checking the dashboard store table against the SQL answer block; a smell test that the free "
        "arm should not be used to price a fee it never paid; and the order-level experiment result (fee \u2212\u20b925 \u2248 CM "
        "\u2212\u20b924.57). The fix is encoded in <b>sql/03_twelve_questions.sql (Q5b)</b> and replicated in the dashboard "
        "(<b>docs/js/experiment.js</b>, <b>ask.js</b>). A tempting \u201cpooled orders pay \u20b925\u201d variant still exists in "
        "exploratory notes; it is not used anywhere in this report.",
    ], kind="amber")
    s.append(KeepTogether([P("One place the AI was wrong \u2014 and how it was caught", "H2"), wrong_callout]))
    s.append(gap(4))
    s.append(P("Two smaller AI mistakes caught by the same checks", "H3"))
    s.extend(bullets([
        "<b>Event-study denominator.</b> The first weekly lift number was computed among customers who had ordered at least once, which "
        "inflated week-1 lift (0.0664 orders/customer). The assigned-customer panel is the right denominator; W1 is 0.0290 orders/customer "
        "(0.0863 vs 0.0794 per customer per week, +37.9% relative). The active-buyer view is reported separately in Q10.",
        "<b>Silent timestamp corruption in DuckDB.</b> <code>read_csv_auto</code> parsed mixed timestamps as TIMESTAMPTZ, so the string "
        "replacement meant to add +05:30 to legacy rows did not match and the timezone fix silently did nothing. Caught because the "
        "pre-launch night-order count did not drop to zero; fixed by ingesting timestamps as VARCHAR and casting explicitly. The audit "
        "assertion \u201c0 delivered night orders before launch\u201d now guards it.",
    ], style="BulletTight"))
    s.append(gap(4))
    s.append(callout("What this says about working with AI on an analysis", [
        "AI was fastest at breadth \u2014 writing the cleaning SQL, the estimator battery, the dashboard, the chart pack \u2014 and at "
        "keeping the whole project internally consistent. It was least reliable on <b>definitions</b>: who pays a fee, who belongs in a "
        "denominator, which customers a counterfactual applies to. Those errors are not arithmetic mistakes that a spreadsheet check "
        "catches; they are framing mistakes that produce plausible, polished, wrong tables. The defence is to write the definition down "
        "first, compute the headline number two independent ways, and treat every AI-produced table as a claim to be reconciled rather "
        "than a result to be pasted. The scorecard error survived until the definitions were challenged directly; it is included here "
        "because it changed a number a reader would have acted on (7 vs 8 stores, and the sign at SMUM03).",
    ], kind="slate"))
    return s


# ====================================================================== LIMITS & APPENDIX
def sec_limits():
    s = section_page("What this analysis does not prove, and what to do next", "08 · Limitations, appendix and reproduction",
                     "The headline is robust: night lost \u20b97.15 L in 56 nights, the fee giveaway cut margin on every order, and the "
                     "loss sits in eight low-density stores. The boundaries below say how far to lean on each number.")
    s.append(P("Limitations", "H2"))
    s.extend(bullets([
        "<b>Contribution margin is not profit.</b> It includes only the costs in the cost sheet: the 22% commission, the delivery fee, "
        "rider cost by hour, \u20b97 packaging and \u20b92,300 per store-night. There is no rent, staff cost, marketing, payment-gateway "
        "fee, app overhead, food cost or rider idle time; there is no items or basket table, so order-level economics below GMV cannot be "
        "audited, and there is no data on who funds NIGHT15.",
        "<b>The \u20b92,300 store-night cost is an allocation, and the store decision depends on it.</b> It is allocated evenly per "
        "delivered night order within a store-night, and every store-night had at least 10 orders. If that cost is not avoidable when "
        "night is paused (e.g. staff already on a shift), exiting the eight Gurugram/Hyderabad stores would forgo their pre-store "
        "contribution at the \u20b925 fee (\u2248\u20b96.11 L on 10,300 orders) with no saving, instead of saving \u20b910.30 L of store cost; "
        "the net gain from exiting would fall from +₹4.19 L to \u2212₹6.11 L. The case for restoring the \u20b925 fee (+\u20b93.94 L directly) "
        "does not depend on the store-cost assumption.",
        "<b>No pre-period night baseline and no visit funnel.</b> Night launched together with the experiment, so there is no "
        "difference-in-differences on night demand and no pre-trend test; balance is shown on daytime pre-period behaviour and city mix. "
        "Trial conversion is among 42,000 existing customers, not app visitors, and is underpowered for small effects (MDE 1.12 pp vs "
        "+0.35 pp observed).",
        "<b>The experiment is eight weeks long.</b> The frequency lift decayed to ~0.9% by week 8, but a slower habit effect after week 8 "
        "cannot be excluded. Conversely, a durable lift would have to be very large to repay the \u2212\u20b919.43 night CM per customer: "
        "at the free-arm \u20b934.43 CM before store cost, break-even needs ~72% more orders at a \u20b925 fee, and even against the "
        "\u20b90 fee the free arm lost more per order and per customer than control.",
        "<b>Observational analyses cannot fully rule out selection.</b> Q9 and the day-halo cuts are descriptive apart from the experiment; "
        "the DiD, matching and customer-fixed-effects designs all point to ~zero day halo, and future night users already ordered more "
        "in the day before launch, but unmeasured confounders (e.g. income, location) could remain.",
        "<b>Data-quality residuals.</b> Refund reason, cancellation reason and rider quality are absent, so the higher night refund rate "
        "(4.62% vs 2.99%) and cancellation rate (4.10% vs 2.49%) are quantified but not explained. Refunds are stamped exactly 6 hours "
        "after the order, which is used only for matching, never for timing. The 917 test rows were dropped (all \u20b91 GMV probes); the truncated "
        "57th night (23 Nov, 05:03 IST, 0 delivered orders) is excluded.",
        "<b>Forecast scope.</b> The 4-week forecast assumes the current fee regime, fixed 16-store footprint and no holiday effect "
        "(window ends 20 Dec), and is near \u201cflat at ~500/night\u201d with wide daily intervals; it is a capacity-planning baseline, not "
        "a prediction of the post-decision world.",
        "<b>Generalisability.</b> Four Indian metros, 16 stores, 42,000 assigned existing customers, September\u2013November 2026. "
        "New customers, other cities, weekends/holidays or partial fee compliance may respond differently.",
    ], style="BulletTight"))
    s.append(gap(4))
    s.append(callout("What would change the recommendation", [
        "\u2022 A large, durable new-buyer response (top of the trial-conversion CI is +1.14 pp; not shown; would need monitoring after "
        "the fee change).  \u2022 Evidence that day demand falls when night is paused in Gurugram/Hyderabad (the halo test says it "
        "should not).  \u2022 Evidence that the \u20b92,300 store-night cost is mostly sunk even when night stops (then keep more stores "
        "open, still charge \u20b925).  \u2022 A basket-size response to a fee waiver above a minimum order (not tested here; \u20b90 fee "
        "showed no AOV lift: +₹0.99, p = 0.708).",
    ], kind="amber"))
    s.append(gap(6))
    s.append(P("Requirement map \u2014 where each deliverable lives", "H2"))
    req = [
        ["Brief item", "Where", "Headline"],
        ["M1 Data quality", "§01 + answers/dq_audit.csv", "340,249 raw \u2192 316,981 delivered; 10 documented issues; 2,946 phantom night refunds avoided."],
        ["M2 Unit economics", "§02 + sql/02_unit_economics.sql + §03 Q3\u2013Q5b", "Night CM \u2212\u20b924.36/order (\u2212\u20b97.15 L); pre-store +₹45.87; break-even 50.1 blended / 38.9 at \u20b925."],
        ["M3 12 questions", "§03 + sql/03_twelve_questions.sql + answers/answers_table.md", "Reconstructed Q1\u2013Q12 plus 7 companion queries (Q5b, Q6b, Q7b, Q7c, Q8b, Q9b, Q11b)."],
        ["M4 Experiment readout", "§04 + pipeline/run_experiment.py + experiment_results.json", "Frequency +14.9%, CM/order \u2212\u20b924.57, total CM/customer \u2212\u20b914.45, novelty decays to ~0 by W8."],
        ["M5 Dashboard", link(DASH_URL, DASH), "Static interactive dashboard: 7 filters, KPI cards, 8 chart panels, store drill-down, DQ log, experiment cards, bonus views, ask-the-data."],
        ["M6 CFO memo", link(REPO_URL + "/blob/main/report/CFO_Memo_1page.pdf", "report/CFO_Memo_1page.pdf"), "One page: decision, three evidence blocks, risks and the ask."],
        ["M7 AI judgment", "§07 + README", "Where AI helped, how each number was checked, and the store-scorecard mistake (7/16 \u2192 8/16)."],
        ["Bonus", "§06 + docs/js/bonus.js + docs/js/ask.js", "Day halo (no), 4-week forecast (13,994 orders), grounded offline chat."],
    ]
    s.append(table(req, widths=[2.7, 5.5, 9.5], aligns=["L", "L", "L"], pad_v=2.7))
    return s


def sec_appendix():
    s = [Spacer(1, 18)]
    s += section("Appendix \u2014 full store scorecard, companion queries, glossary", "Appendix")
    # ---------------- Q5b full scorecard
    s.append(P("A1  Store scorecard at the \u20b925 control fee (Q5b, all 16 night stores, 56 nights)", "H2"))
    s.append(P(
        "Method: for each store-night, average CM before store cost over that night's <i>control-arm</i> orders (the customers who "
        "actually paid \u20b925); average that benchmark across the store's nights; subtract \u20b92,300 / average nightly orders at that "
        "store (all arms, since the cost is owed on every night the store opens). This is the counterfactual \u201ceveryone pays \u20b925\u201d "
        "at the observed footprint, without assuming the free arm's extra orders survive. Source: <b>sql/03_twelve_questions.sql (Q5b)</b>, "
        "replicated live in <b>docs/js/experiment.js</b>.", "Small"))
    q5b = SQL["Q5b"]
    q5b_sorted = sorted(q5b, key=lambda r: -r["cm_per_order_control_fee"])
    rows = [["Store", "City", "Night orders", "Orders / store-night", "CM before store (control, \u20b9)", "Break-even orders",
             "Store cost / order (\u20b9)", "CM / order at \u20b925 (\u20b9)", "56-night CM (\u20b9 L)"]]
    rb = {}
    for i, r in enumerate(q5b_sorted):
        rows.append([f"<b>{r['store_id']}</b>", r["city"], inum(r["night_orders"]), inum(r["orders_per_store_night"], 1),
                     inr(r["cm_before_store_control"], 2), inum(r["breakeven_orders_at_control_fee"], 1),
                     inr(r["night_store_cost_per_order"], 2), neg(r["cm_per_order_control_fee"], 2),
                     neg(r["store_night_cm_control_fee_lakh"], 2)])
        if r["cm_per_order_control_fee"] >= 0:
            rb[i + 1] = {"bg": TEAL_TINT}
    rows.append(["<b>16 stores</b>", "", inum(sum(r["night_orders"] for r in q5b)), inum(29343 / 896, 1), "", "", inr(70.23, 2),
                 neg(-24.36, 2) + " (status quo)", neg(-7.15, 2)])
    s.append(table(rows, widths=[1.5, 1.9, 1.55, 1.8, 2.25, 1.75, 1.9, 2.45, 2.3], aligns=["L", "L", "R", "R", "R", "R", "R", "R", "R"],
                   pad_v=2.5, row_styles=rb))
    s.append(P("Green rows clear break-even at the \u20b925 fee. \u201cStatus quo\u201d on the total row is the blended actual-fee result "
               "(\u2212\u20b924.36/order on 29,343 orders), shown for contrast with the control-fee column.", "Caption"))

    # ---------------- companion queries
    s.append(P("A2  Companion queries at a glance (the plausible variants of the 12 questions)", "H2"))
    comp = [["Q", "Question it covers", "Answer"]]
    for k, qq, aa in [
        ("Q5b", "Which stores clear break-even at the \u20b925 fee?", "8 of 16: all 4 Bengaluru (SBEN00 +₹6.49 to SBEN01 +₹10.30) and all 4 Mumbai (SMUM00 +₹0.54 to SMUM02 +₹3.32); all 4 Hyderabad (\u2212₹36.67 to \u2212₹43.28) and all 4 Gurugram (\u2212₹36.66 to \u2212₹45.52) do not."),
        ("Q6b", "Cancellation rate by segment", "Night 1,253 / 30,596 attempted = 4.10% vs day 3,684 / 148,067 = 2.49%. Cancelled orders carry no revenue or cost."),
        ("Q7b", "Does lateness drive refunds?", "No: refund rate is 3.35% on time, 3.08% at 1\u20132 min late, 3.08% at 3\u20135 min late, 3.01% at >5 min late."),
        ("Q7c", "Night SLA by city", "On-time 79.9% (Gurugram), 80.1% (Hyderabad), 80.3% (Bengaluru), 80.7% (Mumbai); average 12.5\u201312.6 min against a 15-min promise."),
        ("Q8b", "Night promo effect on AOV", "NIGHT15: 5,317 orders (18.1%), AOV ₹472.33, average discount ₹59.82. No promo: 24,026 orders, AOV ₹475.68. NIGHT15 does not lift AOV."),
        ("Q9b", "Do night users come back?", "8,475 of 8,968 (94.5%) order again in a later week within the 8-week window."),
        ("Q11b", "Total CM per assigned customer by arm", "Control ₹316.41 (night \u2212₹7.26, day ₹323.68) vs free ₹301.97 (night \u2212₹26.69, day ₹328.66); diff \u2212₹14.45."),
    ]:
        comp.append([f"<b>{k}</b>", qq, aa])
    s.append(table(comp, widths=[1.05, 5.0, 11.65], aligns=["C", "L", "L"], pad_v=2.7))

    # ---------------- extra metrics
    hm = R["hourly"]
    hrows = [["Night hour (IST)", "Orders", "Share of night", "AOV (\u20b9)", "Net revenue / order", "Store cost / order", "CM / order (\u20b9)", "CM total (\u20b9 L)", "On-time %"]]
    for h in hm:
        hrows.append([f"{h['hour_ist']:02d}:00\u2013{h['hour_ist']+1:02d}:00", inum(h["orders"]), pct(h["orders"] / 29343 * 100, 1),
                      inr(h["aov"], 2), inr(h["net_revenue"], 2), inr(h["store_cost"], 2), neg(h["cm"], 2),
                      neg(h["cm_total"] / 1e5, 2), pct(h["on_time_pct"], 1)])
    s.append(KeepTogether([P("A3  Extended metrics not in the headline tables", "H2"),
                           table(hrows, widths=[2.4, 1.6, 1.5, 1.65, 2.0, 1.95, 2.0, 2.0, 1.6], aligns=["L"] + ["R"] * 8, pad_v=3.0),
                           P("Day-of-week night demand is remarkably flat: 509.5 orders/night on Thursday (index 0.97) to 538.5 on Wednesday "
                             "(index 1.03); the remaining 46 extended metrics (night P&amp;L totals, break-even, refund detail, discounts, SLA, "
                             "retention) are in <b>answers/appendix_metrics.md</b> / <b>.csv</b>.", "Caption")]))
    s.append(gap(2))

    # ---------------- glossary
    s.append(P("A4  Definitions used throughout", "H2"))
    gl = [
        ["Term", "Definition"],
        ["Night", "Orders delivered 00:00\u201304:00 IST. 04:00\u201306:00 is closed (zero orders). 20:00\u201324:00 is \u201cLate\u201d, a daytime band."],
        ["Post-launch / window", "28 Sep 2026 00:00 IST to 22 Nov 2026 23:59 IST = 56 nights. Pre-period = 8 weeks before launch (3 Aug \u2013 27 Sep)."],
        ["Delivered order", "order_status = DELIVERED, deduplicated by order_id, refunds netted onto the base order. Cancelled orders are excluded from GMV/CM."],
        ["GMV / net GMV / net revenue", "GMV = order value; net GMV = GMV + matched refunds (negative); net revenue = 0.22 \u00d7 (net GMV \u2212 discount) + delivery fee."],
        ["Contribution margin (CM)", "Net revenue \u2212 rider cost \u2212 \u20b97 packaging \u2212 store-night cost (\u20b92,300 \u00f7 delivered night orders at that store on that night; \u20b90 in the day)."],
        ["CM before store", "Net revenue \u2212 rider cost \u2212 packaging. The per-order contribution available to pay for the store-night."],
        ["Store-night", "One store open for one full night (00:00\u201304:00). 16 stores \u00d7 56 nights = 896, cost \u20b920,60,800."],
        ["Break-even orders", "\u20b92,300 \u00f7 CM before store per order. Blended 50.1, control fee 38.9, free delivery 66.8 orders per store-night."],
        ["On-time", "delivered_minutes \u2264 promised_minutes (15 min at night, 10 min in the day)."],
        ["Trial conversion", "Share of assigned customers placing at least one delivered night order during the 8-week experiment."],
        ["ITT / CUPED / MDE / SRM", "Intent-to-treat (analyse by randomised arm); CUPED = variance reduction using a pre-period covariate; minimum detectable effect at 80% power, 5% two-sided; sample-ratio mismatch test."],
        ["Novelty", "A treatment effect that decays over exposure time \u2014 tested with weekly difference and a linear trend across weeks 1\u20138."],
    ]
    s.append(table(gl, widths=[3.4, 14.3], aligns=["L", "L"], pad_v=2.5))

    # ---------------- reproduce
    repro = [
        ["Step", "Command (from repository root)", "Output"],
        ["1  Warehouse + cleaning", "python pipeline/build_warehouse.py", "data/processed/zippto.duckdb, delivered.parquet, answers/dq_audit.*, answers/dq_facts.json"],
        ["2  Experiment readout", "cd pipeline; python run_experiment.py; cd ..", "answers/experiment_results.json + experiment CSVs"],
        ["3  Analysis + answers", "python pipeline/run_analysis.py", "answers/results.json, answers_table.md, appendix_metrics.*, halo/forecast CSVs"],
        ["4  Dashboard bundle", "python dashboard/build_static.py", "docs/data/orders_bundle.js (used by docs/index.html)"],
        ["5  Charts", "python pipeline/make_charts.py", "report/charts/*.png (7 figures)"],
        ["6  PDFs", "python pipeline/make_report.py; python pipeline/make_memo.py", "report/Zippto_Night_Owl_Report.pdf (24 pp), report/CFO_Memo_1page.pdf (1 p)"],
        ["7  Notebook", "jupyter nbconvert --to notebook --execute --inplace notebook/zippto_night_owl_analysis.ipynb", "Executed notebook with tables and charts"],
        ["Raw input", "unzip zippto_night_owl_v1.zip into data/ (see README for the download URL)", "orders.csv, customers.csv, stores.csv, riders.csv, experiment_assignment.csv, cost_sheet.json, cost_rider_by_hour.csv"],
    ]
    a5 = [P("A5  Reproducing everything from scratch", "H2"),
          table(repro, widths=[2.7, 6.0, 9.0], aligns=["L", "L", "L"], pad_v=2.5),
          gap(3),
          P(
        "Public artefacts: <b>repository</b> " + link(REPO_URL, REPO) + " (SQL, pipeline, notebook, dashboard source, PDFs, answers) "
        "\u00b7 <b>dashboard</b> " + link(DASH_URL, DASH) + " (no login) \u00b7 <b>one-page memo</b> "
        + link(REPO_URL + "/blob/main/report/CFO_Memo_1page.pdf", "report/CFO_Memo_1page.pdf") + " \u00b7 <b>this report</b> "
        + link(REPO_URL + "/blob/main/report/Zippto_Night_Owl_Report.pdf", "report/Zippto_Night_Owl_Report.pdf") + ". "
        "Raw data is not committed (88 MB zip); the processed warehouse and dashboard bundle are. Prepared by Ankit Kumar, 21 December 2026.", "Small")]
    s.append(KeepTogether(a5))
    return s
