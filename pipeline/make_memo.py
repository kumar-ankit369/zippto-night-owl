"""Build the strictly one-page CFO memo (A4) from the validated answer files."""
from __future__ import annotations

import os
import sys

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import BaseDocTemplate, Frame, PageTemplate, Paragraph, Table, TableStyle

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from report_common import *  # noqa: E402

OUT = os.path.join(REPORT, "CFO_Memo_1page.pdf")
W, H = A4
LM = RM = 1.5 * cm
BAND = 2.92 * cm
FOOT_Y = 1.55 * cm
CW = 17.7

# ---------------------------------------------------------------- memo-specific styles
S["MCalloutT"] = ParagraphStyle("MCalloutT", fontName="Segoe-Bold", fontSize=7.7, leading=9.8, textColor=TEAL_DARK, spaceAfter=2.4)
S["MCalloutB"] = ParagraphStyle("MCalloutB", fontName="Segoe", fontSize=9.25, leading=12.7, textColor=INK, spaceAfter=2.0)
S["MCalloutS"] = ParagraphStyle("MCalloutS", fontName="Segoe", fontSize=8.2, leading=11.2, textColor=SLATE, spaceAfter=0)
S["MH"] = ParagraphStyle("MH", fontName="Segoe-Bold", fontSize=10.7, leading=13.2, textColor=INK, spaceBefore=6, spaceAfter=2.2)
S["MEv"] = ParagraphStyle("MEv", fontName="Segoe-Bold", fontSize=9.35, leading=12.0, textColor=INK, spaceBefore=5.0, spaceAfter=1.4)
S["MBody"] = ParagraphStyle("MBody", fontName="Segoe", fontSize=8.65, leading=11.65, textColor=SLATE, spaceAfter=0)
S["MBullet"] = ParagraphStyle("MBullet", fontName="Segoe", fontSize=8.5, leading=11.45, textColor=SLATE, leftIndent=9.5, bulletIndent=0.5, spaceAfter=1.8)
S["MCell"] = ParagraphStyle("MCell", fontName="Segoe", fontSize=7.75, leading=9.7, textColor=SLATE)
S["MCellR"] = ParagraphStyle("MCellR", parent=S["MCell"], alignment=2)
S["MCellB"] = ParagraphStyle("MCellB", parent=S["MCell"], fontName="Segoe-Bold", textColor=INK)
S["MCellBR"] = ParagraphStyle("MCellBR", parent=S["MCellB"], alignment=2)
S["MFoot"] = ParagraphStyle("MFoot", fontName="Segoe", fontSize=6.7, leading=8.6, textColor=MUTED)


def m(text: str, style: str = "MBody") -> Paragraph:
    return Paragraph(text, S[style])


def mb(text: str) -> Paragraph:
    return Paragraph(text, S["MBullet"], bulletText="\u2022")


def _col(x: float) -> str:
    return "#0f766e" if x >= 0 else "#dc2626"


def pv(p: float) -> str:
    t = pval(p)
    return "p" + (t if t.startswith("<") else "=" + t)


# ---------------------------------------------------------------- page furniture
def on_page(c, doc):
    c.saveState()
    # header band
    c.setFillColor(NAVY)
    c.rect(0, H - BAND, W, BAND, fill=1, stroke=0)
    c.setFillColor(TEAL)
    c.rect(0, H - BAND, W, 2.2, fill=1, stroke=0)
    # faint accent block on the right (matches the report cover)
    c.setFillColor(colors.HexColor("#0e1a2c"))
    c.rect(W - 6.4 * cm, H - BAND + 2.2, 6.4 * cm, BAND - 2.2, fill=1, stroke=0)

    c.setFont("Segoe-Bold", 7.3)
    c.setFillColor(TEAL)
    c.drawString(LM, H - 0.98 * cm, "ZIPPTO  \u00b7  NIGHT OWL")
    c.setFont("Segoe", 7.0)
    c.setFillColor(colors.HexColor("#94a3b8"))
    from reportlab.pdfbase import pdfmetrics as _pm
    brand_w = _pm.stringWidth("ZIPPTO  \u00b7  NIGHT OWL", "Segoe-Bold", 7.3)
    c.drawString(LM + brand_w + 12, H - 0.98 * cm, "CFO MEMO  \u00b7  ARE LATE-NIGHT ORDERS MAKING OR LOSING MONEY?")
    c.drawRightString(W - RM, H - 0.98 * cm, "21 DECEMBER 2026")

    c.setFont("Segoe-Bold", 16.4)
    c.setFillColor(WHITE)
    title = "Stop giving away the night: charge \u20b925, keep dense cities"
    c.drawString(LM, H - 1.82 * cm, title)
    c.setFont("Segoe", 8.1)
    c.setFillColor(colors.HexColor("#cbd5e1"))
    c.drawString(LM, H - 2.42 * cm,
                 "Decision memo for the CFO  \u00b7  56 nights after launch  \u00b7  29,343 night orders  \u00b7  42,000-customer randomised experiment")
    c.setFont("Segoe", 7.4)
    c.setFillColor(colors.HexColor("#94a3b8"))
    c.drawRightString(W - RM, H - 2.42 * cm, "Prepared by Ankit Kumar")

    # footer
    c.setStrokeColor(BORDER)
    c.setLineWidth(0.6)
    c.line(LM, 1.08 * cm, W - RM, 1.08 * cm)
    c.setFont("Segoe", 6.6)
    c.setFillColor(MUTED)
    from reportlab.pdfbase import pdfmetrics as _pm
    foot = ("Full evidence: report \u00a702\u201305 & appendix  \u00b7  dashboard " + DASH
            + "  \u00b7  code, SQL, notebook & PDFs " + REPO)
    while _pm.stringWidth(foot, "Segoe", 6.6) > (W - LM - RM) - 26 and len(foot) > 40:
        foot = foot.replace("code, SQL, notebook & PDFs", "code & PDFs").replace(" & appendix", "")
    c.drawString(LM, 0.72 * cm, foot)
    c.setFont("Segoe-Bold", 6.8)
    c.setFillColor(SLATE)
    c.drawRightString(W - RM, 0.72 * cm, "1 / 1")
    c.restoreState()


def decision_box(lines):
    inner = [Paragraph("DECISION", S["MCalloutT"])]
    inner += [Paragraph(t, S["MCalloutB"]) for t in lines]
    t = Table([[inner]], colWidths=[CW * cm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), TEAL_TINT),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
        ("LINEBEFORE", (0, 0), (0, -1), 3.4, TEAL),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6.5),
    ]))
    return t


def scenario_table():
    by = {s["scenario"][0]: s for s in E["scenarios"]}
    A, B, C, D = by["A"], by["B"], by["C"], by["D"]

    def row(label, s, delta, bold=False):
        cm = s["cm"]
        cmpo = s["cm_per_order"]
        col = _col(cm)
        dcol = _col(delta) if delta is not None else "#64748b"
        dtxt = "\u2014" if delta is None else ("+" if delta > 0 else "\u2212") + "\u20b9" + inum(abs(delta) / 1e5, 2) + " L"
        return [label, inum(s["orders"]), f'<font color="{col}">{lakh(cm, 2, True)}</font>',
                f'<font color="{col}">{inr(cmpo, 2, True)}</font>', f'<font color="{dcol}">{dtxt}</font>']

    rows = [["Scenario (night, 56 nights, today\u2019s order mix)", "Night orders", "Night CM", "CM / order", "vs status quo"]]
    rows.append(row("A  Status quo: free delivery for half, 4 cities", A, None))
    rows.append(row("B  Charge \u20b925 night fee to everyone, all 4 cities", B, B["cm"] - A["cm"]))
    rows.append(row("<b>C  \u20b925 fee + exit Gurugram &amp; Hyderabad at night (recommended)</b>", C, C["cm"] - A["cm"], bold=True))
    rows.append(row("D  Gurugram &amp; Hyderabad night only (exit Bengaluru + Mumbai)", D, D["cm"] - A["cm"]))
    cs = {}
    for ci in range(5):
        cs[(3, ci)] = "MCellB" if ci == 0 else "MCellBR"
    t = table(rows, widths=[7.55, 2.1, 2.75, 2.35, 2.95], aligns=["L", "R", "R", "R", "R"],
              cell_styles=cs, row_styles={3: {"bg": TEAL_TINT}}, pad_v=2.5, pad_h=4.0)
    return t


def build_story():
    o = E["outcomes"]
    ol = E["order_level"]
    conv, freq, tcm, dayo, daycm = (o["night_trial_conversion"], o["night_orders_per_customer"],
                                    o["total_cm_per_customer"], o["day_orders_per_customer"], o["day_cm_per_customer"])

    night_cm = NIGHT["cm"]
    day_cm = DAY["cm"]
    cm_po = ECON_NIGHT["cm_po"]
    day_cm_po = ECON_DAY["cm_po"]
    pre_po = ECON_NIGHT["cm_before_store_po"]
    store_po = ECON_NIGHT["store_cost_po"]
    be_ctrl = Q5["control"]["breakeven_orders_per_store_night"]
    be_blend = Q5["blended (actual mix)"]["breakeven_orders_per_store_night"]
    stores = Q5B
    n_pos = sum(1 for r in stores if r["cm_per_order_control_fee"] > 0)
    gur_hy = [r for r in stores if r["city"] in ("Gurugram", "Hyderabad")]
    gh_lo = min(r["cm_per_order_control_fee"] for r in gur_hy)
    gh_hi = max(r["cm_per_order_control_fee"] for r in gur_hy)
    gh_ops = [r["orders_per_store_night"] for r in gur_hy]
    keep = [r for r in stores if r["city"] in ("Bengaluru", "Mumbai")]
    keep_lo = sorted(keep, key=lambda r: r["cm_per_order_control_fee"])[:2]
    by = {s["scenario"][0]: s for s in E["scenarios"]}
    A, B, C = by["A"], by["B"], by["C"]
    swing = C["cm"] - A["cm"]
    fee_gain = B["cm"] - A["cm"]
    exit_gain = C["cm"] - B["cm"]
    # pre-store CM at the 25 fee forgone in GUR+HYD = store-night CM at the 25 fee + store cost
    gh_pre25 = sum(r["store_night_cm_control_fee_lakh"] + 2300.0 * r["nights"] / 1e5 for r in gur_hy)
    # stress test: restore the fee, lose 10% of night orders, store cost unchanged
    ctrl_pre = Q5["control"]["cm_before_store_po"]
    cm_dip = A["orders"] * 0.90 * ctrl_pre - A["store_cost"]
    store_save_8 = 8 * 56 * 2300.0 / 1e5
    n15 = Q8[True]["discount_pct_of_gmv"]

    s = []
    s.append(decision_box([
        "<b>End blanket free delivery at night. Restore the \u20b925 night fee and keep night service only where stores are dense "
        "\u2014 Bengaluru and Mumbai. Fix store density or pause night in Gurugram and Hyderabad.</b>",
        f"On today\u2019s order mix the plan serves <b>{inum(C['orders'])} night orders</b> and turns night contribution margin from "
        f"<b>{lakh(A['cm'], 2)}</b> to <b>{lakh(C['cm'], 2, True)}</b> over 56 nights (+<b>{lakh(swing, 2)}</b>) with no new customers assumed. "
        "Approve the fee switch now and the Gurugram/Hyderabad night pause as a four-week pilot.",
    ]))
    s.append(Spacer(1, 6))
    s.append(kpi_strip([
        (inr(cm_po, 2, True), "NIGHT CM / ORDER", "today, free delivery live", _col(cm_po)),
        (lakh(night_cm, 2, True), "NIGHT CM \u00b7 56 NIGHTS", f"vs +{lakh(day_cm, 2)} in the day", _col(night_cm)),
        (inr(tcm["diff"], 2, True), "FREE DELIVERY: TOTAL CM / CUST.", f"8 weeks \u00b7 95% CI {inr_s(tcm['ci_low'])} to {inr_s(tcm['ci_high'])}", _col(tcm["diff"])),
        (lakh(C["cm"], 2, True), "RECOMMENDED PLAN", f"fee + BLR/Mumbai \u00b7 {inum(C['orders'])} orders", _col(C["cm"])),
    ], width=CW))
    s.append(Spacer(1, 2))

    # ---------------- evidence
    s.append(m("Three pieces of evidence", "MH"))

    s.append(m('<font color="#0f766e">Evidence 1</font> \u00b7 Night loses \u20b924.36 an order today \u2014 and the \u20b925 giveaway is most of the damage', "MEv"))
    s.append(m(
        f"Night orders contribute <b>{inr(cm_po, 2)} per order ({lakh(night_cm, 2)} on {inum(NIGHT['orders'])} orders)</b>, against "
        f"<b>{inr(day_cm_po, 2, True)} per order and {lakh(day_cm, 2, True)}</b> in the day. Before the \u20b92,300 per store-night fixed cost they earn "
        f"<b>{inr(pre_po, 2, True)}</b>: the loss is store density, not demand or discounting. Stores average {inum(NIGHT['orders'] / 896, 1)} night orders "
        f"against a <b>{be_ctrl} break-even at the \u20b925 fee</b> ({be_blend} at today\u2019s blended fee), so each order carries \u20b9{store_po:.2f} of store cost. "
        f"NIGHT15 reaches only {n15:.1f}% of night GMV and does not raise AOV.", "MBody"))

    s.append(m('<font color="#0f766e">Evidence 2</font> \u00b7 The randomised test shows free delivery bought a fading habit, not new customers', "MEv"))
    s.append(m(
        f"Across 42,000 assigned customers over 8 weeks, trial conversion rose {pp(conv['diff'] * 100, 2)} "
        f"({pv(conv['p_value'])}; underpowered, minimum detectable effect 1.12 pp) and night ordering rose "
        f"<b>{pct(freq['rel_lift_pct'], 1, True)}</b> ({pv(freq['p_value'])}). "
        f"But the weekly lift faded from {pct(E['weekly'][0]['night_orders_lift_pct'], 1, True)} in week 1 to "
        f"{pct(E['weekly'][-1]['night_orders_lift_pct'], 1, True)} in week 8 ({pv(E['weekly'][-1]['orders_p'])}) while the cost did not: "
        f"night CM fell <b>{inr(ol['cm']['diff'], 2)} per order</b> and total CM fell <b>{inr(tcm['diff'], 2)} per customer</b> "
        f"(95% CI {inr_s(tcm['ci_low'])} to {inr_s(tcm['ci_high'])}). AOV was flat ({inr_s(ol['gmv']['diff'])} per order, {pv(ol['gmv']['p'])}), "
        f"there was <b>no day halo</b> (day orders {neg(dayo['diff'], 3, 'num')}/customer, {pv(dayo['p_value'])}; day CM {inr_s(daycm['diff'])}, {pv(daycm['p_value'])}), "
        f"and free delivery would have needed <b>+71.7% more orders</b> to break even. Steady state \u2248 zero lift.", "MBody"))

    s.append(m('<font color="#0f766e">Evidence 3</font> \u00b7 Price first, footprint second, discounting never', "MEv"))
    s.append(m(
        f"Restoring \u20b925 lifts night CM to <b>{lakh(B['cm'], 2)} ({inr(B['cm_per_order'], 2)}/order)</b> without assuming any volume change \u2014 "
        f"+{lakh(fee_gain, 2)} on the same orders. <b>{n_pos} of 16 stores</b> then clear break-even \u2014 all 8 in Bengaluru and Mumbai. "
        f"All 8 Gurugram and Hyderabad stores run {min(gh_ops):.0f}\u2013{max(gh_ops):.0f} orders a night and lose <b>{inr(abs(gh_hi), 2)} to {inr(abs(gh_lo), 2)} per order</b> "
        f"even with the fee: pausing them at night saves \u20b9{store_save_8:.2f} L of store cost for \u20b9{(store_save_8 - exit_gain / 1e5):.2f} L of forgone contribution, "
        f"net <b>+{lakh(exit_gain, 2)}</b>. The result is Scenario C below.", "MBody"))
    s.append(Spacer(1, 3.5))
    s.append(scenario_table())

    # ---------------- risks
    s.append(m("Risks, and how we manage them", "MH"))
    s.append(mb(
        "<b>Demand dips when the fee returns \u2014 the main risk.</b> The weekly free-vs-control gap implies roughly 5\u201310% fewer night orders "
        f"for one to two weeks. Stress test: a 10% drop in night orders with store cost unchanged still ends at {lakh(cm_dip, 2)} "
        f"versus {lakh(A['cm'], 2)} today ({lakh(cm_dip - A['cm'], 2)} better). "
        "Trigger: revisit if Bengaluru/Mumbai night orders fall more than 15% below run-rate for two consecutive weeks."))
    s.append(mb(
        "<b>The \u20b92,300 store-night cost must be avoidable.</b> If stores stay open anyway, exiting Gurugram/Hyderabad at night saves nothing and "
        "forgoes contribution (Scenario C would be worse than B). Run it as a four-week pilot; daytime is unaffected because there is no day halo to lose."))
    s.append(mb(
        "<b>Margins at the keepers are thin.</b> " + ", ".join(f"{r['store_id']} +{inr(r['cm_per_order_control_fee'], 2)}" for r in keep_lo)
        + " per order are the weakest Bengaluru/Mumbai stores; at control ordering rates the fee-only Bengaluru/Mumbai plan is roughly break-even "
        "(+<b>\u20b90.11 L</b> on 17,678 orders). Track weekly by store."))
    s.append(mb(
        f"<b>Quality gap, separate from pricing.</b> Night refunds are {pct(Q6[True]['refund_rate_pct'], 2)} vs {pct(Q6[False]['refund_rate_pct'], 2)} in the day "
        f"and cancellations {pct(Q6B[True]['cancellation_rate_pct'], 2)} vs {pct(Q6B[False]['cancellation_rate_pct'], 2)}, and lateness does "
        "not explain them. Quantified, not yet causally attributed \u2014 add reason codes and review rider/store quality."))
    s.append(mb(
        "<b>What the evidence cannot say.</b> Eight-week window only, no pre-launch night baseline, conversion trial underpowered "
        "(MDE 1.12 pp), no items/marketing/overhead data, forecast excludes holidays, and the raw uncleaned file overstates the lift. "
        "The fee and footprint cases rest on observed orders and costs, not on extrapolated growth."))
    return s


def main():
    os.makedirs(REPORT, exist_ok=True)
    doc = BaseDocTemplate(OUT, pagesize=A4, leftMargin=LM, rightMargin=RM, topMargin=BAND + 0.42 * cm,
                          bottomMargin=FOOT_Y, title="Zippto Night Owl \u2014 CFO memo (1 page)", author="Ankit Kumar",
                          subject="Decision memo: end blanket free night delivery, restore \u20b925 fee, focus Bengaluru and Mumbai",
                          creator="Zippto Night Owl analysis pipeline")
    frame = Frame(LM, FOOT_Y, W - LM - RM, H - BAND - 0.42 * cm - FOOT_Y, id="memo",
                  leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc.addPageTemplates([PageTemplate(id="memo", frames=[frame], onPage=on_page)])
    doc.build(build_story())
    pages = doc.page
    if pages != 1:
        raise SystemExit(f"CFO memo must be exactly 1 page, but built {pages} pages")
    print(f"wrote {OUT} ({pages} page, {os.path.getsize(OUT)/1e3:.0f} KB)")


if __name__ == "__main__":
    main()
