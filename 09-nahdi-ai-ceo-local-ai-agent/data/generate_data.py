"""Generate the simulated Nahdi Medical Company SQLite database (seeded & reproducible).

Run:  python data/generate_data.py
Simulated dataset inspired by Nahdi's public business profile, for academic purposes only.
"""
import os
import random
import sqlite3
import sys
from datetime import date, timedelta

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import DB_PATH, AS_OF_DATE  # noqa: E402

SEED = 431
random.seed(SEED)
rng = np.random.default_rng(SEED)

AS_OF = date.fromisoformat(AS_OF_DATE)
MONTHS = [f"{y}-{m:02d}" for y in (2023, 2024, 2025) for m in range(1, 13)
          if not (y == 2025 and m == 12)]  # Jan-2023 .. Nov-2025

# ---------------------------------------------------------------- branches
BRANCHES = [
    # name, city, region, region_multiplier
    *[(f"Riyadh - {d}", "Riyadh", "Riyadh", 1.15) for d in
      ["Olaya", "Al Malqa", "Al Yasmin", "King Fahd Road", "Al Nakheel", "Al Sulay",
       "Al Rawdah", "Al Aqiq", "Hittin", "Al Naseem"]],
    *[(f"Jeddah - {d}", "Jeddah", "Makkah/Jeddah", 1.05) for d in
      ["Tahlia Street", "Al Rawdah", "Al Safa", "Obhur", "Al Hamra", "Al Naeem"]],
    ("Makkah - Al Aziziyah", "Makkah", "Makkah/Jeddah", 1.05),
    ("Makkah - Al Awali", "Makkah", "Makkah/Jeddah", 1.05),
    ("Dammam - Al Faisaliyah", "Dammam", "Eastern/Dammam", 1.0),
    ("Dammam - Al Shati", "Dammam", "Eastern/Dammam", 1.0),
    ("Khobar - Corniche", "Khobar", "Eastern/Dammam", 1.0),
    ("Khobar - Al Aqrabiyah", "Khobar", "Eastern/Dammam", 1.0),
    ("Dhahran - Dhahran Hills", "Dhahran", "Eastern/Dammam", 1.0),
    ("Jubail - Industrial City", "Jubail", "Eastern/Dammam", 1.0),
    ("Al Ahsa - Al Mubarraz", "Al Ahsa", "Eastern/Dammam", 1.0),
    ("Madinah - Quba", "Madinah", "Madinah", 0.95),
    ("Madinah - Al Aziziyah", "Madinah", "Madinah", 0.95),
    ("Madinah - Sultanah", "Madinah", "Madinah", 0.95),
    ("Yanbu - Al Nakheel", "Yanbu", "Madinah", 0.95),
    ("Abha - Al Muftaha", "Abha", "Asir/Abha", 0.70),
    ("Abha - Al Khaldiyah", "Abha", "Asir/Abha", 0.70),
    ("Khamis Mushait - King Khalid St", "Khamis Mushait", "Asir/Abha", 0.70),
    ("Buraidah - Al Rayyan", "Buraidah", "Qassim", 0.90),
    ("Buraidah - King Abdulaziz Rd", "Buraidah", "Qassim", 0.90),
    ("Unaizah - Al Khalidiyah", "Unaizah", "Qassim", 0.90),
]
LOSS_MAKERS = {"Abha - Al Muftaha", "Abha - Al Khaldiyah"}

CATEGORIES = [
    # name, gross margin, store share, online share
    ("Prescription Medicines", 0.24, 0.40, 0.15),
    ("OTC", 0.33, 0.17, 0.15),
    ("Beauty & Personal Care", 0.46, 0.17, 0.30),
    ("Mother & Baby", 0.29, 0.10, 0.15),
    ("Vitamins & Supplements", 0.41, 0.10, 0.17),
    ("Medical Devices", 0.31, 0.06, 0.08),
]

PRODUCTS = {
    "Prescription Medicines": [("Amoxicillin 500mg Caps", 18), ("Atorvastatin 20mg Tabs", 42), ("Metformin 850mg Tabs", 15),
                               ("Insulin Glargine Pen", 95), ("Amlodipine 5mg Tabs", 22), ("Omeprazole 20mg Caps", 19),
                               ("Salbutamol Inhaler", 28), ("Levothyroxine 50mcg", 17)],
    "OTC": [("Panadol Extra 24 Tabs", 9), ("Cough Syrup Dry 120ml", 14), ("Cold & Flu Day/Night", 21),
            ("Strepsils Honey Lemon", 11), ("Nasal Spray Saline", 12), ("Antacid Chewable 48", 13),
            ("Ibuprofen 400mg 24", 10), ("Oral Rehydration Salts", 6)],
    "Beauty & Personal Care": [("Vitamin C Serum 30ml", 65), ("SPF50 Sunscreen 50ml", 48), ("Hyaluronic Moisturizer", 72),
                               ("Argan Hair Oil 100ml", 39), ("Oud Body Lotion", 34), ("Micellar Water 400ml", 29),
                               ("Retinol Night Cream", 88), ("Whitening Toothpaste", 12)],
    "Mother & Baby": [("Infant Formula Stage 1 800g", 62), ("Baby Diapers Size 3 (60)", 45), ("Baby Wipes 3x72", 18),
                      ("Nipple Cream 30ml", 24), ("Baby Shampoo 300ml", 16), ("Feeding Bottle 260ml", 27),
                      ("Diaper Rash Cream", 19), ("Follow-on Formula Stage 2", 64)],
    "Vitamins & Supplements": [("Vitamin D3 5000IU 60", 32), ("Omega-3 1000mg 90", 46), ("Multivitamin Women 60", 41),
                               ("Zinc + Vitamin C 30", 18), ("Iron + Folic Acid 30", 16), ("Biotin Hair & Nails", 38),
                               ("Magnesium 400mg 60", 29), ("Probiotic 10B 30", 52)],
    "Medical Devices": [("Digital Thermometer", 22), ("Blood Pressure Monitor", 165), ("Glucometer Kit", 120),
                        ("Pulse Oximeter", 75), ("Nebulizer Compact", 190), ("Glucose Test Strips 50", 68),
                        ("Knee Support Brace", 44), ("Steam Inhaler", 58)],
}

SAUDI_FIRST = ["Mohammed", "Abdullah", "Fahad", "Khalid", "Saud", "Faisal", "Turki", "Nasser", "Sultan", "Omar",
               "Abdulrahman", "Yousef", "Bandar", "Majed", "Saleh", "Nora", "Sara", "Reem", "Lama", "Hessa", "Abeer",
               "Maha", "Amal", "Haya", "Dana", "Rawan", "Shahad", "Ghada", "Mashael", "Atheer"]
SAUDI_LAST = ["Al-Otaibi", "Al-Qahtani", "Al-Ghamdi", "Al-Zahrani", "Al-Shehri", "Al-Harbi", "Al-Mutairi", "Al-Dosari",
              "Al-Shammari", "Al-Anazi", "Al-Subaie", "Al-Malki", "Al-Asmari", "Al-Juhani", "Al-Rashidi", "Al-Tamimi"]
EXPAT_FIRST = ["Ahmed", "Mahmoud", "Mostafa", "Karim", "Rajesh", "Anil", "Suresh", "Imran", "Bilal", "Usman",
               "Jose", "Mark", "Ramon", "Tariq", "Samer", "Rania", "Mona", "Priya", "Maria", "Fatima"]
EXPAT_LAST = ["Hassan", "Abdelaziz", "El-Sayed", "Nair", "Kumar", "Menon", "Khan", "Qureshi", "Santos", "Reyes",
              "Haddad", "Nasser", "Farouk", "Iqbal", "Fernandez"]

MANAGERS = []


def rand_date(start: date, end: date) -> date:
    return start + timedelta(days=random.randint(0, max(0, (end - start).days)))


def season(month: str, category: str, region: str) -> float:
    y, m = map(int, month.split("-"))
    f = 1.0
    ramadan = {"2023-03": 1.06, "2023-04": 1.15, "2024-03": 1.16, "2024-04": 1.07, "2025-03": 1.17, "2025-04": 1.03}
    f *= ramadan.get(month, 1.0)
    if m in (7, 8):
        f *= 0.95  # summer travel
    if category == "OTC":  # winter cold & flu spike
        f *= {12: 1.38, 1: 1.42, 2: 1.30, 11: 1.18, 10: 1.06}.get(m, 1.0)
    if category == "Medical Devices" and m in (1, 2, 12):
        f *= 1.10
    if region in ("Makkah/Jeddah", "Madinah") and m == 6:  # Hajj season
        f *= 1.18
    if category == "Beauty & Personal Care" and m in (4, 6, 11):  # Eid / White Friday
        f *= 1.12
    return f


def create_views(cur):
    """Semantic-layer view so the LLM can answer branch P&L questions with a trivial SELECT."""
    cur.executescript("""
    DROP VIEW IF EXISTS branch_pnl;
    CREATE VIEW branch_pnl AS
    WITH s AS (SELECT branch_id, substr(month,1,4) year, SUM(revenue_sar) revenue, SUM(revenue_sar-cost_sar) gross_profit,
                      SUM(CASE WHEN channel='Online App' THEN revenue_sar ELSE 0 END) online_revenue
               FROM monthly_sales GROUP BY branch_id, year),
         e AS (SELECT branch_id, substr(month,1,4) year, SUM(rent+salaries+utilities+marketing) opex
               FROM expenses GROUP BY branch_id, year)
    SELECT b.id branch_id, b.name, b.city, b.region, s.year, ROUND(s.revenue,0) revenue, ROUND(s.gross_profit,0) gross_profit,
           ROUND(e.opex,0) opex, ROUND(s.gross_profit-e.opex,0) net_profit,
           ROUND(100.0*s.gross_profit/s.revenue,1) gross_margin_pct, ROUND(100.0*(s.gross_profit-e.opex)/s.revenue,1) net_margin_pct,
           ROUND(100.0*s.online_revenue/s.revenue,1) online_share_pct
    FROM branches b JOIN s ON s.branch_id=b.id JOIN e ON e.branch_id=b.id AND e.year=s.year;
    """)


def main():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.executescript("""
    CREATE TABLE branches(id INTEGER PRIMARY KEY, name TEXT, city TEXT, region TEXT, opened_date TEXT,
        size_sqm INTEGER, monthly_rent REAL, manager TEXT);
    CREATE TABLE categories(id INTEGER PRIMARY KEY, name TEXT, gross_margin_pct REAL);
    CREATE TABLE products(id INTEGER PRIMARY KEY, name TEXT, category TEXT, unit_cost REAL, unit_price REAL);
    CREATE TABLE monthly_sales(id INTEGER PRIMARY KEY, branch_id INTEGER, month TEXT, category TEXT, channel TEXT,
        revenue_sar REAL, cost_sar REAL, transactions INTEGER);
    CREATE TABLE expenses(id INTEGER PRIMARY KEY, branch_id INTEGER, month TEXT, rent REAL, salaries REAL,
        utilities REAL, marketing REAL);
    CREATE TABLE employees(id INTEGER PRIMARY KEY, name TEXT, role TEXT, branch_id INTEGER, hire_date TEXT,
        salary_sar REAL, nationality_type TEXT, performance_score REAL, status TEXT, resign_date TEXT);
    CREATE TABLE inventory(id INTEGER PRIMARY KEY, branch_id INTEGER, product TEXT, category TEXT, qty INTEGER,
        reorder_level INTEGER, expiry_date TEXT, unit_cost REAL);
    CREATE TABLE kpis(month TEXT PRIMARY KEY, nps REAL, customer_satisfaction REAL, online_share_pct REAL,
        saudization_pct REAL, avg_basket_sar REAL, inventory_turnover REAL);
    CREATE TABLE strategic_targets(id INTEGER PRIMARY KEY, metric TEXT, target REAL, unit TEXT, owner TEXT, year INTEGER);
    CREATE TABLE decision_log(id INTEGER PRIMARY KEY AUTOINCREMENT, timestamp TEXT, question TEXT, decision TEXT,
        rationale TEXT, source TEXT);
    """)

    # ---- categories & products
    for i, (c, gm, _, _) in enumerate(CATEGORIES, 1):
        cur.execute("INSERT INTO categories VALUES (?,?,?)", (i, c, round(gm * 100, 1)))
    gm_map = {c[0]: c[1] for c in CATEGORIES}
    pid = 0
    for cat, items in PRODUCTS.items():
        for name, cost in items:
            pid += 1
            cur.execute("INSERT INTO products VALUES (?,?,?,?,?)",
                        (pid, name, cat, cost, round(cost / (1 - gm_map[cat]), 2)))

    # ---- employees (roster per branch) -------------------------------------------------
    emp_rows = []
    roster_cost = {}

    def person(saudi_prob):
        saudi = random.random() < saudi_prob
        if saudi:
            return f"{random.choice(SAUDI_FIRST)} {random.choice(SAUDI_LAST)}", "Saudi"
        return f"{random.choice(EXPAT_FIRST)} {random.choice(EXPAT_LAST)}", "Non-Saudi"

    role_spec = {  # salary range, saudi probability
        "Branch Manager": ((15000, 22000), 0.55),
        "Pharmacist": ((12000, 18500), 0.31),
        "Cashier": ((5000, 7500), 0.45),
        "Warehouse": ((4800, 6500), 0.22),
        "Delivery": ((4200, 6000), 0.12),
        "HQ": ((11000, 38000), 0.64),
    }

    branch_meta = []
    for bid, (name, city, region, mult) in enumerate(BRANCHES, 1):
        size = random.randint(180, 460)
        opened = rand_date(date(2004, 1, 1), date(2021, 12, 31))
        if name in LOSS_MAKERS:
            rent = random.choice([47000, 49500])
            size = random.randint(380, 430)
            opened = rand_date(date(2020, 6, 1), date(2021, 12, 1))
        else:
            rent = round((22000 + size * 55) * (1.2 if region == "Riyadh" else 1.0) * random.uniform(0.9, 1.1), -2)
        branch_meta.append((bid, name, city, region, mult, size, rent, opened))

    eid = 0
    for bid, name, city, region, mult, size, rent, opened in branch_meta:
        slots = ["Branch Manager"] + ["Pharmacist"] * (4 if size > 360 else 3) + ["Cashier"] * 2 + ["Warehouse"] + \
                ["Delivery"] * (2 if size > 360 else 1)
        cost = 0.0
        for role in slots:
            (lo, hi), sp = role_spec[role]
            if role == "Pharmacist" and city == "Jeddah":
                sp = 0.22
            salary = round(random.uniform(lo, hi), -1)
            cost += salary
            perf = round(float(np.clip(rng.normal(3.7, 0.55), 1.8, 5.0)), 1)
            # turnover: Jeddah pharmacists churn heavily
            churn_p = 0.62 if (role == "Pharmacist" and city == "Jeddah") else (0.16 if role in ("Delivery", "Cashier") else 0.08)
            hire = rand_date(max(opened, date(2014, 1, 1)), date(2023, 6, 30))
            if random.random() < churn_p:
                nm, nat = person(sp)
                resign = rand_date(date(2024, 12, 15), date(2025, 10, 31))
                old_hire = rand_date(date(2020, 1, 1), resign - timedelta(days=200))
                eid += 1
                emp_rows.append((eid, nm, role, bid, old_hire.isoformat(), salary, nat,
                                 round(float(np.clip(perf - 0.3, 1.5, 5)), 1), "resigned", resign.isoformat()))
                hire = resign + timedelta(days=random.randint(15, 45))
                if hire > AS_OF:
                    continue  # still vacant
            nm, nat = person(sp)
            if role == "Branch Manager":
                MANAGERS.append((bid, nm))
            eid += 1
            emp_rows.append((eid, nm, role, bid, hire.isoformat(), salary, nat, perf, "active", None))
        roster_cost[bid] = cost
    # HQ staff (branch_id NULL)
    for _ in range(26):
        (lo, hi), sp = role_spec["HQ"]
        nm, nat = person(sp)
        eid += 1
        emp_rows.append((eid, nm, "HQ", None, rand_date(date(2012, 1, 1), date(2024, 12, 31)).isoformat(),
                         round(random.uniform(lo, hi), -1), nat, round(float(np.clip(rng.normal(3.8, 0.5), 2, 5)), 1),
                         "active", None))
    cur.executemany("INSERT INTO employees VALUES (?,?,?,?,?,?,?,?,?,?)", emp_rows)
    mgr = dict(MANAGERS)

    for bid, name, city, region, mult, size, rent, opened in branch_meta:
        cur.execute("INSERT INTO branches VALUES (?,?,?,?,?,?,?,?)",
                    (bid, name, city, region, opened.isoformat(), size, rent, mgr.get(bid, "Vacant")))

    # ---- sales & expenses ----------------------------------------------------------------
    sales_rows, exp_rows = [], []
    for bid, name, city, region, mult, size, rent, opened in branch_meta:
        base = 720000 * mult * random.uniform(0.88, 1.12) * (0.85 + size / 1200)
        online0 = 0.095 * random.uniform(0.85, 1.15) * (1.15 if region == "Riyadh" else 1.0)
        store_g, online_g = 1.05, 1.35
        if name in LOSS_MAKERS:
            base = random.uniform(500000, 540000)
            store_g, online_g = 0.95, 1.22
        elif region == "Asir/Abha":
            store_g, online_g = 1.02, 1.28
        for t, month in enumerate(MONTHS):
            yrs = t / 12.0
            shock = 0.86 if (name in LOSS_MAKERS and month >= "2025-01") else 1.0  # new competitor 2025
            store_tot = base * (1 - online0) * store_g ** yrs * shock
            online_tot = base * online0 * online_g ** yrs * shock
            month_rev = 0.0
            for cat, gm, s_sh, o_sh in CATEGORIES:
                sf = season(month, cat, region)
                for channel, tot, share, basket in (("Store", store_tot, s_sh, 92), ("Online App", online_tot, o_sh, 168)):
                    rev = tot * share * sf * rng.normal(1.0, 0.035)
                    cost = rev * (1 - gm * rng.normal(1.0, 0.03))
                    tx = int(rev / (basket * rng.normal(1.0, 0.05)))
                    sales_rows.append((bid, month, cat, channel, round(rev, 2), round(cost, 2), tx))
                    month_rev += rev
            y, m = map(int, month.split("-"))
            esc = 1.03 ** (y - 2023)
            util = (6500 + size * 14) * (1.3 if m in (6, 7, 8, 9) else 1.0) * rng.normal(1, 0.04)
            mkt = month_rev * 0.012 * (1.6 if month in ("2023-04", "2024-03", "2025-03") else 1.0)
            sal = roster_cost[bid] * 1.12 * (1.025 ** (y - 2025)) * rng.normal(1, 0.01)
            exp_rows.append((bid, month, round(rent * esc / 1.03 ** 2, 2), round(sal, 2), round(util, 2), round(mkt, 2)))
    cur.executemany("INSERT INTO monthly_sales(branch_id,month,category,channel,revenue_sar,cost_sar,transactions) "
                    "VALUES (?,?,?,?,?,?,?)", sales_rows)
    cur.executemany("INSERT INTO expenses(branch_id,month,rent,salaries,utilities,marketing) VALUES (?,?,?,?,?,?)",
                    exp_rows)

    # ---- inventory ------------------------------------------------------------------------
    inv_rows = []
    all_products = [(cat, n, c) for cat, items in PRODUCTS.items() for n, c in items]
    near_expiry_targets = {"Cough Syrup Dry 120ml", "Vitamin D3 5000IU 60", "Probiotic 10B 30", "Infant Formula Stage 1 800g",
                           "Cold & Flu Day/Night", "Omega-3 1000mg 90", "Insulin Glargine Pen", "Vitamin C Serum 30ml"}
    for bid, *_ in branch_meta:
        for cat, pname, cost in random.sample(all_products, 22):
            qty = random.randint(40, 420)
            reorder = random.randint(30, 90)
            expiry = AS_OF + timedelta(days=random.randint(120, 720))
            if pname in near_expiry_targets and random.random() < 0.28:
                expiry = AS_OF + timedelta(days=random.randint(8, 58))
                qty = random.randint(90, 380)
            if random.random() < 0.025:
                qty = random.randint(2, reorder - 5)
            inv_rows.append((bid, pname, cat, qty, reorder, expiry.isoformat(), cost))
    cur.executemany("INSERT INTO inventory(branch_id,product,category,qty,reorder_level,expiry_date,unit_cost) "
                    "VALUES (?,?,?,?,?,?,?)", inv_rows)

    # ---- KPIs -----------------------------------------------------------------------------
    cur.execute("SELECT COUNT(*), SUM(nationality_type='Saudi') FROM employees WHERE status='active'")
    n_act, n_saudi = cur.fetchone()
    saud_now = 100.0 * n_saudi / n_act
    for t, month in enumerate(MONTHS):
        cur.execute("SELECT SUM(revenue_sar), SUM(CASE WHEN channel='Online App' THEN revenue_sar ELSE 0 END), "
                    "SUM(transactions) FROM monthly_sales WHERE month=?", (month,))
        rev, onl, tx = cur.fetchone()
        frac = t / (len(MONTHS) - 1)
        cur.execute("INSERT INTO kpis VALUES (?,?,?,?,?,?,?)", (
            month,
            round(52 + 9 * frac + rng.normal(0, 1.2), 1),
            round(4.05 + 0.3 * frac + rng.normal(0, 0.04), 2),
            round(100 * onl / rev, 2),
            round(saud_now - 5.5 * (1 - frac) + rng.normal(0, 0.25), 2) if t < len(MONTHS) - 1 else round(saud_now, 2),
            round(rev / tx, 2),
            round(7.1 + 1.0 * frac + rng.normal(0, 0.15), 2),
        ))

    targets = [
        ("Revenue growth YoY", 10.0, "%", "CFO"),
        ("Gross margin", 33.0, "%", "CFO"),
        ("Net profit margin", 12.0, "%", "CFO"),
        ("Online share of revenue", 22.0, "%", "Chief Digital Officer"),
        ("Saudization", 40.0, "%", "CHRO"),
        ("Pharmacist turnover", 15.0, "% max", "CHRO"),
        ("NPS", 65.0, "points", "COO"),
        ("Customer satisfaction", 4.5, "/5", "COO"),
        ("Inventory waste (expired stock)", 0.8, "% of COGS max", "COO"),
        ("Inventory turnover", 8.5, "x per year", "COO"),
        ("New branches opened", 5.0, "branches", "CEO"),
    ]
    cur.executemany("INSERT INTO strategic_targets(metric,target,unit,owner,year) VALUES (?,?,?,?,2026)", targets)
    cur.execute("INSERT INTO decision_log(timestamp,question,decision,rationale,source) VALUES (?,?,?,?,?)",
                ("2025-09-28 10:15:00", "Approve Q4 White Friday online campaign?",
                 "Approved 1.2M SAR digital campaign for the Online App.",
                 "Online App growing ~35% YoY with higher basket size; campaign ROI 4.1x in 2024.", "seed"))
    create_views(cur)
    con.commit()

    # quick sanity print
    for y in ("2023", "2024", "2025"):
        cur.execute("SELECT SUM(revenue_sar), SUM(revenue_sar-cost_sar) FROM monthly_sales WHERE month LIKE ?", (y + "%",))
        r, g = cur.fetchone()
        cur.execute("SELECT SUM(rent+salaries+utilities+marketing) FROM expenses WHERE month LIKE ?", (y + "%",))
        o = cur.fetchone()[0]
        print(f"{y}: revenue {r/1e6:,.1f}M  GM {100*g/r:.1f}%  net {(g-o)/1e6:,.1f}M")
    print(f"Employees: {len(emp_rows)} records, active {n_act}, Saudization {saud_now:.1f}%")
    print(f"Inventory rows: {len(inv_rows)}  sales rows: {len(sales_rows)}")
    con.close()


if __name__ == "__main__":
    main()
