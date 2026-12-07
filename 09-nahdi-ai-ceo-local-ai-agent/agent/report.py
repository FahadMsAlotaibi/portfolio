"""Board report PDF generator (reportlab + matplotlib charts)."""
import json
import os
from datetime import datetime

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from reportlab.lib import colors  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle  # noqa: E402
from reportlab.lib.units import cm  # noqa: E402
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak  # noqa: E402

from config import REPORTS_DIR, DISCLAIMER, LATEST_MONTH  # noqa: E402
from agent import db, tools  # noqa: E402

GREEN = "#00843D"
LIGHT = "#7CC49A"
G = colors.HexColor(GREEN)


def _chart(fig, name, folder):
    p = os.path.join(folder, name)
    fig.tight_layout()
    fig.savefig(p, dpi=150)
    plt.close(fig)
    return p


def _style_ax(ax, title):
    ax.set_title(title, fontsize=11, color="#222", loc="left", fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.25)


def _tbl(rows, widths=None):
    t = Table(rows, colWidths=widths, hAlign="LEFT")
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), G), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                           ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 8),
                           ("GRID", (0, 0), (-1, -1), 0.3, colors.lightgrey),
                           ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F8F4")])]))
    return t


def build_board_report():
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    folder = os.path.join(REPORTS_DIR, f"charts_{ts}")
    os.makedirs(folder, exist_ok=True)

    # ---------- charts
    m = db.q("SELECT month, SUM(revenue_sar)/1e6 rev, SUM(CASE WHEN channel='Online App' THEN revenue_sar ELSE 0 END)/1e6 onl "
             "FROM monthly_sales GROUP BY month ORDER BY month")
    fig, ax = plt.subplots(figsize=(8, 3))
    ax.plot(m.month, m.rev, color=GREEN, lw=2, label="Total revenue")
    ax.plot(m.month, m.onl, color="#E8A33D", lw=2, label="Online App")
    ax.set_xticks(m.month[::3])
    ax.tick_params(axis="x", rotation=45, labelsize=7)
    ax.set_ylabel("SAR million")
    ax.legend(frameon=False, fontsize=8)
    _style_ax(ax, "Monthly revenue, Jan 2023 - Nov 2025")
    c1 = _chart(fig, "revenue.png", folder)

    reg = db.q("""WITH s AS (SELECT branch_id, SUM(revenue_sar-cost_sar) gp, SUM(revenue_sar) rev FROM monthly_sales WHERE month LIKE '2025%' GROUP BY branch_id),
                  e AS (SELECT branch_id, SUM(rent+salaries+utilities+marketing) ox FROM expenses WHERE month LIKE '2025%' GROUP BY branch_id)
                  SELECT b.region, 100.0*SUM(s.gp-e.ox)/SUM(s.rev) nm FROM branches b JOIN s ON s.branch_id=b.id JOIN e ON e.branch_id=b.id
                  GROUP BY b.region ORDER BY nm""")
    fig, ax = plt.subplots(figsize=(4, 3))
    ax.barh(reg.region, reg.nm, color=[("#C0392B" if v < 0 else GREEN) for v in reg.nm])
    ax.set_xlabel("Net margin % (2025 YTD)")
    _style_ax(ax, "Net margin by region")
    c2 = _chart(fig, "regions.png", folder)

    cat = db.q("SELECT category, 100.0*SUM(revenue_sar-cost_sar)/SUM(revenue_sar) gm FROM monthly_sales "
               "WHERE month LIKE '2025%' GROUP BY category ORDER BY gm")
    fig, ax = plt.subplots(figsize=(4, 3))
    ax.barh(cat.category.str.replace(" & ", " &\n"), cat.gm, color=LIGHT)
    ax.barh(cat.category.iloc[-1:].str.replace(" & ", " &\n"), cat.gm.iloc[-1:], color=GREEN)
    ax.tick_params(axis="y", labelsize=7)
    ax.set_xlabel("Gross margin %")
    _style_ax(ax, "Gross margin by category")
    c3 = _chart(fig, "categories.png", folder)

    # ---------- data
    fin = json.loads(tools.financial_summary(2025))
    kpi = json.loads(tools.kpi_dashboard(12))
    br = json.loads(tools.branch_performance(year=2025, top_n=5, worst=True))
    inv = json.loads(tools.inventory_alerts(60))
    hr = json.loads(tools.hr_analytics())
    dec = db.q("SELECT timestamp, decision FROM decision_log ORDER BY id DESC LIMIT 5")

    ss = getSampleStyleSheet()
    H1 = ParagraphStyle("H1", parent=ss["Heading1"], textColor=G, fontSize=20)
    H2 = ParagraphStyle("H2", parent=ss["Heading2"], textColor=G, fontSize=13, spaceBefore=8)
    P = ParagraphStyle("P", parent=ss["BodyText"], fontSize=9.5, leading=13)
    S = ParagraphStyle("S", parent=P, fontSize=7, textColor=colors.grey)

    path = os.path.join(REPORTS_DIR, f"Board_Report_{ts}.pdf")
    doc = SimpleDocTemplate(path, pagesize=A4, topMargin=1.6 * cm, bottomMargin=1.5 * cm, leftMargin=1.8 * cm, rightMargin=1.8 * cm,
                            title="Nahdi Board Report")
    yoy = fin.get("growth_pct_vs_jan_nov_2024") or fin.get("yoy_growth_pct", {})
    story = [
        Paragraph("Nahdi Medical Company - Executive Board Report", H1),
        Paragraph(f"Prepared by the AI CEO Agent (local) on {datetime.now():%d %B %Y %H:%M}. Data through {LATEST_MONTH}.", P),
        Paragraph(DISCLAIMER, S), Spacer(1, 8),
        Paragraph("1. Executive summary", H2),
        Paragraph(f"2025 year-to-date (Jan-Nov) revenue is <b>{fin['revenue']}</b> ({yoy.get('revenue')}% like-for-like YoY) with "
                  f"net profit of <b>{fin['net_profit']}</b> ({yoy.get('net_profit')}% YoY) and gross margin of "
                  f"{fin['gross_margin_pct']}%. The Online App remains the growth engine, while the Asir region is loss-making "
                  f"({len(br['loss_making_branches'])} loss-making branches). {inv['expiring_soon']['line_items']} inventory lines "
                  f"worth {inv['expiring_soon']['value_at_risk']} expire within 60 days. Saudization is "
                  f"{hr['saudization_pct']}% vs a 40% target for 2026.", P),
        Spacer(1, 6), Image(c1, width=17 * cm, height=6.4 * cm),
        Paragraph("2. KPIs vs 2026 targets", H2),
        _tbl([["Metric", "Current", "2026 target", "Status"]] +
             [[k["metric"], k["current"], f"{k['target_2026']} {k['unit']}", k["status"]] for k in kpi["vs_2026_targets"]],
             [6 * cm, 3 * cm, 4 * cm, 3.5 * cm]),
        PageBreak(),
        Paragraph("3. Regions and categories", H2),
        Table([[Image(c2, width=8.4 * cm, height=6.3 * cm), Image(c3, width=8.4 * cm, height=6.3 * cm)]]),
        Paragraph("4. Weakest branches (2025 YTD net profit)", H2),
        _tbl([["Branch", "Region", "Revenue", "Net profit", "Net margin %"]] +
             [[b["branch"], b["region"], b["revenue"], b["net_profit"], b["net_margin_pct"]] for b in br["branches"]],
             [5.5 * cm, 3 * cm, 3 * cm, 3 * cm, 2.5 * cm]),
        Paragraph("5. Inventory risks (next 60 days)", H2),
        _tbl([["Product", "Branches", "Units", "Value at risk"]] +
             [[p["product"], p["branches"], p["units"], p["value"]] for p in inv["expiring_soon"]["by_product"]],
             [6.5 * cm, 2.5 * cm, 2.5 * cm, 3.5 * cm]),
        Paragraph(f"Items below reorder level: {inv['below_reorder_level']['count']}.", P),
        Paragraph("6. People", H2),
        Paragraph(f"Active headcount {hr['active_headcount']}; Saudization {hr['saudization_pct']}% (target 40%); "
                  f"12-month turnover {hr['turnover_last_12m_pct']}%; pharmacist turnover {hr['pharmacist_turnover_last_12m_pct']}% "
                  f"(target below 15%). Highest pharmacist turnover: " +
                  ", ".join(f"{c['city']} {c['turnover_pct']}%" for c in hr.get("pharmacist_turnover_by_city_top5", [])[:3]) + ".", P),
        Paragraph("7. Recent CEO decisions", H2),
        _tbl([["Time", "Decision"]] + [[r.timestamp, Paragraph(str(r.decision)[:300], P)] for r in dec.itertuples()],
             [3.5 * cm, 13 * cm]),
        Paragraph("8. Recommendations for the Board", H2),
        Paragraph("(1) Decide on the two loss-making Abha branches per the Expansion Approval Policy (closure/relocation with Saudi "
                  "staff redeployment). (2) Accelerate Online App investment toward the 22% online-share target. (3) Launch "
                  "near-expiry redistribution and markdowns immediately. (4) Fund the Jeddah pharmacist retention allowance and "
                  "Saudi graduate hiring to close the Saudization gap.", P),
    ]
    doc.build(story)
    return path
