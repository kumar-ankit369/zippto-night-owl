"""Shared ReportLab styles, helpers and data loaders for the PDF deliverables."""
from __future__ import annotations

import json
import os
import re

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.enums import TA_LEFT, TA_RIGHT, TA_CENTER, TA_JUSTIFY
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, Paragraph, Spacer, Table, TableStyle)
from reportlab.platypus.flowables import HRFlowable
from reportlab.lib.utils import ImageReader

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANS = os.path.join(ROOT, "answers")
REPORT = os.path.join(ROOT, "report")
CHARTS = os.path.join(REPORT, "charts")

REPO = "github.com/kumar-ankit369/zippto-night-owl"
DASH = "kumar-ankit369.github.io/zippto-night-owl"
REPO_URL = "https://github.com/kumar-ankit369/zippto-night-owl"
DASH_URL = "https://kumar-ankit369.github.io/zippto-night-owl/"
FOOT_DATE = "21 December 2026"

# ---------------------------------------------------------------- fonts
_WIN = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")


def _reg(name: str, filename: str, fallback: str | None = None) -> None:
    path = os.path.join(_WIN, filename)
    if os.path.exists(path):
        pdfmetrics.registerFont(TTFont(name, path))
    elif fallback:
        pdfmetrics.registerFont(TTFont(name, fallback))


_reg("Segoe", "segoeui.ttf")
_reg("Segoe-Bold", "segoeuib.ttf", "segoeui.ttf")
_reg("Segoe-Italic", "segoeuii.ttf", "segoeui.ttf")
_reg("Segoe-BoldItalic", "segoeuiz.ttf", "segoeuib.ttf")
pdfmetrics.registerFontFamily("Segoe", normal="Segoe", bold="Segoe-Bold", italic="Segoe-Italic", boldItalic="Segoe-BoldItalic")

# ---------------------------------------------------------------- palette
NAVY = colors.HexColor("#0b1220")
CARD = colors.HexColor("#111c2f")
CARD_BORDER = colors.HexColor("#22324a")
INK = colors.HexColor("#0f172a")
SLATE = colors.HexColor("#334155")
MUTED = colors.HexColor("#64748b")
TEAL = colors.HexColor("#0d9488")
TEAL_DARK = colors.HexColor("#0f766e")
RED = colors.HexColor("#dc2626")
AMBER = colors.HexColor("#b45309")
BLUE = colors.HexColor("#2563eb")
BORDER = colors.HexColor("#e2e8f0")
PANEL = colors.HexColor("#f8fafc")
TEAL_TINT = colors.HexColor("#f0fdfa")
RED_TINT = colors.HexColor("#fef2f2")
AMBER_TINT = colors.HexColor("#fffbeb")
WHITE = colors.white

# ---------------------------------------------------------------- styles
S: dict[str, ParagraphStyle] = {}


def _st(name: str, **kw) -> ParagraphStyle:
    base = dict(fontName="Segoe", fontSize=9.3, leading=13.1, textColor=SLATE, spaceAfter=5)
    base.update(kw)
    S[name] = ParagraphStyle(name, **base)
    return S[name]


_st("Body", spaceAfter=5.2)
_st("BodyTight", spaceAfter=2.4)
_st("BodyJust", alignment=TA_JUSTIFY, spaceAfter=5.6)
_st("Lead", fontName="Segoe", fontSize=10.9, leading=15.8, textColor=INK, spaceAfter=8)
_st("H1", fontName="Segoe-Bold", fontSize=19.5, leading=23.5, textColor=INK, spaceBefore=2, spaceAfter=4)
_st("H2", fontName="Segoe-Bold", fontSize=12.6, leading=16, textColor=INK, spaceBefore=11, spaceAfter=4)
_st("H3", fontName="Segoe-Bold", fontSize=10.2, leading=13.2, textColor=INK, spaceBefore=7, spaceAfter=2.5)
_st("Kicker", fontName="Segoe-Bold", fontSize=7.2, leading=9.2, textColor=TEAL_DARK, spaceAfter=1.5)
_st("Small", fontSize=7.8, leading=10.4, textColor=MUTED, spaceAfter=3)
_st("Caption", fontSize=7.6, leading=10.0, textColor=MUTED, spaceBefore=2, spaceAfter=8)
_st("Bullet", leftIndent=11, bulletIndent=1, spaceAfter=2.8, leading=12.8)
_st("BulletTight", leftIndent=11, bulletIndent=1, spaceAfter=1.4, leading=12.4)
_st("Cell", fontSize=7.8, leading=10.0, textColor=SLATE)
_st("CellR", fontSize=7.8, leading=10.0, textColor=SLATE, alignment=TA_RIGHT)
_st("CellC", fontSize=7.8, leading=10.0, textColor=SLATE, alignment=TA_CENTER)
_st("CellB", fontName="Segoe-Bold", fontSize=7.8, leading=10.0, textColor=INK)
_st("CellBR", fontName="Segoe-Bold", fontSize=7.8, leading=10.0, textColor=INK, alignment=TA_RIGHT)
_st("CellHead", fontName="Segoe-Bold", fontSize=7.4, leading=9.4, textColor=WHITE)
_st("CellHeadR", fontName="Segoe-Bold", fontSize=7.4, leading=9.4, textColor=WHITE, alignment=TA_RIGHT)
_st("CellHeadC", fontName="Segoe-Bold", fontSize=7.4, leading=9.4, textColor=WHITE, alignment=TA_CENTER)
_st("CalloutTitle", fontName="Segoe-Bold", fontSize=7.8, leading=10.2, textColor=TEAL_DARK, spaceAfter=2.5)
_st("CalloutBody", fontSize=9.0, leading=12.8, textColor=INK, spaceAfter=2.5)
_st("CalloutBullet", fontSize=9.0, leading=12.8, textColor=INK, leftIndent=10, bulletIndent=1, spaceAfter=2.2)
_st("KpiVal", fontName="Segoe-Bold", fontSize=16.5, leading=19.5, textColor=INK, alignment=TA_CENTER)
_st("KpiLbl", fontName="Segoe-Bold", fontSize=6.8, leading=8.6, textColor=MUTED, alignment=TA_CENTER)
_st("KpiSub", fontSize=7.0, leading=9.0, textColor=MUTED, alignment=TA_CENTER)

CELL_STYLE = {"L": "Cell", "R": "CellR", "C": "CellC"}
CELL_BOLD_STYLE = {"L": "CellB", "R": "CellBR", "C": "CellB"}
HEAD_STYLE = {"L": "CellHead", "R": "CellHeadR", "C": "CellHeadC"}

# ---------------------------------------------------------------- formatting


def esc(s) -> str:
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def inum(x: float, d: int = 0) -> str:
    if x is None or (isinstance(x, float) and (x != x)):
        return "—"
    neg = x < 0
    s = f"{abs(x):.{d}f}"
    if "." in s:
        ip, fp = s.split(".")
        fp = "." + fp
    else:
        ip, fp = s, ""
    if len(ip) > 3:
        last3, rest, parts = ip[-3:], ip[:-3], []
        while len(rest) > 2:
            parts.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            parts.insert(0, rest)
        ip = ",".join(parts) + "," + last3
    return ("\u2212" if neg else "") + ip + fp


def inr(x: float, d: int = 0, sign: bool = False, dash: bool = False) -> str:
    if x is None or (isinstance(x, float) and x != x):
        return "—"
    if dash and abs(x) < 0.005:
        return "—"
    if x < 0:
        pre = "\u2212\u20b9"
    else:
        pre = "+\u20b9" if sign else "\u20b9"
    return pre + inum(abs(x), d)


def inr_s(x: float, d: int = 2, dash: bool = False) -> str:
    return inr(x, d, True, dash)


def lakh(x: float, d: int = 2, sign: bool = False) -> str:
    if x is None or (isinstance(x, float) and x != x):
        return "—"
    pre = "\u2212\u20b9" if x < 0 else ("+\u20b9" if sign else "\u20b9")
    return pre + inum(abs(x) / 1e5, d) + " L"


def pct(x: float, d: int = 1, sign: bool = False) -> str:
    if x is None or (isinstance(x, float) and x != x):
        return "—"
    pre = ("\u2212" if x < 0 else "+") if sign else ("\u2212" if x < 0 else "")
    return pre + inum(abs(x), d) + "%"


def pp(x: float, d: int = 2) -> str:
    if x is None or (isinstance(x, float) and x != x):
        return "—"
    return ("\u2212" if x < 0 else "+") + inum(abs(x), d) + " pp"


def pval(p: float) -> str:
    if p is None or (isinstance(p, float) and p != p):
        return "—"
    if p < 0.0001:
        return "<0.0001"
    if p < 0.001:
        return "<0.001"
    return f"{p:.3f}"


def neg(x: float, d: int = 2, kind: str = "inr") -> str:
    """Coloured signed money/number markup for table cells."""
    s = inr_s(x, d) if kind == "inr" else (pp(x, d) if kind == "pp" else f"{x:+.{d}f}")
    col = "#dc2626" if x < 0 else "#0f766e"
    return f'<font color="{col}">{s}</font>'


def b(x) -> str:
    return f"<b>{x}</b>"


def rs_clean(text: str) -> str:
    """Convert the 'Rs' notation in answers.json into typographic rupee strings."""
    s = text
    s = s.replace(">=", "\u2265").replace("<=", "\u2264").replace(" -> ", " \u2192 ").replace("->", "\u2192")
    s = s.replace("x more common", "\u00d7 more common").replace("1.5x", "1.5\u00d7")
    s = re.sub(r"-Rs\s?", "\u2212\u20b9", s)
    s = re.sub(r"\+Rs\s?", "+\u20b9", s)
    s = re.sub(r"Rs\s?", "\u20b9", s)
    s = s.replace(" -", " \u2212").replace("--", "\u2212")
    # tidy double spaces / stray spaces before punctuation
    s = re.sub(r"\s+([,.;:])", r"\1", s)
    return s


def clean_cell(text: str) -> str:
    return text.replace("Rs ", "\u20b9").replace("-Rs", "\u2212\u20b9").replace("Rs\u2212", "\u2212\u20b9")


# ---------------------------------------------------------------- data
def load_json(name: str):
    with open(os.path.join(ANS, name), encoding="utf-8") as fh:
        return json.load(fh)


R = load_json("results.json")
E = load_json("experiment_results.json")
CLEAN = R["cleaning"]
PNL = R["pnl"]
NIGHT, DAY, POST, PRE = PNL["night"], PNL["day"], PNL["post_launch"], PNL["pre_launch"]
SQL = R["sql"]
ANS_D = R["answers"]
Q1 = SQL["Q1"][0]
Q2 = {r["band"]: r for r in SQL["Q2"]}
Q3 = {r["band"]: r for r in SQL["Q3"]}
Q4 = {r["city"]: r for r in SQL["Q4"]}
Q5 = {r["fee_regime"]: r for r in SQL["Q5"]}
Q5B = sorted(SQL["Q5b"], key=lambda r: -r["cm_per_order_control_fee"])
Q6 = {bool(r["is_night"]): r for r in SQL["Q6"]}
Q6B = {bool(r["is_night"]): r for r in SQL["Q6b"]}
Q7 = {r["band"]: r for r in SQL["Q7"]}
Q8 = {bool(r["is_night"]): r for r in SQL["Q8"]}
Q9 = {r["segment"]: r for r in SQL["Q9"]}
Q10 = {r["experiment_group"]: r for r in SQL["Q10"]}
Q11 = {r["experiment_group"]: r for r in SQL["Q11"]}
Q11B = {r["experiment_group"]: r for r in SQL["Q11b"]}
Q12 = SQL["Q12"]

BANDS = ["Night 00-04", "Morning 06-12", "Afternoon 12-16", "Evening 16-20", "Late 20-24"]
BAND_LABELS = {"Night 00-04": "Night 00\u201304", "Morning 06-12": "Morning 06\u201312", "Afternoon 12-16": "Afternoon 12\u201316",
               "Evening 16-20": "Evening 16\u201320", "Late 20-24": "Late 20\u201324"}


def _post_frame():
    import pandas as pd
    df = pd.read_parquet(os.path.join(ROOT, "data", "processed", "delivered.parquet"))
    return df[df["is_post_launch"]].copy()


def seg_econ(sub) -> dict:
    orders = len(sub)
    d = {
        "orders": orders,
        "gmv": float(sub["gmv"].sum()),
        "refunds": float(sub["refund_amt"].sum()),
        "net_gmv": float(sub["net_gmv"].sum()),
        "discount": float(sub["discount"].sum()),
        "delivery_fee": float(sub["delivery_fee"].sum()),
        "net_revenue": float(sub["net_revenue"].sum()),
        "rider": float(sub["rider_cost"].sum()),
        "packaging": float(sub["packaging_cost"].sum()),
        "store_cost": float(sub["store_cost"].sum()),
        "cm_before_store": float(sub["cm_before_store"].sum()),
        "cm": float(sub["cm"].sum()),
        "commission": float((0.22 * (sub["net_gmv"] - sub["discount"])).sum()),
    }
    for k in ("gmv", "refunds", "net_gmv", "discount", "delivery_fee", "net_revenue", "rider", "packaging",
              "store_cost", "cm_before_store", "cm", "commission"):
        d[k + "_po"] = d[k] / orders if orders else float("nan")
    return d


try:
    _post = _post_frame()
    ECON_NIGHT = seg_econ(_post[_post["is_night"]])
    ECON_DAY = seg_econ(_post[~_post["is_night"]])
    ECON_ALL = seg_econ(_post)
except Exception as exc:  # pragma: no cover
    print("warning: could not load delivered.parquet for day/total per-order table:", exc)
    ECON_NIGHT = ECON_DAY = ECON_ALL = None

# sanity: the parquet segmentation must equal results.json
if ECON_NIGHT is not None:
    assert abs(ECON_NIGHT["cm"] - NIGHT["cm"]) < 1.0, (ECON_NIGHT["cm"], NIGHT["cm"])
    assert abs(ECON_DAY["cm"] - DAY["cm"]) < 1.0, (ECON_DAY["cm"], DAY["cm"])
    assert ECON_ALL["orders"] == POST["orders"]

HALO = R["halo"]
FW = R["forecast_weekly"]
FC = R["forecast"]
FD_BT = FC["backtest"]

# ---------------------------------------------------------------- flowable helpers


def P(text: str, style: str = "Body") -> Paragraph:
    return Paragraph(text, S[style])


def gap(h: float = 4) -> Spacer:
    return Spacer(1, h)


def bullet(text: str, style: str = "Bullet") -> Paragraph:
    return Paragraph(text, S[style], bulletText="\u2022")


def bullets(items, style: str = "Bullet"):
    return [bullet(t, style) for t in items]


def rule(color=BORDER, width=0.7, before=0, after=6):
    return HRFlowable(width="100%", thickness=width, color=color, spaceBefore=before, spaceAfter=after)


def section(kicker: str, title: str, lead: str | None = None):
    out = [P(kicker.upper(), "Kicker"), P(title, "H1"), rule(color=TEAL, width=1.1, after=7)]
    if lead:
        out.append(P(lead, "Lead"))
    return out


def table(rows, widths, aligns=None, header=True, cell_styles=None, row_styles=None, font_size=None,
          header_bg=NAVY, zebra=True, bold_first_col=False, last_row_bg=None, pad_v=3.4, pad_h=4.0,
          repeat_rows=1, grid_top=True, empty_text="—"):
    """Build a styled ReportLab table.

    rows: list of lists of str (may contain simple markup). First row is the header when header=True.
    widths: list of column widths in cm. aligns: list of 'L'|'R'|'C' per column.
    cell_styles: optional dict {(row, col): 'CellB'|'CellBR'|...} overriding cell style.
    row_styles: optional dict {row_idx: dict(bg=..., bold=True, text_color=...)} applied to data rows
                (row index is the index in `rows`, including the header row).
    """
    ncols = len(widths)
    aligns = aligns or ["L"] + ["R"] * (ncols - 1)
    cell_styles = cell_styles or {}
    row_styles = row_styles or {}
    data = []
    style_cmds = [
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), pad_h),
        ("RIGHTPADDING", (0, 0), (-1, -1), pad_h),
        ("TOPPADDING", (0, 0), (-1, -1), pad_v),
        ("BOTTOMPADDING", (0, 0), (-1, -1), pad_v + 0.4),
    ]
    for ri, row in enumerate(rows):
        out_row = []
        is_head = header and ri == 0
        rs = row_styles.get(ri, {})
        for ci in range(ncols):
            val = row[ci] if ci < len(row) else ""
            val = empty_text if val is None or val == "" else str(val)
            if is_head:
                st = HEAD_STYLE[aligns[ci]]
            else:
                st = cell_styles.get((ri, ci))
                if st is None:
                    if bold_first_col and ci == 0:
                        st = "CellBR" if aligns[ci] == "R" else ("CellB" if aligns[ci] == "L" else "CellB")
                    else:
                        st = CELL_STYLE[aligns[ci]]
            out_row.append(Paragraph(val, S[st]))
        data.append(out_row)
    t = Table(data, colWidths=[w * cm for w in widths], repeatRows=repeat_rows if header else 0)
    if header:
        style_cmds += [
            ("BACKGROUND", (0, 0), (-1, 0), header_bg),
            ("TOPPADDING", (0, 0), (-1, 0), 4.2),
            ("BOTTOMPADDING", (0, 0), (-1, 0), 4.6),
            ("LINEBELOW", (0, 0), (-1, 0), 0.6, header_bg),
        ]
    if zebra and len(rows) > (2 if header else 1):
        style_cmds.append(("ROWBACKGROUNDS", (0, 1 if header else 0), (-1, -1), [WHITE, PANEL]))
    for ri, rs in row_styles.items():
        if "bg" in rs:
            style_cmds.append(("BACKGROUND", (0, ri), (-1, ri), rs["bg"]))
    if last_row_bg is not None:
        style_cmds.append(("BACKGROUND", (0, len(rows) - 1), (-1, len(rows) - 1), last_row_bg))
    # thin horizontal separators
    for ri in range(1, len(rows)):
        style_cmds.append(("LINEBELOW", (0, ri), (-1, ri), 0.35, BORDER))
    if header:
        style_cmds.append(("LINEBELOW", (0, 0), (-1, 0), 0.8, header_bg))
    t.setStyle(TableStyle(style_cmds))
    return t


def callout(title: str, body_items, kind: str = "teal", width: float = 17.7, title_color: str | None = None):
    """Coloured callout box. body_items may be strings (paragraphs) or flowables."""
    palettes = {
        "teal": (TEAL_TINT, TEAL, TEAL_DARK),
        "red": (RED_TINT, RED, RED),
        "amber": (AMBER_TINT, AMBER, AMBER),
        "slate": (PANEL, colors.HexColor("#94a3b8"), SLATE),
    }
    bg, bar, tcol = palettes[kind]
    inner = [Paragraph(title, ParagraphStyle("cot", parent=S["CalloutTitle"], textColor=tcol))]
    for item in body_items:
        if isinstance(item, str):
            if item.startswith("\u2022 "):
                inner.append(Paragraph(item[2:], S["CalloutBullet"], bulletText="\u2022"))
            else:
                inner.append(Paragraph(item, S["CalloutBody"]))
        else:
            inner.append(item)
    t = Table([[inner]], colWidths=[width * cm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
        ("LINEBEFORE", (0, 0), (0, -1), 3.2, bar),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    return t


def kpi_strip(items, width: float = 17.7, bg=PANEL):
    """items: list of (value, label, sub, colour_hex)."""
    n = len(items)
    cw = width / n
    vals = [Paragraph(f'<font color="{it[3]}">{it[0]}</font>', S["KpiVal"]) for it in items]
    lbls = [Paragraph(it[1].upper(), S["KpiLbl"]) for it in items]
    subs = [Paragraph(it[2], S["KpiSub"]) for it in items]
    t = Table([vals, lbls, subs], colWidths=[cw * cm] * n)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
        ("LINEBEFORE", (1, 0), (1, -1), 0.4, BORDER),
        ("LINEBEFORE", (2, 0), (2, -1), 0.4, BORDER),
        ("LINEBEFORE", (3, 0), (3, -1), 0.4, BORDER),
        ("TOPPADDING", (0, 0), (-1, 0), 8),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 0),
        ("TOPPADDING", (0, 1), (-1, 1), 2),
        ("BOTTOMPADDING", (0, 1), (-1, 1), 1),
        ("TOPPADDING", (0, 2), (-1, 2), 0),
        ("BOTTOMPADDING", (0, 2), (-1, 2), 8),
        ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    return t


def figure(name: str, width: float = 17.0, caption: str | None = None):
    from reportlab.platypus import KeepTogether
    path = name if os.path.isabs(name) else os.path.join(CHARTS, name)
    iw, ih = ImageReader(path).getSize()
    h = width * ih / iw
    img = Image(path, width=width * cm, height=h * cm)
    img.hAlign = "CENTER"
    parts = [Spacer(1, 2), img]
    if caption:
        parts.append(Paragraph(caption, S["Caption"]))
    return [KeepTogether(parts)]


def link(url: str, text: str | None = None) -> str:
    return f'<link href="{url}" color="#0f766e">{esc(text or url)}</link>'


def section_page(title: str, kicker: str, lead: str | None = None, first: bool = False):
    from reportlab.platypus import PageBreak
    out = [] if first else [PageBreak()]
    out += section(kicker, title, lead)
    return out
