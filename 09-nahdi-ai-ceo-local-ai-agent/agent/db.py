"""SQLite helpers (read-only connections for analytics, write only for decision_log)."""
import sqlite3
import threading

import pandas as pd

from config import DB_PATH

_local = threading.local()


def ro_conn() -> sqlite3.Connection:
    """Read-only connection, one per thread (Streamlit runs scripts in threads)."""
    con = getattr(_local, "ro", None)
    if con is None:
        con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, check_same_thread=False)
        _local.ro = con
    return con


def q(sql: str, params=()) -> pd.DataFrame:
    return pd.read_sql_query(sql, ro_conn(), params=params)


def scalar(sql: str, params=()):
    cur = ro_conn().execute(sql, params)
    row = cur.fetchone()
    return row[0] if row else None


def write(sql: str, params=()) -> int:
    con = sqlite3.connect(DB_PATH)
    try:
        cur = con.execute(sql, params)
        con.commit()
        return cur.lastrowid
    finally:
        con.close()


SCHEMA = """PREFERRED VIEW for any branch profit / margin ranking:
branch_pnl(branch_id, name, city, region, year 'YYYY', revenue, gross_profit, opex, net_profit, gross_margin_pct, net_margin_pct, online_share_pct)
  e.g. SELECT name, region, net_margin_pct, net_profit FROM branch_pnl WHERE year='2025' ORDER BY net_margin_pct DESC LIMIT 5
  ('profit margin' = net_margin_pct). 2025 = Jan-Nov.
Tables (SQLite). month columns are TEXT 'YYYY-MM': filter a year with month LIKE '2025%' (never strftime).
branches(id, name, city, region, opened_date, size_sqm, monthly_rent, manager)  regions: 'Riyadh','Makkah/Jeddah','Eastern/Dammam','Madinah','Asir/Abha','Qassim'
categories(id, name, gross_margin_pct)
products(id, name, category, unit_cost, unit_price)
monthly_sales(branch_id, month 'YYYY-MM', category, channel 'Store'|'Online App', revenue_sar, cost_sar, transactions)  data Jan-2023..Nov-2025
expenses(branch_id, month 'YYYY-MM', rent, salaries, utilities, marketing)
employees(id, name, role 'Pharmacist'|'Cashier'|'Branch Manager'|'Warehouse'|'Delivery'|'HQ', branch_id, hire_date, salary_sar, nationality_type 'Saudi'|'Non-Saudi', performance_score, status 'active'|'resigned', resign_date)
inventory(branch_id, product, category, qty, reorder_level, expiry_date, unit_cost)
kpis(month, nps, customer_satisfaction, online_share_pct, saudization_pct, avg_basket_sar, inventory_turnover)
strategic_targets(metric, target, unit, owner, year)
decision_log(id, timestamp, question, decision, rationale, source)"""
