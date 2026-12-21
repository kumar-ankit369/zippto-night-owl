"""Report part A: cover, executive summary, data quality, unit economics."""
from __future__ import annotations

from reportlab.lib.units import cm
from reportlab.lib.pagesizes import A4
from reportlab.platypus import PageBreak, Spacer, Table, TableStyle, KeepTogether

from report_common import *


# ====================================================================== COVER
def build_cover(c, doc):
    W, H = A4
    c.saveState()
    c.setFillColor(NAVY)
    c.rect(0, 0, W, H, fill=1, stroke=0)
    # soft accent block at top right
    c.setFillColor(colors.HexColor("#0e2233"))
    c.rect(W - 190, H - 300, 190, 300, fill=1, stroke=0)
    accent = colors.HexColor("#2dd4bf")
    light = colors.HexColor("#e2e8f0")
    dim = colors.HexColor("#94a3b8")
    M = 42

    c.setFillColor(accent)
    c.setFont("Segoe-Bold", 8.6)
    c.drawString(M, H - 50, "ZIPPTO  \u00b7  NIGHT OWL")
    c.setFillColor(dim)
    c.setFont("Segoe", 7.8)
    c.drawRightString(W - M, H - 50, "DATA ANALYSIS  \u00b7  21 DECEMBER 2026")
    c.setStrokeColor(CARD_BORDER)
    c.setLineWidth(0.6)
    c.line(M, H - 64, W - M, H - 64)

    c.setFillColor(accent)
    c.setFont("Segoe-Bold", 7.6)
    c.drawString(M, H - 118, "56 NIGHTS  \u00b7  29,343 NIGHT ORDERS  \u00b7  16 STORES  \u00b7  4 CITIES  \u00b7  42,000 CUSTOMERS IN A RANDOMISED TEST")

    c.setFillColor(WHITE)
    c.setFont("Segoe-Bold", 47)
    c.drawString(M - 2, H - 178, "Night Owl")
    c.setFillColor(light)
    c.setFont("Segoe", 21.5)
    c.drawString(M, H - 213, "Are late-night orders making or losing money?")
    desc = ParagraphStyle("coverdesc", fontName="Segoe", fontSize=9.6, leading=14.6, textColor=dim)
    p = Paragraph("Why night orders lose \u20b924.36 each, what a 42,000-customer free-delivery experiment really bought, "
                  "where the money goes by hour, city and store, and how to turn the night from a \u2212\u20b97.15 L drag "
                  "into <font color='#e2e8f0'>+\u20b90.98 L</font>.", desc)
    w = W - 2 * M - 40
    h = p.wrap(w, 200)[1]
    p.drawOn(c, M, H - 232 - h)

    # KPI cards
    cards = [
        ("\u2212\u20b924.36", colors.HexColor("#f87171"), "NIGHT CM / ORDER", "= \u22125.1% of \u20b9475 GMV", "before store cost: +\u20b945.87"),
        ("\u2212\u20b97.15 L", colors.HexColor("#f87171"), "NIGHT CM \u00b7 56 NIGHTS", "29,343 night orders", "day CM: +\u20b9136.99 L"),
        ("\u2212\u20b924.57", colors.HexColor("#f87171"), "FREE DELIVERY \u00b7 CM / ORDER", "total CM / customer: \u2212\u20b914.45", "night frequency +14.9%, ~0% by W8"),
        ("+\u20b90.98 L", accent, "NIGHT CM: \u20b925 FEE + BLR/MUM", "vs \u2212\u20b97.15 L status quo", "8 of 16 stores clear break-even"),
    ]
    top = H - 342
    ch = 90
    gap = 9
    cw = (W - 2 * M - 3 * gap) / 4
    for i, (val, col, lbl, s1, s2) in enumerate(cards):
        x = M + i * (cw + gap)
        c.setFillColor(CARD)
        c.setStrokeColor(CARD_BORDER)
        c.setLineWidth(0.6)
        c.roundRect(x, top - ch, cw, ch, 6, fill=1, stroke=1)
        c.setFillColor(col)
        c.setFont("Segoe-Bold", 19 if len(val) <= 8 else 17.5)
        c.drawString(x + 10, top - 30, val)
        c.setFillColor(dim)
        c.setFont("Segoe-Bold", 6.1)
        c.drawString(x + 10, top - 45, lbl)
        c.setFont("Segoe", 6.6)
        c.setFillColor(colors.HexColor("#cbd5e1"))
        c.drawString(x + 10, top - 61, s1)
        c.setFillColor(dim)
        c.drawString(x + 10, top - 74, s2)

    # decision box
    by_top = H - 474
    bh = 128
    c.setFillColor(colors.HexColor("#101c30"))
    c.setStrokeColor(colors.HexColor("#1f3b52"))
    c.setLineWidth(0.7)
    c.roundRect(M, by_top - bh, W - 2 * M, bh, 7, fill=1, stroke=1)
    c.setFillColor(accent)
    c.rect(M, by_top - bh + 8, 3, bh - 16, fill=1, stroke=0)
    c.setFillColor(colors.HexColor("#fbbf24"))
    c.setFont("Segoe-Bold", 7.8)
    c.drawString(M + 16, by_top - 21, "THE DECISION")
    dec = ParagraphStyle("coverdec", fontName="Segoe", fontSize=10.2, leading=15.1, textColor=colors.HexColor("#f1f5f9"))
    p = Paragraph("End blanket free night delivery. Charge \u20b925 at night, keep Bengaluru and Mumbai, and fix density or pause "
                  "night in Gurugram and Hyderabad. On today\u2019s order mix that turns a \u2212\u20b97.15 L night loss into "
                  "<font color='#2dd4bf'><b>+\u20b90.98 L</b></font> on 19,043 night orders over 56 nights \u2014 a \u20b98.13 L "
                  "contribution-margin swing \u2014 with no new customers assumed.", dec)
    h = p.wrap(W - 2 * M - 34, 200)[1]
    p.drawOn(c, M + 16, by_top - 34 - h)
    c.setFillColor(dim)
    c.setFont("Segoe", 7.2)
    c.drawString(M + 16, by_top - bh + 12, "Evidence: unit economics + 8-week randomised experiment + 16-store scorecard + data-quality audit. Not a forecast of demand response \u2014 see caveats.")

    # three mini columns
    cols = [
        ("01 \u00b7 UNIT ECONOMICS", "\u20b92,300 per store-night \u00f7 32.8 orders = \u20b970.23 store cost per order. Break-even at the \u20b925 fee is 38.9 orders: Bengaluru and Mumbai clear it, Gurugram and Hyderabad do not."),
        ("02 \u00b7 EXPERIMENT", "Free delivery lifted night frequency +14.9% but cut CM by \u20b924.57 per order and total CM by \u20b914.45 per customer (CI \u221220.58 to \u22128.31). The lift faded to zero by week 8; the cost did not."),
        ("03 \u00b7 WHAT TO DO", "Restore the \u20b925 fee first (\u2212\u20b97.15 L \u2192 \u2212\u20b93.21 L), then exit or consolidate Gurugram/Hyderabad at night (\u2192 +\u20b90.98 L). No causal day halo: night demand is incremental."),
    ]
    ytop = H - 620
    cw2 = (W - 2 * M - 24) / 3
    st_t = ParagraphStyle("ct", fontName="Segoe-Bold", fontSize=7.3, leading=9.5, textColor=accent)
    st_b = ParagraphStyle("cb", fontName="Segoe", fontSize=8.2, leading=11.5, textColor=colors.HexColor("#cbd5e1"))
    for i, (t, bodytxt) in enumerate(cols):
        x = M + i * (cw2 + 12)
        p = Paragraph(t, st_t)
        p.wrapOn(c, cw2, 40)
        p.drawOn(c, x, ytop - 9)
        pb = Paragraph(bodytxt, st_b)
        hb = pb.wrap(cw2, 200)[1]
        pb.drawOn(c, x, ytop - 16 - hb)

    # footer links
    c.setStrokeColor(CARD_BORDER)
    c.setLineWidth(0.6)
    c.line(M, 78, W - M, 78)
    c.setFont("Segoe-Bold", 7.0)
    c.setFillColor(accent)
    c.drawString(M, 62, "INTERACTIVE DASHBOARD")
    c.setFont("Segoe", 8.4)
    c.setFillColor(light)
    c.drawString(M + 108, 62, DASH)
    c.setFont("Segoe-Bold", 7.0)
    c.setFont("Segoe-Bold", 7.0)
    url_w = c.stringWidth(REPO, "Segoe", 8.4)
    lab_w = c.stringWidth("REPOSITORY", "Segoe-Bold", 7.0)
    c.setFillColor(accent)
    c.drawRightString(W - M - url_w - 7, 62, "REPOSITORY")
    c.setFont("Segoe", 8.4)
    c.setFillColor(light)
    c.drawRightString(W - M, 62, REPO)
    c.setFillColor(dim)
    c.setFont("Segoe", 7.1)
    c.drawString(M, 45, "Full report  \u00b7  1-page CFO memo  \u00b7  SQL  \u00b7  notebook  \u00b7  dashboard source  \u00b7  answers/")
    c.drawRightString(W - M, 45, "Prepared by Ankit Kumar  \u00b7  21 December 2026")
    c.restoreState()


# ====================================================================== EXECUTIVE SUMMARY
def sec_exec():
    s = section("Executive summary", "Night is a real occasion \u2014 and a loss-making one",
                "In the first 56 nights after launch, Zippto\u2019s night service (00:00\u201304:00 IST) took 29,343 delivered orders, "
                "16.9% of all orders and 14.4% of GMV, and lost \u20b924.36 on every order: \u2212\u20b97.15 lakh of contribution margin. "
                "Daytime earned +\u20b9136.99 lakh on 144,383 orders (+\u20b994.88 each). The problem is not demand, discounts or delivery; it is the price, the rider surcharge and the fixed cost of keeping 16 stores open at night.")
    s.append(kpi_strip([
        ("\u2212\u20b924.36", "Night CM per order", "net revenue \u20b9110.87 \u2212 rider \u20b958 \u2212 packaging \u20b97 \u2212 store \u20b970.23", "#dc2626"),
        ("\u2212\u20b97.15 L", "Night CM \u00b7 56 nights", "29,343 orders; 16.9% of orders, 14.4% of GMV", "#dc2626"),
        ("+14.9%", "Free-delivery night lift", "but CM \u2212\u20b924.57/order; total CM \u2212\u20b914.45/customer", "#0d9488"),
        ("+\u20b90.98 L", "Night CM with the fix", "\u20b925 fee + Bengaluru/Mumbai only (19,043 orders)", "#0d9488"),
    ]))
    s.append(gap(8))
    s.append(P("The answer in one paragraph", "H2"))
    s.append(P(
        "<b>No \u2014 night orders are not contribution-margin positive as run today.</b> A night order of \u20b9475 yields \u20b9110.87 of net revenue "
        "(22% commission on \u20b9462 net GMV less \u20b910.84 discount, plus an \u20b911.58 average delivery fee) and then pays a \u20b958 rider surcharge, "
        "\u20b97 packaging and \u20b970.23 of store cost (\u20b92,300 per store-night spread over 32.8 orders). Before that store cost the night order "
        "contributes <b>+\u20b945.87</b>; after it, <b>\u2212\u20b924.36</b>. Two things push it negative: half of all night orders were given free delivery "
        "by the experiment (a \u20b925 give-away per order) and 8 of the 16 night stores sit at 22\u201324 orders a night against a 37\u201341 order "
        "break-even at the \u20b925 fee. All 8 Bengaluru and Mumbai stores clear break-even at \u20b925; all 8 Gurugram and Hyderabad stores do not. "
        "The 42,000-customer experiment then settles the question of whether free delivery pays for itself: it lifted night ordering frequency by "
        "14.9% but reduced contribution margin by \u20b924.57 per order and total CM by \u20b914.45 per customer over 8 weeks, and the frequency lift "
        "decayed to zero by week 8 while the cost never did.", "BodyJust"))
    s.append(P("Five findings that drive the decision", "H2"))
    s.extend(bullets([
        "<b>Night earns its variable costs, not its fixed ones.</b> Before store cost every night order contributes +\u20b945.87; the \u20b920.61 L "
        "store-night cost is what turns \u2212\u20b97.15 L. All 896 store-nights (16 stores \u00d7 56 nights) had at least 10 orders, so the cost was "
        "incurred every night. Store cost is the single biggest night cost line at \u20b970.23/order (vs \u20b90 in the day).",
        "<b>The loss is concentrated by footprint.</b> Bengaluru (10,070 orders, blended CM \u2212\u20b94.69, control +\u20b97.57) and Mumbai "
        "(8,973 orders, \u2212\u20b912.34, control +\u20b91.33) are close to break-even at the \u20b925 fee; Gurugram (\u2212\u20b953.49) and "
        "Hyderabad (\u2212\u20b954.67) lose \u20b940/order even with it, because store cost is \u20b998\u2013\u20b9102 per order. Free delivery makes "
        "every city worse (\u2212\u20b915.56 to \u2212\u20b967.59).",
        "<b>Free delivery bought a temporary habit, not new customers.</b> Trial conversion +0.35 pp (95% CI \u22120.43 to +1.14 pp, p = 0.377; "
        "the test was underpowered, MDE 1.12 pp). Night orders per customer +0.0966 (+14.9%, p < 0.0001) and total CM per customer "
        "<b>\u2212\u20b914.45</b> (CI \u221220.58 to \u22128.31, p < 0.001) over 8 weeks; AOV unchanged (+₹0.99, p = 0.708). Weekly night-order lift fell "
        "from +37.9% in week 1 to +0.9% in week 8 (trend \u22120.0034 orders/customer/week, p \u2248 5\u00d710<super>\u221214</super>). Free delivery would have "
        "needed \u2248 +72% more night orders just to cover its own fee give-away before store cost; it delivered +14.9%, fading to zero.",
        "<b>Night users are valuable \u2014 but they were already.</b> 8,968 night users order 6.71 times in 8 weeks vs 3.97 for day-only users "
        "(repeat 98.0% vs 80.1%), but they already placed +0.055 more day orders in the 8 weeks before night launched. Four causal tests find no "
        "day halo: experiment day orders +0.033/customer (CI \u22120.026 to +0.091, p = 0.275), day CM +\u20b94.98 (p = 0.102). Night demand is additive.",
        "<b>The fix is price and footprint, not promos.</b> NIGHT15 is small (18.1% of night orders, 2.28% of night GMV) and does not lift AOV "
        "(\u20b9472.33 vs \u20b9475.68). Refunds (4.62% night vs 2.99% day) are not explained by lateness (\u20b0 flat across lateness buckets) "
        "and are a separate quality issue. Restoring the \u20b925 fee recovers \u2248\u20b93.94 L; consolidating night to Bengaluru and Mumbai "
        "turns \u2212\u20b97.15 L into <b>+\u20b90.98 L</b> on 19,043 orders.",
    ]))
    s.append(gap(2))
    s.append(callout("The decision \u2014 one page for the CFO", [
        "End blanket free night delivery immediately and charge the \u20b925 night fee to everyone. Keep the 8 Bengaluru and Mumbai stores at "
        "night. Fix density or pause night in the 8 Gurugram and Hyderabad stores. Keep NIGHT15 for now and investigate the elevated night "
        "refund rate separately. On constant volume this moves 56-night night CM from <b>\u2212\u20b97.15 L</b> to <b>+\u20b90.98 L</b> "
        "(a \u20b98.13 L swing); scenario B alone (fee restored, 4 cities) cuts the loss to \u2212\u20b93.21 L.",
        "See <b>report/CFO_Memo_1page.pdf</b> for the one-page version, and the dashboard for every cut: " + link(DASH_URL, DASH) + ".",
    ], kind="teal"))
    s.append(gap(6))
    # what's inside + artefacts
    s.append(P("How to read this report", "H2"))
    inside = [
        ["#", "Section", "What it answers"],
        ["01", "Data quality (M1)", "Ten cleaning steps with rows before/after, and the three traps that would have changed the story."],
        ["02", "Unit economics (M2)", "Contribution margin per order from GMV to CM by hour band, city, fee arm and store; break-even."],
        ["03", "The 12 questions", "Answer table with headline metrics; full SQL in sql/03_twelve_questions.sql and answers/answers_table.md."],
        ["04", "Experiment readout (M4)", "Randomisation, ITT outcomes with CIs, order-level margin, novelty, robustness, and \u201ccould it be wrong?\u201d"],
        ["05", "Recommendation and scenarios", "A\u2013E scenarios, \u20b9 impact, guardrails and risks."],
        ["06", "Bonus analyses", "Day halo, 4-week night-demand forecast with backtest, and the \u201cask the data\u201d chat."],
        ["07", "AI judgment (M7)", "Where AI helped, how every number was checked, and where the AI was wrong."],
        ["08", "Limits, appendix, reproduction", "Assumptions, gaps, companion queries, glossary, commands and links."],
    ]
    s.append(table(inside, widths=[0.9, 4.0, 12.8], aligns=["C", "L", "L"], bold_first_col=False))
    s.append(gap(4))
    s.append(P("All artefacts are public: " + link(REPO_URL, REPO) + " \u00b7 dashboard " + link(DASH_URL, DASH) +
               " \u00b7 SQL in <b>sql/</b> \u00b7 notebook <b>notebook/zippto_night_owl_analysis.ipynb</b> \u00b7 machine-readable answers in "
               "<b>answers/</b> (results.json, experiment_results.json, answers_table.md, dq_audit.csv).", "Small"))
    return s


# ====================================================================== DATA QUALITY
def sec_dq():
    s = [Spacer(1, 16)]
    s += section("Ten cleaning steps, and the traps that would have flipped the answer", "01 \u00b7 Data quality (M1)",
                     "The raw file has 340,249 order rows. After removing test orders, duplicates and resolving refund rows there are 335,647 valid "
                     "unique orders: 316,981 delivered, 10,005 refunded (matched to their delivered base order) and 8,661 cancelled. Night service "
                     "launched on 28 September 2026; the analysis window is the 56 nights 28 Sep \u2013 22 Nov (plus an 8-week day-only pre-period "
                     "from 3 Aug).")
    s.append(kpi_strip([
        ("340,249 \u2192 316,981", "Raw rows \u2192 delivered orders", "3,685 duplicate ids and 917 test rows dropped; 10,005 refunded and 8,661 cancelled separated", "#0f172a"),
        ("100,118", "Legacy rows fixed UTC \u2192 IST", "+05:30; raw hours would misclassify night completely", "#0f172a"),
        ("2,946", "Phantom \u201cnight refunds\u201d avoided", "refund rows carried their own timestamp; matched to base orders instead", "#dc2626"),
        ("2,060,800", "Store-night cost allocated (\u20b9)", "56 nights \u00d7 16 stores = 896 store-nights \u00d7 \u20b92,300", "#0f172a"),
    ]))
    s.append(gap(8))
    s.append(P("The cleaning log (every issue, rows affected, fix, counts before/after)", "H2"))
    rows = [["#", "Issue and fix", "Before", "Affected", "After", "Evidence"]]
    dq_rows = [
        ("1", "<b>Raw orders ingested.</b> 15 columns; baseline.", "340,249", "\u2014", "340,249",
         "2026-08-03 06:00 to 2026-11-23 05:03 IST once timezone-corrected."),
        ("2", "<b>Test orders \u2014 drop.</b> <code>is_test = TRUE</code>.", "340,249", "917", "339,332",
         "All 917 have GMV = \u20b91.00 exactly; no customer record and no experiment assignment (synthetic probes)."),
        ("3", "<b>Duplicate <code>order_id</code> \u2014 keep one row (app preferred).</b>", "339,332", "3,685", "335,647",
         "1,543 app-vs-legacy_pos copies exactly 5h30m apart (UTC vs IST), 1,127 exact copies, 1,015 copies differing only in city spelling; "
         "0 GMV conflicts inside duplicate groups; 123 duplicate refund rows also removed."),
        ("4", "<b>Mixed timezones \u2014 add +05:30 to legacy_pos.</b>", "335,647", "100,118", "335,647",
         "legacy_pos timestamps are UTC; app is IST. Raw hours put 27,289 delivered orders in 00\u201303 (incl. 3,413 pre-launch rows) and "
         "make the free-arm zero-fee share look like 76.8% instead of 100%."),
        ("5", "<b>City spellings \u2014 map 13 variants to 4 cities.</b>", "335,647", "100,952", "335,647",
         "Bengaluru/Bangalore/BLR, Mumbai/Bombay, Gurugram/Gurgaon, Hyderabad/Hyd. After mapping: 0 mismatches against stores.city and "
         "0 against riders.city."),
        ("6", "<b>Refund rows as negative-GMV orders \u2014 resolve onto the delivered base order.</b>", "335,647", "10,005", "325,642",
         "10,005 <code>-R</code> rows all matched a delivered order (same customer and store; 20\u2013100% of base GMV, mean 60%; always recorded "
         "+6h after the order); netted \u2212\u20b933.75 L off GMV. By their own timestamps 2,946 would have looked like night refunds "
         "(1,461 pre-launch, 1,251 at night-closed stores)."),
        ("7", "<b>Cancelled orders \u2014 keep for cancellation KPIs, exclude from GMV and CM.</b>", "325,642", "8,661", "316,981",
         "8,661 cancelled rows carry \u20b948.45 L of booked GMV but no delivered_minutes and no refunds; treated as zero revenue and zero cost."),
        ("8", "<b>NULL handling \u2014 0 NULLs remain on delivered rows.</b>", "316,981", "259,991", "316,981",
         "<code>promo_code</code> NULL \u2192 \u2018NONE\u2019; <code>delivered_minutes</code> NULL only on non-delivered rows; 0 NULL experiment_group; "
         "hours 04\u201305 have 0 delivered orders (service closed 04:00\u201306:00)."),
        ("9", "<b>Night store cost \u2014 allocate \u20b92,300 per store-night.</b>", "316,981", "29,343", "316,981",
         "56 nights \u00d7 16 night-enabled stores = 896 store-nights (min 10 orders in any; total \u20b920.61 L), allocated to each store-night\u2019s "
         "delivered night orders. The truncated 57th night (23 Nov, 05:03) has 0 orders and is excluded."),
        ("10", "<b>Referential integrity \u2014 no fix needed.</b>", "316,981", "0", "316,981",
         "0 city mismatches (order vs store, rider vs store); 0 night orders at night-closed stores; 0 pre-launch night orders; 0 delivered "
         "night orders in hours 04\u201305."),
    ]
    rows += [list(r) for r in dq_rows]
    s.append(table(rows, widths=[0.65, 3.9, 1.3, 1.35, 1.3, 9.2], aligns=["C", "L", "R", "R", "R", "L"]))
    s.append(gap(8))
    s.append(callout("Three traps that would have changed the story", [
        "\u2022 <b>Hours.</b> Using local clock hours without the timezone fix yields 27,289 delivered \u201cnight\u201d orders, 3,413 of them before "
        "night launched. The manipulation check would read 76.8% zero-fee among free-arm night orders instead of 100%. After the fix: 0 pre-launch "
        "night orders, 100% zero-fee in free delivery, 0% in control.",
        "\u2022 <b>Refunds.</b> Refund rows are not orders and are not placed when the refund is recorded. Counting them by their own timestamps "
        "creates 2,946 phantom night refunds (1,461 before launch, 1,251 at stores that do not serve night). Every refund is instead matched to its "
        "delivered base order and reduces net GMV there.",
        "\u2022 <b>Deduplication.</b> The same order appears in both systems 5h30m apart (one UTC, one IST) and occasionally twice in the same "
        "system with a different city spelling. Keeping both copies would double-count 3,685 orders and break the 42,000-customer experiment counts; "
        "dropping the wrong copy would leave the legacy UTC timestamp in place.",
    ], kind="amber"))
    s.append(gap(8))
    s.append(P("What the data does not contain", "H2"))
    s.extend(bullets([
        "<b>No items or basket table</b> and no promo table beyond the single <code>promo_code</code> column. Food cost, item mix and who funds "
        "NIGHT15 cannot be computed; the 22% commission is the only revenue line, and discounts reduce it.",
        "<b>No store rent, staff or utility data</b> beyond the \u20b92,300 per store-night in <code>cost_sheet.json</code>. The analysis measures "
        "contribution margin after that given cost, not store-level profit or fully loaded overhead.",
        "<b>No visit or session funnel.</b> The experiment measures conversion among 42,000 existing assigned customers, not app-visit conversion. "
        "There is no pre-launch night demand (night launched with the experiment), so no pre-period night baseline exists.",
        "<b>Cancelled orders have no reason code</b>, refunds have no reason code and there is no rider-level quality data; the higher night "
        "refund and cancellation rates can be quantified but not causally attributed.",
        "<b>The raw file ends mid-night on 23 November (05:03 IST)</b> with zero delivered orders on that truncated 57th night; it is excluded so "
        "that every store-night has a full night of demand and cost.",
    ]))
    return s


# ====================================================================== UNIT ECONOMICS
def sec_economics():
    s = section_page("Night orders are not contribution-margin positive \u2014 the loss is store density and the fee giveaway",
                     "02 \u00b7 Unit economics (M2)",
                     "A \u20b9475 night order produces \u20b9110.87 of net revenue after refunds, discounts, the 22% commission and the delivery fee, "
                     "then pays a \u20b958 rider surcharge, \u20b97 packaging and \u20b970.23 of store cost. It loses \u20b924.36. Before the fixed "
                     "store cost, however, it contributes <b>+\u20b945.87</b>: the product is viable; the footprint and the pricing are not.")
    s.append(kpi_strip([
        ("\u20b9110.87", "Net revenue / night order", "22% \u00d7 (\u20b9462.16 \u2212 \u20b910.84) + \u20b911.58 fee", "#0f172a"),
        ("\u2212\u20b965.00", "Rider + packaging", "\u20b958 night rider (00\u201303) + \u20b97 packaging", "#0f172a"),
        ("\u2212\u20b970.23", "Store cost / night order", "\u20b92,300 \u00f7 32.8 orders per store-night; \u20b90 in day", "#0f172a"),
        ("+\u20b945.87 \u2192 \u2212\u20b924.36", "CM before \u2192 after store", "the store-night fixed cost flips the sign", "#dc2626"),
    ]))
    s.append(gap(8))
    s.append(P("The formula, line by line", "H2"))
    s.append(callout("Contribution margin (CM) per order", [
        "<b>net_gmv</b> = gmv + refund_amt\u00a0\u00a0(refund rows are negative and matched to the delivered base order; they are never counted as orders)",
        "<b>net_revenue</b> = 0.22 \u00d7 (net_gmv \u2212 discount) + delivery_fee\u00a0\u00a0(Zippto keeps 22% of post-refund, post-discount order value and 100% of the fee; 78% is restaurant pass-through)",
        "<b>store_cost</b> = \u20b92,300 \u00f7 delivered night orders at that store on that night &nbsp;&nbsp;(\u20b90 in the day; 56 nights \u00d7 16 stores = 896 store-nights = \u20b920,60,800)",
        "<b>CM</b> = net_revenue \u2212 rider_cost \u2212 packaging_cost \u2212 store_cost\u00a0\u00a0(cancelled orders: zero revenue, zero cost, excluded from GMV and CM)",
    ], kind="teal"))
    s.append(gap(6))
    s.append(P("Inputs and assumptions (from cost_sheet.json and cost_rider_by_hour.csv)", "H2"))
    assump = [
        ["Parameter", "Value and treatment"],
        ["Commission", "22% of (net GMV \u2212 discount). The 78% restaurant share is a pass-through and never enters Zippto\u2019s P&amp;L."],
        ["Delivery fee", "Night: control \u20b925, free-delivery arm \u20b90. All other hours: \u20b915 in both arms. Observed compliance: 100% at night after cleaning, 0% zero-fee elsewhere."],
        ["Rider cost", "By IST hour: \u20b958 for 00:00\u201303:59; \u20b942 for 04:00\u201305:59 and 22:00\u201323:59; \u20b934 for 06:00\u201321:59. Night hours therefore carry a \u20b924 surcharge vs daytime."],
        ["Packaging", "\u20b97 per delivered order."],
        ["Store night cost", "\u20b92,300 per night-enabled store per night. 56 full nights (28 Sep \u2013 22 Nov) \u00d7 16 stores = 896 store-nights = \u20b920,60,800; allocated per store-night to delivered night orders (min 10, no empty store-nights). Excluded: truncated 23 Nov night. Zero in the day."],
        ["Scope and windows", "Post-launch = 28 Sep 00:00 to 22 Nov 23:59 IST (56 nights). Pre-period = 8 weeks 3 Aug \u2013 27 Sep. Night = 00:00\u201304:00 IST; 04:00\u201306:00 closed (0 orders); 20:00\u201324:00 is \u201cLate\u201d, not night."],
        ["Exclusions", "Cancelled orders (8,661; \u20b948.45 L booked GMV) carry zero revenue and cost and sit only in cancellation KPIs. No items, marketing, rent or overhead data exist: this is contribution margin, not net profit."],
    ]
    s.append(table(assump, widths=[3.2, 14.5], aligns=["L", "L"]))
    s.append(gap(8))
    if ECON_NIGHT is not None:
        e_n, e_d, e_a = ECON_NIGHT, ECON_DAY, ECON_ALL
        def row3(label, key, d=2):
            return [label, inr(e_n[key], d), inr(e_d[key], d), inr(e_a[key], d)]
        prow = [
            ["\u20b9 per order", "Night 00\u201304", "Day (all bands)", "All delivered"],
            ["Delivered orders", inum(e_n["orders"]), inum(e_d["orders"]), inum(e_a["orders"])],
            row3("GMV", "gmv_po"),
            row3("Refunds (matched)", "refunds_po"),
            row3("Net GMV", "net_gmv_po"),
            row3("Discounts", "discount_po"),
            row3("Zippto commission (22%)", "commission_po"),
            row3("Delivery fee", "delivery_fee_po"),
            row3("Net revenue", "net_revenue_po"),
            row3("Rider cost", "rider_po"),
            row3("Packaging", "packaging_po"),
            row3("Store cost (night only)", "store_cost_po"),
            row3("CM before store", "cm_before_store_po"),
            row3("Contribution margin", "cm_po"),
            ["CM % of GMV", pct(e_n["cm"] / e_n["gmv"] * 100, 1), pct(e_d["cm"] / e_d["gmv"] * 100, 1), pct(e_a["cm"] / e_a["gmv"] * 100, 1)],
        ]
        styles = {}
        for ri in (4, 9, 13, 14, 15):
            for ci in (1, 2, 3):
                styles[(ri, ci)] = "CellBR"
        styles.update({(14, 1): "CellBR", (14, 2): "CellBR", (14, 3): "CellBR"})
        pl_tbl = table(prow, widths=[7.2, 3.5, 3.5, 3.5], aligns=["L", "R", "R", "R"], cell_styles=styles)
        s.append(KeepTogether([P("What a night order earns and costs, per order (56 nights)", "H2"), pl_tbl]))
        s.append(P("Net GMV = GMV + refunds. Commission = 22% \u00d7 (net GMV \u2212 discounts). Night store cost is the only structural cost the day does not carry; "
                   "the night delivery fee averages \u20b911.58 because half of night orders paid \u20b90 in the experiment. Rows in bold are subtotals.", "Caption"))
        s.append(gap(3))
        tot = [
            ["56-night totals", "Night", "Day", "Post-launch total"],
            ["GMV (\u20b9 lakh)", lakh(e_n["gmv"]), lakh(e_d["gmv"]), lakh(e_a["gmv"])],
            ["Net revenue (\u20b9 lakh)", lakh(e_n["net_revenue"]), lakh(e_d["net_revenue"]), lakh(e_a["net_revenue"])],
            ["Store cost (\u20b9 lakh)", lakh(e_n["store_cost"]), lakh(e_d["store_cost"]), lakh(e_a["store_cost"])],
            ["Contribution margin (\u20b9 lakh)", lakh(e_n["cm"]), "+" + lakh(e_d["cm"]), "+" + lakh(e_a["cm"])],
            ["CM per order (\u20b9)", inr_s(e_n["cm_po"], 2), inr_s(e_d["cm_po"], 2), inr_s(e_a["cm_po"], 2)],
        ]
        rs = {1: {"bg": PANEL}, 2: {"bg": PANEL}, 3: {"bg": PANEL}, 4: {"bg": PANEL}, 5: {"bg": PANEL}}
        s.append(table(tot, widths=[6.0, 3.9, 3.9, 3.9], aligns=["L", "R", "R", "R"], row_styles=rs))
    s.append(gap(4))
    s.extend(figure("chart_pnl_waterfall.png", 17.0,
                    "Figure 1. The night per-order bridge. After the 78% restaurant pass-through, rider, packaging and store cost, a \u20b9475 night "
                    "order ends at \u2212\u20b924.36; before the \u20b970.23 store cost it contributes +\u20b945.87."))
    return s
