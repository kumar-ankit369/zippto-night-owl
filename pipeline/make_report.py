"""Assemble the full PDF report from the section builders (two-pass for 'Page X of Y')."""
from __future__ import annotations

import os
import sys

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.platypus import BaseDocTemplate, Frame, PageTemplate, NextPageTemplate, PageBreak

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from report_common import *  # noqa: E402
from report_sections_a import build_cover, sec_exec, sec_dq, sec_economics  # noqa: E402
from report_sections_b import sec_questions, sec_experiment, sec_experiment_could_be_wrong, sec_recommendation  # noqa: E402
from report_sections_c import sec_bonus, sec_ai, sec_limits, sec_appendix  # noqa: E402

OUT = os.path.join(REPORT, "Zippto_Night_Owl_Report.pdf")
TOTAL_PAGES = [0]

W, H = A4
LM = RM = 1.65 * cm
BODY_BOTTOM = 1.72 * cm
BODY_TOP_MARGIN = 1.72 * cm


def draw_body(c, doc):
    c.saveState()
    n = doc.page
    total = TOTAL_PAGES[0]
    # header
    c.setFont("Segoe-Bold", 6.6)
    c.setFillColor(TEAL_DARK)
    c.drawString(LM, H - 1.02 * cm, "ZIPPTO  \u00b7  NIGHT OWL")
    c.setFont("Segoe", 6.6)
    c.setFillColor(MUTED)
    c.drawString(LM + 2.55 * cm, H - 1.02 * cm, "Are late-night orders making or losing money?   \u00b7   Full analysis report")
    c.drawRightString(W - RM, H - 1.02 * cm, FOOT_DATE)
    c.setStrokeColor(BORDER)
    c.setLineWidth(0.6)
    c.line(LM, H - 1.18 * cm, W - RM, H - 1.18 * cm)
    # footer
    c.line(LM, 1.22 * cm, W - RM, 1.22 * cm)
    c.setFont("Segoe", 6.5)
    c.setFillColor(MUTED)
    c.drawString(LM, 0.82 * cm, "Dashboard: " + DASH + "   \u00b7   Code, SQL, notebook & data: " + REPO)
    c.setFont("Segoe-Bold", 6.8)
    c.setFillColor(SLATE)
    c.drawRightString(W - RM, 0.82 * cm, f"Page {n} of {total}" if total else f"Page {n}")
    # thin accent at the very top
    c.setFillColor(TEAL)
    c.rect(0, H - 0.22 * cm, W, 0.22 * cm, fill=1, stroke=0)
    c.restoreState()


def build_story():
    story = [NextPageTemplate("body"), PageBreak()]
    story += sec_exec()
    story += sec_dq()
    story += sec_economics()
    story += sec_questions()
    story += sec_experiment()
    story += sec_experiment_could_be_wrong()
    story += sec_recommendation()
    story += sec_bonus()
    story += sec_ai()
    story += sec_limits()
    story += sec_appendix()
    return story


def build(path: str, count_only: bool = False):
    doc = BaseDocTemplate(path, pagesize=A4, leftMargin=LM, rightMargin=RM, topMargin=BODY_TOP_MARGIN,
                          bottomMargin=BODY_BOTTOM, title="Zippto Night Owl \u2014 Are late-night orders making or losing money?",
                          author="Ankit Kumar", subject="Night-order unit economics, experiment readout and recommendation",
                          creator="Zippto Night Owl analysis pipeline")
    fw = W - LM - RM
    fh = H - BODY_TOP_MARGIN - BODY_BOTTOM
    cover_frame = Frame(LM, BODY_BOTTOM, fw, fh, id="cover", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    body_frame = Frame(LM, BODY_BOTTOM, fw, fh, id="body", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc.addPageTemplates([
        PageTemplate(id="cover", frames=[cover_frame], onPage=build_cover),
        PageTemplate(id="body", frames=[body_frame], onPage=draw_body),
    ])
    doc.build(build_story())
    return doc.page


def main():
    os.makedirs(REPORT, exist_ok=True)
    TOTAL_PAGES[0] = 0
    n = build(OUT, count_only=True)
    TOTAL_PAGES[0] = n
    build(OUT)
    print(f"wrote {OUT} ({n} pages, {os.path.getsize(OUT)/1e6:.2f} MB)")


if __name__ == "__main__":
    main()
