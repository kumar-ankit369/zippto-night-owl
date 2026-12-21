"""Build the charts used in the PDF report and CFO memo.

Reads answers/results.json, answers/experiment_results.json,
answers/forecast_daily.csv and data/processed/delivered.parquet and writes
PNG files into report/charts/. Run from the project root:

    python pipeline/make_charts.py
"""
from __future__ import annotations

import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib import font_manager

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ANS = os.path.join(ROOT, "answers")
OUT = os.path.join(ROOT, "report", "charts")
os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------- fonts / theme
for fname in ("segoeui.ttf", "segoeuib.ttf", "seguisb.ttf"):
    path = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", fname)
    if os.path.exists(path):
        font_manager.fontManager.addfont(path)
FAMILY = "Segoe UI"
try:
    font_manager.findfont(FAMILY, fallback_to_default=False)
except Exception:  # pragma: no cover - non-Windows fallback
    FAMILY = "DejaVu Sans"
plt.rcParams.update({
    "font.family": FAMILY,
    "font.size": 10,
    "axes.edgecolor": "#cbd5e1",
    "axes.labelcolor": "#334155",
    "axes.titlecolor": "#0f172a",
    "axes.titleweight": "bold",
    "xtick.color": "#475569",
    "ytick.color": "#475569",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.facecolor": "white",
    "savefig.dpi": 200,
    "savefig.bbox": "tight",
})
INK, TEAL, RED, AMBER, BLUE = "#0f1c2e", "#0d9488", "#dc2626", "#d97706", "#2563eb"
SLATE, GRID, LIGHT = "#64748b", "#e2e8f0", "#f1f5f9"

with open(os.path.join(ANS, "results.json"), encoding="utf-8") as fh:
    R = json.load(fh)
with open(os.path.join(ANS, "experiment_results.json"), encoding="utf-8") as fh:
    E = json.load(fh)
NIGHT, DAY, POST = R["pnl"]["night"], R["pnl"]["day"], R["pnl"]["post_launch"]
CLEAN = R["cleaning"]
Q = R["sql"]


def save(fig, name: str) -> None:
    path = os.path.join(OUT, name)
    fig.savefig(path)
    plt.close(fig)
    print("wrote", os.path.relpath(path, ROOT))


def money_lakh(v: float, digits: int = 2) -> str:
    return ("\u2212" if v < 0 else "+") + f"\u20b9{abs(v) / 1e5:,.{digits}f} L"


# ---------------------------------------------------------------- 1. P&L waterfall (night per order)
def chart_pnl_waterfall() -> None:
    n = NIGHT
    fee_po = n["delivery_fee"] / n["orders"]
    comm_po = 0.22 * (n["net_gmv_po"] - n["discount"] / n["orders"])
    restaurant_po = (n["net_gmv_po"] - n["discount"] / n["orders"]) - comm_po
    refunds_po = n["refunds"] / n["orders"]
    # (label, kind, value) kind: total -> bar from 0; delta -> floating change
    steps = [
        ("GMV", "total", n["aov"]),
        ("Refunds", "delta", refunds_po),
        ("Discounts", "delta", -n["discount"] / n["orders"]),
        ("Restaurant share (78%)", "delta", -restaurant_po),
        ("Delivery fee", "delta", fee_po),
        ("Net revenue", "total", n["net_revenue_po"]),
        ("Rider (night)", "delta", -58.0),
        ("Packaging", "delta", -7.0),
        ("Store cost", "delta", -n["store_cost_po"]),
        ("CM / order", "total", n["cm_per_order"]),
    ]
    fig, ax = plt.subplots(figsize=(9.2, 4.3))
    running = 0.0
    prev_top = 0.0
    for i, (label, kind, val) in enumerate(steps):
        if kind == "total":
            bottom, height = (0.0, val) if val >= 0 else (val, -val)
            color = INK if label == "GMV" else (TEAL if label == "Net revenue" else RED)
            running = val
            top = val
        else:
            start = running
            running = start + val
            bottom, height = (running, -val) if val < 0 else (start, val)
            color = "#cbd5e1" if label.startswith("Restaurant") else (RED if val < 0 else BLUE)
            top = running
        ax.bar(i, height, bottom=bottom, width=0.62, color=color,
               edgecolor="white", linewidth=0.8, zorder=3)
        # connector from previous bar top to this bar
        if i > 0:
            ax.plot([i - 1 + 0.31, i - 0.31], [prev_top, prev_top], color="#94a3b8", lw=0.8, ls=":", zorder=2)
        y_text = bottom + height + 9 if val >= 0 else bottom - 9
        txt = f"\u20b9{val:,.1f}" if kind == "total" else (("+" if val > 0 else "\u2212") + f"\u20b9{abs(val):,.1f}")
        col = color if kind == "total" or label.startswith("Delivery") else "#334155"
        if label in ("Delivery fee",):
            col = BLUE
        ax.text(i, y_text, txt, ha="center", va="bottom" if val >= 0 else "top",
                fontsize=8.8, color=col, fontweight="bold" if kind == "total" else "normal")
        prev_top = top
    ax.axhline(0, color="#475569", lw=0.9)
    labels = ["GMV", "Refunds", "Discounts", "Restaurant\nshare (78%)", "Delivery\nfee", "Net\nrevenue",
              "Rider\n(night)", "Packaging", "Store\ncost", "CM /\norder"]
    ax.set_xticks(range(len(steps)))
    ax.set_xticklabels(labels, fontsize=8.3)
    ax.set_ylabel("\u20b9 per night order")
    ax.set_ylim(-95, 600)
    ax.set_title("Where a night order's \u20b9475 of GMV goes (per order, 56 nights, post-launch)", loc="left", fontsize=12)
    ax.grid(axis="y", color=GRID, lw=0.8, zorder=0)
    ax.set_axisbelow(True)
    ax.text(0.0, -0.24,
            "Net revenue = 22% \u00d7 (net GMV \u2212 discount) + delivery fee. Delivery fee averages \u20b911.58 because half of night orders "
            "were in the free-delivery arm; control paid \u20b925.\nBefore the \u20b970.23 store cost the night order is +"
            f"\u20b9{n['cm_before_store_po']:.2f}; the fixed store cost turns it into \u2212\u20b9{abs(n['cm_per_order']):.2f}.",
            transform=ax.transAxes, fontsize=8.4, color=SLATE, va="top")
    save(fig, "chart_pnl_waterfall.png")


# ---------------------------------------------------------------- 2. CM per order by hour
def chart_cm_by_hour() -> None:
    df = pd.read_parquet(os.path.join(ROOT, "data", "processed", "delivered.parquet"))
    post = df[df["is_post_launch"]]
    g = post.groupby("hour_ist").agg(orders=("order_id", "count"), cm=("cm", "sum")).reindex(range(24))
    g["cm_po"] = g["cm"] / g["orders"]
    fig, ax = plt.subplots(figsize=(9.2, 3.6))
    colors = []
    for h in range(24):
        if h <= 3:
            colors.append(RED)
        elif h >= 22:
            colors.append(AMBER)
        else:
            colors.append(TEAL)
    vals = g["cm_po"].fillna(0).values
    bars = ax.bar(range(24), vals, color=colors, width=0.78, zorder=3)
    for h in (4, 5):
        ax.text(h, 5, "closed", ha="center", va="bottom", fontsize=8, color=SLATE, rotation=90)
    ax.axhline(0, color="#475569", lw=0.9)
    for h in range(24):
        v = vals[h]
        if abs(v) > 1:
            ax.text(h, v + (4 if v >= 0 else -4), f"{v:+.0f}".replace("-", "\u2212"), ha="center",
                    va="bottom" if v >= 0 else "top", fontsize=7.4, color="#334155")
    ax.set_xticks(range(24))
    ax.set_xticklabels([f"{h:02d}" for h in range(24)], fontsize=8.5)
    ax.set_xlabel("Hour of day (IST)")
    ax.set_ylabel("\u20b9 contribution margin / order")
    ax.set_ylim(-42, 118)
    ax.set_title("Contribution margin per order by hour: night hours 00\u201303 lose \u20b924\u201325; 04\u201305 are closed", loc="left", fontsize=11.5)
    ax.grid(axis="y", color=GRID, lw=0.8, zorder=0)
    ax.set_axisbelow(True)
    save(fig, "chart_cm_by_hour.png")


# ---------------------------------------------------------------- 3. City x fee arm
def chart_city_arm() -> None:
    rows = sorted(Q["Q4"], key=lambda r: ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"].index(r["city"]))
    cities = [r["city"] for r in rows]
    ctrl = [r["cm_per_order_control"] for r in rows]
    free = [r["cm_per_order_free_delivery"] for r in rows]
    blend = [r["cm_per_order_blended"] for r in rows]
    x = range(len(cities))
    w = 0.36
    fig, ax = plt.subplots(figsize=(8.4, 3.9))
    b1 = ax.bar([i - w / 2 for i in x], ctrl, width=w, color=TEAL, label="Control (\u20b925 night fee)", zorder=3)
    b2 = ax.bar([i + w / 2 for i in x], free, width=w, color=RED, label="Free delivery (\u20b90 night fee)", zorder=3)
    ax.scatter(x, blend, marker="D", s=34, color=INK, zorder=5, label="Blended (actual mix)")
    ax.axhline(0, color="#475569", lw=0.9)
    for bars in (b1, b2):
        for b in bars:
            v = b.get_height()
            ax.text(b.get_x() + b.get_width() / 2, v + (2.5 if v >= 0 else -2.5), f"{v:+.1f}".replace("-", "\u2212"),
                    ha="center", va="bottom" if v >= 0 else "top", fontsize=8.5, color="#334155")
    for i, v in enumerate(blend):
        ax.text(i, v + 3.0, f"blended {v:+.1f}".replace("-", "\u2212"), ha="center", va="bottom", fontsize=8.2, color=INK, fontweight="bold")
    ax.set_xticks(list(x))
    ax.set_xticklabels(cities)
    ax.set_ylabel("\u20b9 CM per night order")
    ax.set_ylim(-82, 34)
    ax.set_title("Night CM per order by city and fee arm: only BLR/Mumbai clear \u20b925-fee break-even", loc="left", fontsize=11.5)
    ax.grid(axis="y", color=GRID, lw=0.8, zorder=0)
    ax.legend(frameon=False, fontsize=8.6, loc="lower left", ncol=3)
    ax.set_axisbelow(True)
    save(fig, "chart_city_arm.png")


# ---------------------------------------------------------------- 4. Store scorecard
def chart_store_scorecard() -> None:
    rows = sorted(Q["Q5b"], key=lambda r: r["cm_per_order_control_fee"])
    ids = [r["store_id"] for r in rows]
    vals = [r["cm_per_order_control_fee"] for r in rows]
    opn = [r["orders_per_store_night"] for r in rows]
    cols = [TEAL if v > 0 else RED for v in vals]
    fig, ax = plt.subplots(figsize=(8.6, 5.2))
    bars = ax.barh(range(len(ids)), vals, color=cols, height=0.72, zorder=3)
    ax.axvline(0, color="#475569", lw=0.9)
    for i, v in enumerate(vals):
        ax.text(v + (1.2 if v >= 0 else -1.2), i, f"{v:+.2f}".replace("-", "\u2212"),
                va="center", ha="left" if v >= 0 else "right", fontsize=8.4, color="#334155")
    ax.set_yticks(range(len(ids)))
    ax.set_yticklabels([f"{sid} \u00b7 {o:.1f}/night" for sid, o in zip(ids, opn)], fontsize=8.2)
    ax.set_xlim(-60, 34)
    ax.set_xlabel("\u20b9 CM per night order at the \u20b925-fee benchmark (Q5b)")
    ax.set_title("Store scorecard: 8 of 16 night stores clear break-even at the \u20b925 fee", loc="left", fontsize=11.5)
    ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)
    ax.set_axisbelow(True)
    save(fig, "chart_store_scorecard.png")


# ---------------------------------------------------------------- 5. Experiment novelty
def chart_experiment_novelty() -> None:
    wk = E["weekly"]
    weeks = [w["exp_week"] for w in wk]
    diff = [w["orders_per_customer_diff"] for w in wk]
    lo = [w["orders_ci_low"] for w in wk]
    hi = [w["orders_ci_high"] for w in wk]
    err = [[d - l for d, l in zip(diff, lo)], [h - d for d, h in zip(diff, hi)]]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 3.8), gridspec_kw={"width_ratios": [1.12, 1]})
    ax1.errorbar(weeks, diff, yerr=err, fmt="o", color=TEAL, ecolor="#94a3b8", elinewidth=1.3, capsize=3, ms=5, zorder=4)
    ax1.plot(weeks, diff, color=TEAL, lw=1.4, alpha=0.65, zorder=3)
    ax1.axhline(0, color="#475569", lw=0.9)
    for w, d, h in zip(weeks, diff, hi):
        dtxt = "0.000" if abs(d) < 0.0005 else f"{d:+.3f}".replace("-", "\u2212")
        ax1.text(w, h + 0.0022, dtxt, ha="center", va="bottom", fontsize=7.8, color="#334155")
    ax1.set_xticks(weeks)
    ax1.set_xticklabels([f"W{w}" for w in weeks])
    ax1.set_ylabel("Night orders / customer, free \u2212 control")
    ax1.set_ylim(-0.006, 0.047)
    ax1.set_title("Novelty: frequency lift fades to zero", loc="left", fontsize=10.8)
    ax1.grid(axis="y", color=GRID, lw=0.8, zorder=0)
    ax1.text(0.02, 0.95, "trend \u22120.0034/week (p \u2248 5\u00d710\u207b\u00b9\u2074)", transform=ax1.transAxes, fontsize=8, color=SLATE, va="top")

    ax2.plot(weeks, [w["cm_per_customer_t"] for w in wk], "-o", color=RED, ms=4, lw=1.8, label="Free delivery")
    ax2.plot(weeks, [w["cm_per_customer_c"] for w in wk], "-o", color=TEAL, ms=4, lw=1.8, label="Control")
    ax2.axhline(0, color="#475569", lw=0.9)
    ax2.set_xticks(weeks)
    ax2.set_xticklabels([f"W{w}" for w in weeks])
    ax2.set_ylabel("\u20b9 night CM / assigned customer / week")
    ax2.set_title("Cost never fades: \u2212\u20b93.2 to \u2212\u20b93.4 every week", loc="left", fontsize=10.8)
    ax2.set_ylim(-3.85, 0.55)
    ax2.grid(axis="y", color=GRID, lw=0.8, zorder=0)
    ax2.legend(frameon=False, fontsize=8.4, loc="upper right")
    fig.text(0.125, -0.035, "Night orders per customer difference (free \u2212 control), 95% CI, full 42,000-customer panel. Weeks 1\u20138 = 28 Sep \u2013 22 Nov 2026.",
             fontsize=8, color=SLATE)
    fig.tight_layout()
    save(fig, "chart_experiment_novelty.png")


# ---------------------------------------------------------------- 6. Forecast
def chart_forecast() -> None:
    df = pd.read_parquet(os.path.join(ROOT, "data", "processed", "delivered.parquet"))
    post = df[df["is_post_launch"] & df["is_night"]]
    night_by_day = post.groupby(post["ts_ist"].dt.normalize()).size()
    start = pd.Timestamp("2026-09-28")
    days = pd.date_range("2026-10-19", "2026-11-22", freq="D")  # last 5 weeks for context (keeps chart readable)
    actual = [int(night_by_day.get(d, 0)) for d in days]
    fd = pd.read_csv(os.path.join(ANS, "forecast_daily.csv"), parse_dates=["date"])
    fig, ax = plt.subplots(figsize=(9.4, 3.9))
    ax.fill_between(fd["date"], fd["lo95"], fd["hi95"], color=BLUE, alpha=0.12, label="95% interval", lw=0)
    ax.fill_between(fd["date"], fd["lo80"], fd["hi80"], color=BLUE, alpha=0.20, label="80% interval", lw=0)
    ax.plot(days, actual, color=TEAL, lw=1.9, label="Actual night orders")
    ax.plot(fd["date"], fd["forecast_orders"], color=AMBER, lw=2.2, ls="--", label="Forecast (28 nights)")
    ax.axvline(pd.Timestamp("2026-11-22"), color="#64748b", lw=0.9, ls=":")
    ax.text(pd.Timestamp("2026-10-20"), 610, "Actual: last 5 of 8 weeks shown", fontsize=8.2, color=SLATE)
    ax.text(pd.Timestamp("2026-11-24"), 610, "Forecast: 23 Nov \u2013 20 Dec", fontsize=8.2, color=AMBER, fontweight="bold")
    ax.set_ylim(380, 650)
    ax.set_ylabel("Night orders per night")
    ax.set_title("4-week night-demand forecast: ~14,000 orders (95% CI 13,441\u201314,564), drifting \u22120.9%/week", loc="left", fontsize=11.5)
    ax.grid(axis="y", color=GRID, lw=0.8, zorder=0)
    ax.legend(frameon=False, fontsize=8.3, loc="lower left", ncol=4)
    import matplotlib.dates as mdates
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=mdates.MO))
    save(fig, "chart_forecast.png")


# ---------------------------------------------------------------- 7. Scenarios
def chart_scenarios() -> None:
    sc = E["scenarios"]
    picks = [
        ("A. Status quo\n(free delivery, 4 cities)", sc[0]["cm"]),
        ("B. Charge \u20b925 to all\n(4 cities)", sc[1]["cm"]),
        ("C. \u20b925 fee + exit\nGUR & HYD at night", sc[2]["cm"]),
        ("D. GUR + HYD night\n(status quo)", sc[3]["cm"]),
    ]
    fig, ax = plt.subplots(figsize=(8.2, 3.2))
    labels = [p[0] for p in picks][::-1]
    vals = [p[1] for p in picks][::-1]
    cols = [TEAL if v > 0 else RED for v in vals]
    bars = ax.barh(range(len(vals)), vals, color=cols, height=0.62, zorder=3)
    ax.axvline(0, color="#475569", lw=0.9)
    for i, v in enumerate(vals):
        txt = money_lakh(v)
        ax.text(v + (18000 if v >= 0 else -18000), i, txt, va="center", ha="left" if v >= 0 else "right", fontsize=9, color="#334155", fontweight="bold")
    ax.set_yticks(range(len(vals)))
    ax.set_yticklabels(labels, fontsize=8.6)
    ax.set_xlim(-950000, 420000)
    ax.set_xlabel("Night contribution margin over 56 nights (\u20b9)")
    ax.set_title("What the decision is worth: 56-night night CM under each scenario (orders held constant)", loc="left", fontsize=11.2)
    ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)
    ax.set_axisbelow(True)
    save(fig, "chart_scenarios.png")


if __name__ == "__main__":
    chart_pnl_waterfall()
    chart_cm_by_hour()
    chart_city_arm()
    chart_store_scorecard()
    chart_experiment_novelty()
    chart_forecast()
    chart_scenarios()
    print("charts done")
