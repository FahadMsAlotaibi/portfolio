"""High-level business tools for the CEO agent. Every tool returns compact JSON text."""
import json
import re
from datetime import date, datetime, timedelta

from config import AS_OF_DATE, LATEST_MONTH
from agent import db

AS_OF = date.fromisoformat(AS_OF_DATE)


def _m(x):
    """Format SAR amounts compactly."""
    if x is None:
        return None
    x = float(x)
    if abs(x) >= 1e6:
        return f"{x/1e6:,.2f}M SAR"
    if abs(x) >= 1e3:
        return f"{x/1e3:,.1f}K SAR"
    return f"{x:,.0f} SAR"


def _pct(a, b):
    return round(100.0 * (a - b) / b, 1) if b else None


def _out(obj):
    return json.dumps(obj, ensure_ascii=False, default=str)


def _year(y, default=2025):
    try:
        y = int(str(y)[:4])
        return y if 2023 <= y <= 2025 else default
    except Exception:
        return default


# --------------------------------------------------------------------------------------- 1
def _fin(months_like, month_max=None):
    cond = "month LIKE ?"
    params = [months_like]
    if month_max:
        cond += " AND month <= ?"
        params.append(month_max)
    s = db.q(f"SELECT SUM(revenue_sar) rev, SUM(cost_sar) cogs, SUM(transactions) tx FROM monthly_sales WHERE {cond}",
             params).iloc[0]
    e = db.q(f"SELECT SUM(rent) rent, SUM(salaries) sal, SUM(utilities) util, SUM(marketing) mkt, COUNT(DISTINCT month) n "
             f"FROM expenses WHERE {cond}", params).iloc[0]
    rev, cogs = float(s.rev or 0), float(s.cogs or 0)
    opex = float(e.rent + e.sal + e.util + e.mkt) if rev else 0.0
    gp = rev - cogs
    return dict(rev=rev, cogs=cogs, gp=gp, opex=opex, net=gp - opex, rent=e.rent, sal=e.sal, util=e.util, mkt=e.mkt,
                tx=float(s.tx or 0), months=int(e.n or 0))


def financial_summary(year=2025):
    """Revenue, gross profit, margin, opex, net profit and YoY growth for a year."""
    y = _year(year)
    cur = _fin(f"{y}%")
    out = {"year": y, "months_of_data": cur["months"], "source": "SQLite tables monthly_sales + expenses",
           "revenue": _m(cur["rev"]), "gross_profit": _m(cur["gp"]),
           "gross_margin_pct": round(100 * cur["gp"] / cur["rev"], 1),
           "opex": _m(cur["opex"]),
           "opex_breakdown": {"salaries": _m(cur["sal"]), "rent": _m(cur["rent"]), "utilities": _m(cur["util"]),
                              "marketing": _m(cur["mkt"])},
           "net_profit": _m(cur["net"]), "net_margin_pct": round(100 * cur["net"] / cur["rev"], 1),
           "avg_basket_sar": round(cur["rev"] / cur["tx"], 1)}
    if y > 2023:
        prev = _fin(f"{y-1}%")
        if cur["months"] < 12:  # like-for-like comparison for partial year
            lfl = _fin(f"{y-1}%", f"{y-1}-{cur['months']:02d}")
            out["note"] = (f"{y} has {cur['months']} months of data (Jan-Nov). YoY growth is like-for-like vs "
                           f"Jan-Nov {y-1}.")
            out[f"prior_year_{y-1}_full_year"] = {"revenue": _m(prev["rev"]), "net_profit": _m(prev["net"]),
                                                  "gross_margin_pct": round(100 * prev["gp"] / prev["rev"], 1)}
            out[f"run_rate_{y}_annualized_revenue"] = _m(cur["rev"] / cur["months"] * 12)
            prev = lfl
        if cur["months"] == 12 and y == 2024:
            out["note"] = ("Growth below is 2024 full year vs 2023 full year. For 2025 vs 2024 use financial_summary(2025), "
                           "which compares Jan-Nov 2025 with Jan-Nov 2024.")
        out[f"growth_pct_{y}_vs_{y-1}" if cur["months"] == 12 else f"growth_pct_vs_jan_nov_{y-1}"] = {"revenue": _pct(cur["rev"], prev["rev"]), "gross_profit": _pct(cur["gp"], prev["gp"]),
                                 "net_profit": _pct(cur["net"], prev["net"]), "opex": _pct(cur["opex"], prev["opex"])}
        out["prior_period" if cur["months"] == 12 else f"jan_nov_{y-1}"] = {"revenue": _m(prev["rev"]), "gross_profit": _m(prev["gp"]), "net_profit": _m(prev["net"]),
                               "net_margin_pct": round(100 * prev["net"] / prev["rev"], 1)}
    return _out(out)


# --------------------------------------------------------------------------------------- 2
def _branch_table(year, region=None):
    params = [f"{year}%"]
    rf = ""
    if region:
        rf = " AND (b.region LIKE ? OR b.city LIKE ?)"
        params += [f"%{region}%", f"%{region}%"]
    df = db.q(f"""
      WITH s AS (SELECT branch_id, SUM(revenue_sar) rev, SUM(revenue_sar-cost_sar) gp,
                        SUM(CASE WHEN channel='Online App' THEN revenue_sar ELSE 0 END) onl
                 FROM monthly_sales WHERE month LIKE ? GROUP BY branch_id),
           e AS (SELECT branch_id, SUM(rent+salaries+utilities+marketing) opex FROM expenses WHERE month LIKE ? GROUP BY branch_id)
      SELECT b.id, b.name, b.city, b.region, s.rev, s.gp, e.opex, s.gp-e.opex net, s.onl, b.monthly_rent
      FROM branches b JOIN s ON s.branch_id=b.id JOIN e ON e.branch_id=b.id WHERE 1=1 {rf}""",
              [params[0], params[0]] + params[1:])
    df["net_margin_pct"] = (100 * df.net / df.rev).round(1)
    df["online_share_pct"] = (100 * df.onl / df.rev).round(1)
    return df


def branch_performance(region=None, year=2025, top_n=10, worst=False):
    """Branch ranking by net profit plus a region summary."""
    y = _year(year)
    region = region if region and str(region).lower() not in ("none", "null", "all", "") else None
    try:
        top_n = max(1, min(int(top_n), 35))
    except Exception:
        top_n = 10
    worst = str(worst).lower() in ("true", "1", "yes")
    df = _branch_table(y, region)
    if df.empty:
        return _out({"error": f"No branches found for region/city '{region}'. Valid regions: Riyadh, Makkah/Jeddah, "
                              "Eastern/Dammam, Madinah, Asir/Abha, Qassim"})
    prev = _branch_table(y - 1, region) if y > 2023 else None
    df = df.sort_values("net", ascending=worst)
    rows = []
    for _, r in df.head(top_n).iterrows():
        row = {"branch": r["name"], "region": r.region, "revenue": _m(r.rev), "net_profit": _m(r.net),
               "net_margin_pct": r.net_margin_pct, "online_share_pct": r.online_share_pct,
               "rent_to_revenue_pct": round(100 * r.monthly_rent * 12 / (r.rev / db.scalar(
                   "SELECT COUNT(DISTINCT month) FROM monthly_sales WHERE month LIKE ?", (f"{y}%",)) * 12), 1)}
        if prev is not None:
            p = prev[prev.id == r.id]
            if not p.empty:
                row["revenue_yoy_pct_raw"] = _pct(r.rev, float(p.rev.iloc[0]))
        rows.append(row)
    full = _branch_table(y)
    reg = full.groupby("region").agg(branches=("id", "count"), rev=("rev", "sum"), net=("net", "sum")).reset_index()
    reg["rev_per_branch"] = reg.rev / reg.branches
    reg = reg.sort_values("net", ascending=True)
    region_summary = [{"region": r.region, "branches": int(r.branches), "revenue": _m(r.rev),
                       "revenue_per_branch": _m(r.rev_per_branch), "net_profit": _m(r.net),
                       "net_margin_pct": round(100 * r.net / r.rev, 1)} for _, r in reg.iterrows()]
    loss = full[full.net < 0]
    out = {"year": y, "filter_region": region or "all", "sorted_by": "net_profit " + ("ascending (worst first)" if worst else "descending (best first)"),
           "branches": rows, "region_summary_worst_first": region_summary,
           "loss_making_branches": [{"branch": r["name"], "net_profit": _m(r.net), "net_margin_pct": r.net_margin_pct}
                                    for _, r in loss.iterrows()],
           "source": "SQLite monthly_sales + expenses + branches"}
    if y == 2025:
        out["note"] = "2025 = Jan-Nov; revenue_yoy_pct_raw compares 11 months of 2025 with 12 months of 2024."
    return _out(out)


# --------------------------------------------------------------------------------------- 3
def category_channel_analysis(year=2025):
    """Revenue/margin by category and Online App vs Store channel comparison."""
    y = _year(year)
    n = db.scalar("SELECT COUNT(DISTINCT month) FROM monthly_sales WHERE month LIKE ?", (f"{y}%",))
    mm = f"{y-1}-{n:02d}"
    cat = db.q("SELECT category, SUM(revenue_sar) rev, SUM(revenue_sar-cost_sar) gp FROM monthly_sales "
               "WHERE month LIKE ? GROUP BY category", (f"{y}%",))
    catp = db.q("SELECT category, SUM(revenue_sar) rev FROM monthly_sales WHERE month LIKE ? AND month<=? GROUP BY category",
                (f"{y-1}%", mm)) if y > 2023 else None
    total = cat.rev.sum()
    cats = []
    for _, r in cat.sort_values("gp", ascending=False).iterrows():
        d = {"category": r.category, "revenue": _m(r.rev), "share_pct": round(100 * r.rev / total, 1),
             "gross_margin_pct": round(100 * r.gp / r.rev, 1), "gross_profit": _m(r.gp)}
        if catp is not None:
            d["yoy_growth_pct_like_for_like"] = _pct(r.rev, float(catp[catp.category == r.category].rev.iloc[0]))
        cats.append(d)
    ch = db.q("SELECT channel, SUM(revenue_sar) rev, SUM(revenue_sar-cost_sar) gp, SUM(transactions) tx "
              "FROM monthly_sales WHERE month LIKE ? GROUP BY channel", (f"{y}%",))
    chp = db.q("SELECT channel, SUM(revenue_sar) rev FROM monthly_sales WHERE month LIKE ? AND month<=? GROUP BY channel",
               (f"{y-1}%", mm)) if y > 2023 else None
    chans = []
    for _, r in ch.iterrows():
        d = {"channel": r.channel, "revenue": _m(r.rev), "share_pct": round(100 * r.rev / total, 1),
             "gross_margin_pct": round(100 * r.gp / r.rev, 1), "avg_basket_sar": round(r.rev / r.tx, 1),
             "transactions": int(r.tx)}
        if chp is not None:
            d["yoy_growth_pct_like_for_like"] = _pct(r.rev, float(chp[chp.channel == r.channel].rev.iloc[0]))
        chans.append(d)
    hist = db.q("SELECT substr(month,1,4) yr, ROUND(100.0*SUM(CASE WHEN channel='Online App' THEN revenue_sar END)/SUM(revenue_sar),1) "
                "online_share_pct FROM monthly_sales GROUP BY yr").to_dict("records")
    tgt = db.scalar("SELECT target FROM strategic_targets WHERE metric='Online share of revenue'")
    return _out({"year": y, "months_of_data": n, "categories_by_gross_profit": cats, "channels": chans,
                 "online_share_history": hist, "online_share_target_2026_pct": tgt,
                 "source": "SQLite monthly_sales; targets from strategic_targets"})


# --------------------------------------------------------------------------------------- 4
def _hr_turnover(where="", params=()):
    since = (AS_OF - timedelta(days=365)).isoformat()
    act = db.scalar(f"SELECT COUNT(*) FROM employees e LEFT JOIN branches b ON b.id=e.branch_id "
                    f"WHERE status='active' {where}", params) or 0
    res = db.scalar(f"SELECT COUNT(*) FROM employees e LEFT JOIN branches b ON b.id=e.branch_id "
                    f"WHERE status='resigned' AND resign_date>=? {where}", (since, *params)) or 0
    return act, res, round(100 * res / act, 1) if act else None


def kpi_dashboard(months=12):
    """Latest KPIs, trend over N months, and comparison to 2026 strategic targets."""
    try:
        months = max(2, min(int(months), 35))
    except Exception:
        months = 12
    k = db.q("SELECT * FROM kpis ORDER BY month DESC LIMIT ?", (months,)).sort_values("month")
    last, first = k.iloc[-1], k.iloc[0]
    f25 = _fin("2025%")
    f24 = _fin("2024%", "2024-11")
    _, _, ph_turn = _hr_turnover("AND e.role='Pharmacist'")
    tg = {r.metric: (r.target, r.unit) for r in db.q("SELECT * FROM strategic_targets").itertuples()}
    current = {
        "NPS": last.nps, "Customer satisfaction": last.customer_satisfaction,
        "Online share of revenue": last.online_share_pct, "Saudization": last.saudization_pct,
        "Inventory turnover": last.inventory_turnover,
        "Gross margin": round(100 * f25["gp"] / f25["rev"], 1), "Net profit margin": round(100 * f25["net"] / f25["rev"], 1),
        "Revenue growth YoY": _pct(f25["rev"], f24["rev"]), "Pharmacist turnover": ph_turn,
    }
    lower_is_better = {"Pharmacist turnover", "Inventory waste (expired stock)"}
    comp = []
    for metric, val in current.items():
        if metric in tg:
            t, unit = tg[metric]
            ok = val <= t if metric in lower_is_better else val >= t
            comp.append({"metric": metric, "current": round(float(val), 2), "target_2026": t, "unit": unit,
                         "gap": round(float(val) - t, 2), "status": "ON TRACK" if ok else "BELOW TARGET"})
    trend = {c: {"start": round(float(first[c]), 2), "latest": round(float(last[c]), 2)}
             for c in ["nps", "customer_satisfaction", "online_share_pct", "saudization_pct", "avg_basket_sar", "inventory_turnover"]}
    return _out({"period": f"{first.month} to {last.month}", "latest_month": last.month, "trend": trend,
                 "vs_2026_targets": comp, "source": "SQLite kpis + strategic_targets (+ sales/expenses/employees)"})


# --------------------------------------------------------------------------------------- 5
def hr_analytics(city=None):
    """Headcount, turnover, Saudization and payroll, optionally for a city/region."""
    city = city if city and str(city).lower() not in ("none", "null", "all", "") else None
    where, params = "", ()
    if city:
        where = "AND (b.city LIKE ? OR b.region LIKE ?)"
        params = (f"%{city}%", f"%{city}%")
    base = f"FROM employees e LEFT JOIN branches b ON b.id=e.branch_id WHERE e.status='active' {where}"
    head = db.q(f"SELECT e.role, COUNT(*) n, SUM(e.nationality_type='Saudi') saudi, ROUND(AVG(e.salary_sar)) avg_salary, "
                f"ROUND(AVG(e.performance_score),2) avg_perf {base} GROUP BY e.role", params)
    if head.empty:
        return _out({"error": f"No employees found for '{city}'"})
    total, saudi = int(head.n.sum()), int(head.saudi.sum())
    payroll = db.scalar(f"SELECT SUM(e.salary_sar) {base}", params)
    act, res, turn = _hr_turnover(where, params)
    _, ph_res, ph_turn = _hr_turnover(where + " AND e.role='Pharmacist'", params)
    tgt = db.scalar("SELECT target FROM strategic_targets WHERE metric='Saudization'")
    tturn = db.scalar("SELECT target FROM strategic_targets WHERE metric='Pharmacist turnover'")
    out = {"scope": city or "whole company", "as_of": AS_OF_DATE, "active_headcount": total,
           "saudization_pct": round(100 * saudi / total, 1), "saudization_target_2026_pct": tgt,
           "saudization_status": (f"BELOW the 2026 target by {tgt - 100 * saudi / total:.1f} percentage points (NOT yet met)"
                                  if 100 * saudi / total < tgt else "MEETS the 2026 target"),
           "headcount_by_role": [{"role": r.role, "headcount": int(r.n), "saudi_pct": round(100 * r.saudi / r.n, 1),
                                  "avg_salary_sar": int(r.avg_salary), "avg_performance": r.avg_perf}
                                 for r in head.itertuples()],
           "monthly_base_payroll": _m(payroll),
           "turnover_last_12m_pct": turn, "resignations_last_12m": res,
           "pharmacist_turnover_last_12m_pct": ph_turn, "pharmacist_resignations_last_12m": ph_res,
           "pharmacist_turnover_target_max_pct": tturn,
           "source": "SQLite employees + branches + strategic_targets"}
    if not city:
        since = (AS_OF - timedelta(days=365)).isoformat()
        byc = db.q("""SELECT b.city, SUM(e.status='active') active, SUM(e.status='resigned' AND e.resign_date>=?) resigned
                      FROM employees e JOIN branches b ON b.id=e.branch_id WHERE e.role='Pharmacist'
                      GROUP BY b.city HAVING active>0 ORDER BY 1.0*resigned/active DESC LIMIT 5""", (since,))
        out["pharmacist_turnover_by_city_top5"] = [{"city": r.city, "active": int(r.active), "resigned_12m": int(r.resigned),
                                                    "turnover_pct": round(100 * r.resigned / r.active, 1)}
                                                   for r in byc.itertuples()]
    return _out(out)


# --------------------------------------------------------------------------------------- 6
def inventory_alerts(days=60):
    """Items expiring within N days (waste risk) and items below reorder level."""
    try:
        days = max(1, min(int(days), 365))
    except Exception:
        days = 60
    lim = (AS_OF + timedelta(days=days)).isoformat()
    exp = db.q("""SELECT b.name branch, b.region, i.product, i.category, i.qty, i.expiry_date, i.qty*i.unit_cost value
                  FROM inventory i JOIN branches b ON b.id=i.branch_id
                  WHERE i.expiry_date<=? AND i.expiry_date>=? ORDER BY value DESC""", (lim, AS_OF_DATE))
    low = db.q("""SELECT b.name branch, i.product, i.category, i.qty, i.reorder_level FROM inventory i
                  JOIN branches b ON b.id=i.branch_id WHERE i.qty < i.reorder_level ORDER BY 1.0*i.qty/i.reorder_level""")
    total_val = db.scalar("SELECT SUM(qty*unit_cost) FROM inventory")
    by_prod = exp.groupby("product").agg(lines=("qty", "count"), units=("qty", "sum"), value=("value", "sum")) \
        .sort_values("value", ascending=False).reset_index()
    return _out({
        "as_of": AS_OF_DATE, "window_days": days,
        "expiring_soon": {"line_items": len(exp), "units": int(exp.qty.sum()) if len(exp) else 0,
                          "value_at_risk": _m(exp.value.sum() if len(exp) else 0),
                          "pct_of_inventory_value": round(100 * exp.value.sum() / total_val, 2) if len(exp) else 0,
                          "by_product": [{"product": r["product"], "branches": int(r.lines), "units": int(r.units),
                                          "value": _m(r.value)} for _, r in by_prod.iterrows()],
                          "top_items": [{"branch": r.branch, "product": r["product"], "qty": int(r.qty),
                                         "expiry": r.expiry_date, "value": _m(r.value)} for _, r in exp.head(8).iterrows()]},
        "below_reorder_level": {"count": len(low), "items": [{"branch": r.branch, "product": r["product"], "qty": int(r.qty),
                                                              "reorder_level": int(r.reorder_level)} for _, r in low.head(10).iterrows()]},
        "policy_hint": "See Procurement_and_Inventory_Policy.pdf for near-expiry (markdown / return-to-supplier) rules.",
        "source": "SQLite inventory + branches"})


# --------------------------------------------------------------------------------------- 7
def search_company_documents(query, k=4):
    """Semantic search over indexed company documents (PDF + Excel)."""
    from agent import rag
    if not query:
        return _out({"error": "query is required"})
    hits = rag.search(str(query), k=int(k) if str(k).isdigit() else 4)
    if not hits:
        return _out({"error": "Knowledge base is empty. Run ingest.py first."})
    return _out({"query": query, "results": [{"source": h["source"], "page": h["page"], "relevance": h["score"],
                                              "text": h["text"][:700]} for h in hits]})


# --------------------------------------------------------------------------------------- 8
FORBIDDEN = re.compile(r"\b(insert|update|delete|drop|alter|create|replace|attach|detach|pragma|vacuum|reindex|trigger)\b", re.I)


def run_sql(query):
    """Read-only SQL (SELECT/WITH only)."""
    sql = (query or "").strip().rstrip(";").strip()
    if sql.startswith("```"):
        sql = sql.strip("`").replace("sql\n", "", 1).strip()
    low = sql.lower()
    if not (low.startswith("select") or low.startswith("with")):
        return _out({"error": "Rejected: only SELECT queries are allowed."})
    if ";" in sql or FORBIDDEN.search(sql):
        return _out({"error": "Rejected: query contains a forbidden keyword or multiple statements."})
    # month is TEXT 'YYYY-MM' -> strftime() returns NULL on it; rewrite the common patterns automatically
    sql = re.sub(r"strftime\(\s*'%Y-%m'\s*,\s*([\w.]+)\s*\)", r"substr(\1,1,7)", sql, flags=re.I)
    sql = re.sub(r"strftime\(\s*'%Y'\s*,\s*([\w.]+)\s*\)", r"substr(\1,1,4)", sql, flags=re.I)
    sql = re.sub(r"strftime\(\s*'%m'\s*,\s*([\w.]+)\s*\)", r"substr(\1,6,2)", sql, flags=re.I)
    try:
        df = db.q(sql)
    except Exception as e:
        return _out({"error": f"SQL error: {e}", "hint": db.SCHEMA})
    if df.empty:
        return _out({"rows": 0, "data": [], "hint": "0 rows returned - check your WHERE filters (month is TEXT 'YYYY-MM', "
                     "use month LIKE '2025%'). Fix the query and call run_sql again.", "query_executed": sql})
    for c in df.select_dtypes("float").columns:
        df[c] = df[c].round(2)
    return _out({"rows": len(df), "data": df.head(30).to_dict("records"), "truncated": len(df) > 30,
                 "source": "SQLite (read-only run_sql)"})


# --------------------------------------------------------------------------------------- 9
def _company_gm(y=2025):
    f = _fin(f"{y}%")
    return f["gp"] / f["rev"]


def _num(v, default=None):
    if v is None or v == "":
        return default
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).lower().replace(",", "").replace("sar", "").strip()
    mult = 1
    if s.endswith("k"):
        mult, s = 1e3, s[:-1]
    elif s.endswith("m"):
        mult, s = 1e6, s[:-1]
    try:
        return float(re.findall(r"-?\d+\.?\d*", s)[0]) * mult
    except Exception:
        return default


def scenario_simulator(type="new_branch", params=None, **kw):
    """What-if simulator: new_branch, close_branch, price_change, marketing_change."""
    p = {}
    if isinstance(params, str):
        try:
            p = json.loads(params)
        except Exception:
            p = {}
    elif isinstance(params, dict):
        p = dict(params)
    p.update({k: v for k, v in kw.items() if v is not None})
    t = str(type or "").lower().replace(" ", "_").replace("-", "_")
    if "open" in t or "new" in t or "expan" in t:
        t = "new_branch"
    elif "clos" in t:
        t = "close_branch"
    elif "price" in t:
        t = "price_change"
    elif "market" in t:
        t = "marketing_change"

    if t == "new_branch":
        city = p.get("city") or "Riyadh"
        rent = _num(p.get("monthly_rent"), 40000)
        rev = _num(p.get("expected_monthly_revenue"), 450000)
        capex = _num(p.get("capex"), 1800000)
        gm = _company_gm()
        staff = max(55000, 0.14 * rev)
        util, mkt = 10000, 0.015 * rev
        gp = rev * gm
        opex = rent + staff + util + mkt
        profit = gp - opex
        payback = capex / profit if profit > 0 else None
        rent_ratio = 100 * rent / rev
        need_rev = (capex / 36 + rent + util + 55000) / (gm - 0.14 - 0.015)
        bench_city = next((c for c in ["Riyadh", "Jeddah", "Makkah", "Dammam", "Khobar", "Madinah", "Abha", "Buraidah"]
                           if c.lower() in city.lower()), None)
        bench = None
        if bench_city:
            bench = db.scalar("SELECT SUM(revenue_sar)/COUNT(DISTINCT branch_id)/11 FROM monthly_sales s JOIN branches b "
                              "ON b.id=s.branch_id WHERE b.city=? AND month LIKE '2025%'", (bench_city,))
        checks = {
            "payback_<=_36_months": bool(payback and payback <= 36),
            "rent_<=_10pct_of_revenue": rent_ratio <= 10,
            "positive_monthly_profit_(break_even_<=_12_months)": profit > 0,
        }
        verdict = "APPROVE" if all(checks.values()) else "REJECT"
        return _out({"scenario": "open new branch", "city": city, "assumptions": {
            "capex_fitout_and_initial_stock": _m(capex), "gross_margin_pct (2025 company avg)": round(100 * gm, 1),
            "staff_cost_monthly": _m(staff), "utilities_monthly": _m(util), "marketing_monthly (1.5% rev)": _m(mkt)},
            "expected_monthly_revenue": _m(rev), "monthly_rent": _m(rent), "monthly_gross_profit": _m(gp),
            "monthly_opex": _m(opex), "monthly_net_profit": _m(profit), "annual_net_profit": _m(profit * 12),
            "payback_months": round(payback, 1) if payback else "never (loss-making)",
            "rent_to_revenue_pct": round(rent_ratio, 1),
            "city_benchmark_avg_monthly_revenue_per_branch_2025": _m(bench) if bench else None,
            "revenue_needed_for_36m_payback": _m(need_rev),
            "policy_checks (Expansion_Approval_Policy.pdf)": checks, "policy_verdict": verdict})

    if t == "close_branch":
        name = p.get("branch_name") or p.get("branch") or p.get("name") or "Abha"
        br = db.q("SELECT * FROM branches WHERE name LIKE ? OR city LIKE ?", (f"%{name}%", f"%{name}%"))
        if br.empty:
            return _out({"error": f"Branch '{name}' not found"})
        tab = _branch_table(2025)
        results = []
        for b in br.itertuples():
            r = tab[tab.id == b.id].iloc[0]
            qn = db.q("""SELECT substr(s.month,1,4)||'-Q'||((CAST(substr(s.month,6,2) AS INT)+2)/3) q,
                         SUM(s.revenue_sar-s.cost_sar) gp FROM monthly_sales s WHERE branch_id=? AND month>='2024-10'
                         GROUP BY q""", (b.id,))
            qe = db.q("""SELECT substr(month,1,4)||'-Q'||((CAST(substr(month,6,2) AS INT)+2)/3) q,
                         SUM(rent+salaries+utilities+marketing) opex FROM expenses WHERE branch_id=? AND month>='2024-10'
                         GROUP BY q""", (b.id,))
            qq = qn.merge(qe, on="q")
            qq["net"] = qq.gp - qq.opex
            emp = db.q("SELECT COUNT(*) n, SUM(nationality_type='Saudi') s, SUM(salary_sar) pay FROM employees "
                       "WHERE branch_id=? AND status='active'", (b.id,)).iloc[0]
            monthly_net = r.net / 11
            closure_cost = 3 * b.monthly_rent + 2 * float(emp.pay or 0) * 0.5 + 0.05 * 400000
            retained_gp = 0.35 * (r.rev / 11) * _company_gm() * 0.9  # sales transferred to nearby branches
            annual_benefit = -monthly_net * 12 + retained_gp * 12
            results.append({"branch": b.name, "revenue_2025_ytd": _m(r.rev), "net_profit_2025_ytd": _m(r.net),
                            "net_margin_pct": r.net_margin_pct, "avg_monthly_net": _m(monthly_net),
                            "quarterly_net_profit": {row.q: _m(row.net) for row in qq.itertuples()},
                            "loss_quarters_in_last_4": int((qq.net < 0).sum()),
                            "employees": int(emp.n), "saudi_employees_to_redeploy": int(emp.s or 0),
                            "one_off_closure_cost_est": _m(closure_cost),
                            "est_gross_profit_retained_by_nearby_branches_per_year": _m(retained_gp * 12),
                            "annual_profit_improvement_if_closed": _m(annual_benefit),
                            "closure_cost_payback_months": round(closure_cost / (annual_benefit / 12), 1) if annual_benefit > 0 else None})
        tot = {"branches_analysed": len(results),
               "total_employees_affected": sum(r["employees"] for r in results),
               "total_saudi_employees_to_redeploy": sum(r["saudi_employees_to_redeploy"] for r in results),
               "total_annual_profit_improvement_if_closed": _m(sum(
                   _num(r["annual_profit_improvement_if_closed"].replace(" SAR", "")) for r in results))}
        return _out({"scenario": "close branch", "TOTALS": tot, "results": results,
                     "policy_rule": "Expansion_Approval_Policy: branch eligible for closure/relocation after 4 consecutive "
                                    "loss-making quarters with no viable turnaround plan; Saudi staff must be redeployed."})

    if t == "price_change":
        pct = _num(p.get("price_change_pct") or p.get("pct") or p.get("change_pct"), 3) / 100
        el = _num(p.get("elasticity"), -0.8)
        f = db.q("SELECT category, SUM(revenue_sar) rev, SUM(cost_sar) cogs FROM monthly_sales WHERE month LIKE '2025%' "
                 "AND category!='Prescription Medicines' GROUP BY category")
        rev, cogs = f.rev.sum(), f.cogs.sum()
        vol = 1 + el * pct
        new_rev = rev * (1 + pct) * vol
        new_cogs = cogs * vol
        return _out({"scenario": "price change (non-prescription; Rx prices are SFDA-regulated)", "price_change_pct": pct * 100,
                     "elasticity": el, "volume_change_pct": round((vol - 1) * 100, 1),
                     "revenue_2025_ytd_before": _m(rev), "revenue_after": _m(new_rev),
                     "gross_profit_before": _m(rev - cogs), "gross_profit_after": _m(new_rev - new_cogs),
                     "gross_profit_change": _m((new_rev - new_cogs) - (rev - cogs))})

    if t == "marketing_change":
        pct = _num(p.get("marketing_change_pct") or p.get("pct") or p.get("change_pct"), 20) / 100
        roi = _num(p.get("revenue_per_sar"), 3.5)
        mkt = db.scalar("SELECT SUM(marketing) FROM expenses WHERE month LIKE '2025%'")
        delta = mkt * pct
        inc_rev = delta * roi
        inc_gp = inc_rev * _company_gm()
        return _out({"scenario": "marketing budget change", "marketing_2025_ytd": _m(mkt), "change_pct": pct * 100,
                     "budget_change": _m(delta), "assumed_revenue_per_SAR_marketing": roi,
                     "incremental_revenue": _m(inc_rev), "incremental_gross_profit": _m(inc_gp),
                     "net_impact": _m(inc_gp - delta)})
    return _out({"error": "Unknown scenario type. Use new_branch, close_branch, price_change or marketing_change."})


# --------------------------------------------------------------------------------------- 10/11
def generate_board_report():
    from agent.report import build_board_report
    path = build_board_report()
    return _out({"status": "generated", "path": path, "contents": "KPIs vs 2026 targets, financials 2023-2025, channel & "
                 "region charts, loss-making branches, inventory risks, HR/Saudization, recent decisions"})


def log_decision(question, decision, rationale, source="agent"):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    rid = db.write("INSERT INTO decision_log(timestamp,question,decision,rationale,source) VALUES (?,?,?,?,?)",
                   (ts, str(question)[:500], str(decision)[:1000], str(rationale)[:2000], source))
    return _out({"status": "logged", "id": rid, "timestamp": ts})


# --------------------------------------------------------------------------------------- registry
TOOLS = {
    "financial_summary": financial_summary,
    "branch_performance": branch_performance,
    "category_channel_analysis": category_channel_analysis,
    "kpi_dashboard": kpi_dashboard,
    "hr_analytics": hr_analytics,
    "inventory_alerts": inventory_alerts,
    "search_company_documents": search_company_documents,
    "run_sql": run_sql,
    "scenario_simulator": scenario_simulator,
    "generate_board_report": generate_board_report,
    "log_decision": log_decision,
}


def _fn(name, desc, props=None, required=None):
    return {"type": "function", "function": {"name": name, "description": desc, "parameters": {
        "type": "object", "properties": props or {}, "required": required or []}}}


TOOL_SCHEMAS = [
    _fn("financial_summary", "Company P&L for a year: revenue, gross profit, gross margin, opex, net profit, YoY growth. "
        "Use for any financial performance / profit / revenue question.",
        {"year": {"type": "integer", "description": "2023, 2024 or 2025 (2025 = Jan-Nov)"}}, ["year"]),
    _fn("branch_performance", "Rank branches by net PROFIT (SAR) and give a region summary (revenue per branch, net margin) "
        "and the list of loss-making branches. Use for region / underperformance questions. NOT for ranking by margin %: "
        "use run_sql for that.",
        {"region": {"type": "string", "description": "Optional region or city e.g. 'Asir/Abha', 'Riyadh', 'Jeddah'"},
         "year": {"type": "integer"}, "top_n": {"type": "integer"},
         "worst": {"type": "boolean", "description": "true = worst branches first"}}),
    _fn("category_channel_analysis", "Revenue, share, margin and growth by product category and by channel "
        "(Online App vs Store), plus online share history and 2026 online target.",
        {"year": {"type": "integer"}}),
    _fn("kpi_dashboard", "Company KPIs (NPS, satisfaction, online share, Saudization, basket, inventory turnover, margins) "
        "trend and comparison with 2026 strategic targets.", {"months": {"type": "integer"}}),
    _fn("hr_analytics", "CURRENT HR data (as of Nov 2025): headcount by role, current Saudization %, turnover, pharmacist "
        "turnover by city, payroll. Always use this for the current Saudization rate.",
        {"city": {"type": "string", "description": "Optional city or region, e.g. 'Jeddah'"}}),
    _fn("inventory_alerts", "Inventory risks: items expiring within N days (value at risk) and items below reorder level.",
        {"days": {"type": "integer", "description": "Expiry window in days, default 60"}}),
    _fn("search_company_documents", "Search company documents (Annual Report 2024, Strategic Plan 2026-2030, HR Policy, "
        "Procurement & Inventory Policy, Board Minutes Q3 2025, Risk Register, Expansion Approval Policy, Budget 2026). "
        "Returns text chunks with source file and page. Use for policy / strategy / plan / board questions.",
        {"query": {"type": "string"}}, ["query"]),
    _fn("run_sql", "Run a READ-ONLY SQLite SELECT query. Use it for rankings by margin %, top/bottom N lists and any custom "
        "question not covered by other tools. " + db.SCHEMA,
        {"query": {"type": "string", "description": "A single SELECT statement"}}, ["query"]),
    _fn("scenario_simulator", "What-if simulator. type: 'new_branch' (params: city, monthly_rent, expected_monthly_revenue, "
        "optional capex) -> payback & expansion-policy verdict; 'close_branch' (params: branch_name e.g. 'Abha'); "
        "'price_change' (params: price_change_pct); 'marketing_change' (params: marketing_change_pct).",
        {"type": {"type": "string", "enum": ["new_branch", "close_branch", "price_change", "marketing_change"]},
         "params": {"type": "object", "description": "Scenario parameters, e.g. {\"city\": \"North Riyadh\", "
                    "\"monthly_rent\": 40000, \"expected_monthly_revenue\": 450000}"}}, ["type", "params"]),
    _fn("generate_board_report", "Create the PDF executive board report with charts and return the file path."),
    _fn("log_decision", "Record a CEO decision in the decision log.",
        {"question": {"type": "string"}, "decision": {"type": "string"}, "rationale": {"type": "string"}},
        ["question", "decision", "rationale"]),
]


def call_tool(name, args):
    """Execute a tool safely. Always returns a string."""
    fn = TOOLS.get(name)
    if fn is None:
        return _out({"error": f"Unknown tool '{name}'. Available: {', '.join(TOOLS)}"})
    if isinstance(args, str):
        try:
            args = json.loads(args) if args.strip() else {}
        except Exception:
            args = {}
    args = dict(args or {})
    import inspect
    sig = inspect.signature(fn)
    accepts_kw = any(p.kind == p.VAR_KEYWORD for p in sig.parameters.values())
    if not accepts_kw:
        args = {k: v for k, v in args.items() if k in sig.parameters}
    try:
        return fn(**args)
    except Exception as e:  # never crash the agent
        return _out({"error": f"{type(e).__name__}: {e}"})
