"""Generate the company documents (7 PDFs + Budget_2026.xlsx) into docs/.

Figures in the Annual Report are computed from data/nahdi.db so documents and database agree.
Simulated documents for academic purposes only — not official Nahdi documents.
"""
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config import DB_PATH, DOCS_DIR, DISCLAIMER  # noqa: E402

from reportlab.lib import colors  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle  # noqa: E402
from reportlab.lib.units import cm  # noqa: E402
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak)  # noqa: E402

GREEN = colors.HexColor("#00843D")
ss = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=ss["Heading1"], textColor=GREEN, fontSize=18, spaceAfter=10)
H2 = ParagraphStyle("H2", parent=ss["Heading2"], textColor=GREEN, fontSize=13, spaceBefore=10, spaceAfter=6)
P = ParagraphStyle("P", parent=ss["BodyText"], fontSize=10, leading=14, spaceAfter=6)
SMALL = ParagraphStyle("S", parent=P, fontSize=8, textColor=colors.grey)


def footer(title):
    def _f(canvas, doc):
        canvas.saveState()
        canvas.setFillColor(GREEN)
        canvas.rect(0, A4[1] - 1.2 * cm, A4[0], 1.2 * cm, fill=1, stroke=0)
        canvas.setFillColor(colors.white)
        canvas.setFont("Helvetica-Bold", 10)
        canvas.drawString(2 * cm, A4[1] - 0.8 * cm, "Nahdi Medical Company  |  " + title)
        canvas.setFillColor(colors.grey)
        canvas.setFont("Helvetica", 7)
        canvas.drawString(2 * cm, 1 * cm, DISCLAIMER)
        canvas.drawRightString(A4[0] - 2 * cm, 1 * cm, f"Page {doc.page}")
        canvas.restoreState()
    return _f


def table(rows, widths=None):
    t = Table(rows, colWidths=widths, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), GREEN), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.lightgrey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F8F4")]),
        ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    return t


def build(filename, title, sections):
    """sections: list of (heading, [paragraphs or flowables]) ; 'PAGEBREAK' string forces a new page."""
    doc = SimpleDocTemplate(os.path.join(DOCS_DIR, filename), pagesize=A4, topMargin=2 * cm, bottomMargin=1.8 * cm,
                            leftMargin=2 * cm, rightMargin=2 * cm, title=title, author="Nahdi Medical Company (simulated)")
    story = [Paragraph(title, H1), Paragraph(DISCLAIMER, SMALL), Spacer(1, 8)]
    for sec in sections:
        if sec == "PAGEBREAK":
            story.append(PageBreak())
            continue
        head, body = sec
        story.append(Paragraph(head, H2))
        for b in body:
            story.append(Paragraph(b, P) if isinstance(b, str) else b)
    doc.build(story, onFirstPage=footer(title), onLaterPages=footer(title))
    print("created", filename)


def M(x):
    return f"SAR {x/1e6:,.1f} million"


def main():
    con = sqlite3.connect(DB_PATH)
    c = con.cursor()

    def fin(y, mmax=None):
        cond, prm = "month LIKE ?", [f"{y}%"]
        if mmax:
            cond += " AND month<=?"
            prm.append(mmax)
        rev, gp = c.execute(f"SELECT SUM(revenue_sar), SUM(revenue_sar-cost_sar) FROM monthly_sales WHERE {cond}", prm).fetchone()
        ox = c.execute(f"SELECT SUM(rent+salaries+utilities+marketing) FROM expenses WHERE {cond}", prm).fetchone()[0]
        return rev, gp, ox, gp - ox

    r23, g23, o23, n23 = fin(2023)
    r24, g24, o24, n24 = fin(2024)
    onl = dict(c.execute("SELECT substr(month,1,4), 100.0*SUM(CASE WHEN channel='Online App' THEN revenue_sar END)/SUM(revenue_sar) "
                         "FROM monthly_sales GROUP BY 1").fetchall())
    onl_g24 = c.execute("SELECT 100.0*(SUM(CASE WHEN month LIKE '2024%' THEN revenue_sar END)/SUM(CASE WHEN month LIKE '2023%' THEN revenue_sar END)-1) "
                        "FROM monthly_sales WHERE channel='Online App'").fetchone()[0]
    st_g24 = c.execute("SELECT 100.0*(SUM(CASE WHEN month LIKE '2024%' THEN revenue_sar END)/SUM(CASE WHEN month LIKE '2023%' THEN revenue_sar END)-1) "
                       "FROM monthly_sales WHERE channel='Store'").fetchone()[0]
    cats = c.execute("SELECT category, SUM(revenue_sar), 100.0*SUM(revenue_sar-cost_sar)/SUM(revenue_sar) FROM monthly_sales "
                     "WHERE month LIKE '2024%' GROUP BY category ORDER BY 2 DESC").fetchall()
    regs = c.execute("""SELECT b.region, COUNT(DISTINCT b.id), SUM(s.revenue_sar) FROM monthly_sales s JOIN branches b ON b.id=s.branch_id
                        WHERE month LIKE '2024%' GROUP BY b.region ORDER BY 3 DESC""").fetchall()
    n_br = c.execute("SELECT COUNT(*) FROM branches").fetchone()[0]
    n_emp = c.execute("SELECT COUNT(*) FROM employees WHERE status='active'").fetchone()[0]
    saud = c.execute("SELECT saudization_pct FROM kpis WHERE month='2024-12'").fetchone()[0]
    nps = c.execute("SELECT nps FROM kpis WHERE month='2024-12'").fetchone()[0]

    # ------------------------------------------------------------------ 1 Annual report 2024
    build("Annual_Report_2024.pdf", "Annual Report 2024", [
        ("Chairman's and CEO's Message", [
            f"2024 was a year of disciplined growth for Nahdi Medical Company. Revenue reached {M(r24)}, up "
            f"{100*(r24/r23-1):.1f}% from {M(r23)} in 2023, while net profit (branch level, after rent, salaries, utilities "
            f"and marketing) grew to {M(n24)} from {M(n23)}. Gross margin was {100*g24/r24:.1f}%.",
            f"Our Online App was the standout performer: online revenue grew {onl_g24:.1f}% year on year, compared with "
            f"{st_g24:.1f}% growth in our store network. The online channel represented {onl['2024']:.1f}% of revenue in 2024 "
            f"versus {onl['2023']:.1f}% in 2023. Customers ordering through the app spend on average about 168 SAR per "
            "basket, almost double the in-store basket of around 92 SAR.",
            f"We operate {n_br} pharmacies across six regions of the Kingdom with {n_emp} active employees. We continue to "
            "invest in Saudi talent in line with Vision 2030 and the Health Sector Transformation Program.",
        ]),
        ("2024 Financial Highlights", [table([
            ["Metric", "2023", "2024", "Change"],
            ["Revenue", M(r23), M(r24), f"{100*(r24/r23-1):+.1f}%"],
            ["Gross profit", M(g23), M(g24), f"{100*(g24/g23-1):+.1f}%"],
            ["Gross margin", f"{100*g23/r23:.1f}%", f"{100*g24/r24:.1f}%", ""],
            ["Operating expenses", M(o23), M(o24), f"{100*(o24/o23-1):+.1f}%"],
            ["Net profit", M(n23), M(n24), f"{100*(n24/n23-1):+.1f}%"],
            ["Online share of revenue", f"{onl['2023']:.1f}%", f"{onl['2024']:.1f}%", ""],
        ], [5 * cm, 3.5 * cm, 3.5 * cm, 2.5 * cm])]),
        "PAGEBREAK",
        ("Performance by Category (2024)", [
            "Beauty & Personal Care remains our most profitable category with the highest gross margin (about 46%), "
            "followed by Vitamins & Supplements (about 41%). Prescription Medicines is our largest category by revenue but "
            "carries the lowest margin because prices are regulated by the Saudi Food and Drug Authority (SFDA).",
            table([["Category", "Revenue 2024", "Gross margin"]] +
                  [[cn, M(rv), f"{gm:.1f}%"] for cn, rv, gm in cats], [6.5 * cm, 4 * cm, 3 * cm]),
            "OTC sales follow a clear seasonal pattern with a strong winter cold & flu peak from November to February. "
            "Ramadan and Eid months deliver the highest overall monthly sales, and Hajj season lifts our Makkah and "
            "Madinah branches every June.",
        ]),
        ("Performance by Region (2024)", [
            table([["Region", "Branches", "Revenue 2024", "Revenue per branch"]] +
                  [[rg, nb, M(rv), M(rv / nb)] for rg, nb, rv in regs], [5 * cm, 2.5 * cm, 3.5 * cm, 4 * cm]),
            "Riyadh and the Makkah/Jeddah region generate most of our revenue. The Asir/Abha region has the lowest revenue "
            "per branch. Two Abha branches (Al Muftaha and Al Khaldiyah) opened in 2020-2021 in high-rent mall locations "
            "and have not reached their business-case targets; management placed both on a performance watch list.",
        ]),
        "PAGEBREAK",
        ("People and Saudization", [
            f"At the end of 2024 Saudization stood at {saud:.1f}%. Our target is 40% by the end of 2026. Pharmacist "
            "retention in Jeddah has become a concern because of strong competition from new hospital pharmacies and "
            "competing chains offering higher salaries.",
            f"Net Promoter Score reached {nps:.0f} in December 2024 as we expanded home delivery and in-app consultations.",
        ]),
        ("Outlook 2025", [
            "In 2025 we will scale the Online App (express 60-minute delivery, e-prescriptions via Wasfaty integration), "
            "grow high-margin private-label Beauty and Vitamins lines, tighten inventory and expiry management, and complete "
            "a strategic review of under-performing branches in the Asir region.",
        ]),
    ])

    # ------------------------------------------------------------------ 2 Strategic plan
    build("Strategic_Plan_2026_2030.pdf", "Strategic Plan 2026-2030", [
        ("1. Vision and Alignment with Saudi Vision 2030", [
            "Vision: to be the most trusted health and wellness partner for every family in the Kingdom. The plan supports "
            "Vision 2030's Health Sector Transformation Program: prevention, digital health, private-sector participation and "
            "localization of healthcare jobs.",
            "Strategic pillars: (1) Digital Health & Omnichannel, (2) Network Expansion & Optimization, (3) Private Label & "
            "Margin, (4) Saudi Talent, (5) Operational Excellence.",
        ]),
        ("2. Pillar 1 - Digital Health & Omnichannel", [
            "Digital health is our first priority. Targets: online share of revenue 22% in 2026, rising to 35% by 2030; "
            "Online App monthly active users to double by 2027; 60-minute express delivery in all major cities by 2026.",
            "Initiatives: e-prescription integration with Wasfaty (national e-prescribing), tele-pharmacy video consultations "
            "with licensed pharmacists, chronic-disease refill subscriptions (diabetes, hypertension), digital health records "
            "of purchases and reminders, and personalised offers through the loyalty programme.",
            "Key performance indicators for digital: online revenue growth at least 30% per year, online share of revenue, "
            "app rating at least 4.6, delivery on-time rate at least 95%, and online basket size.",
            "Investment: SAR 45 million over 2026-2028 in technology, dark-store micro-fulfilment and last-mile delivery.",
        ]),
        "PAGEBREAK",
        ("3. Pillar 2 - Network Expansion & Optimization", [
            "We will open 5 new branches in 2026 and around 25 by 2030, prioritising North Riyadh, East Jeddah and the "
            "Eastern Province where population and income growth are strongest. All openings must meet the Expansion Approval "
            "Policy (payback under 3 years).",
            "Under-performing branches will be reviewed every quarter. Branches with four consecutive loss-making quarters "
            "will be turned around, relocated or closed. The Asir region requires a specific turnaround or consolidation plan.",
        ]),
        ("4. Pillar 3 - Private Label & Margin", [
            "Grow private-label products (vitamins, skincare, baby care) to 12% of non-prescription sales by 2030. Increase "
            "the share of Beauty & Personal Care and Vitamins, our highest-margin categories, to lift gross margin to 33% in 2026.",
        ]),
        ("5. Pillar 4 - Saudi Talent", [
            "Reach 40% overall Saudization by end of 2026 and 50% by 2030; build a Saudi pharmacist pipeline through "
            "partnerships with King Saud University and other colleges of pharmacy; reduce pharmacist turnover below 15%.",
        ]),
        ("6. Pillar 5 - Operational Excellence", [
            "Inventory turnover of 8.5x in 2026; expired-stock waste below 0.8% of cost of goods; automated replenishment "
            "and near-expiry redistribution between branches.",
        ]),
        "PAGEBREAK",
        ("7. 2026 Scorecard", [table([
            ["Metric", "2026 Target", "Owner"],
            ["Revenue growth", "10%", "CFO"], ["Gross margin", "33%", "CFO"], ["Net profit margin", ">= 12%", "CFO"],
            ["Online share of revenue", "22%", "Chief Digital Officer"], ["Saudization", "40%", "CHRO"],
            ["Pharmacist turnover", "< 15%", "CHRO"], ["NPS", "65", "COO"], ["Customer satisfaction", "4.5 / 5", "COO"],
            ["Inventory turnover", "8.5x", "COO"], ["Expired-stock waste", "< 0.8% of COGS", "COO"],
            ["New branches", "5", "CEO"]], [6 * cm, 4 * cm, 5 * cm])]),
        ("8. Governance", ["Progress against the scorecard is reported to the Board every quarter. The CEO owns the plan; "
                           "each pillar has an executive sponsor."]),
    ])

    # ------------------------------------------------------------------ 3 HR policy
    build("HR_Policy.pdf", "Human Resources Policy (v4.2, 2025)", [
        ("1. Purpose and Scope", ["This policy applies to all employees of Nahdi Medical Company in branches, warehouses, "
                                  "delivery and headquarters. It complies with the Saudi Labor Law and Ministry of Human "
                                  "Resources and Social Development (MHRSD) regulations."]),
        ("2. Recruitment and Hiring", [
            "All vacancies are first advertised to Saudi nationals through Taqat/Jadarat for at least 14 days. Pharmacists must "
            "hold a valid Saudi Commission for Health Specialties (SCFHS) licence before starting work.",
            "Hiring approval limits: Branch Manager may hire cashiers and delivery staff within the approved headcount; Area "
            "Manager approves pharmacists; CHRO approves all HQ roles and any hire above approved headcount.",
        ]),
        ("3. Saudization (Localization)", [
            "Company target: overall Saudization of at least 40% by 31 December 2026 and 50% by 2030, consistent with the "
            "Strategic Plan. Pharmacist roles must meet the MHRSD community-pharmacy localization quota (minimum 35% Saudi "
            "pharmacists). The company must remain in the Nitaqat 'Platinum' or 'High Green' band at all times.",
            "Each region reports Saudization monthly. Regions below target must submit an action plan within 30 days. "
            "Replacement hiring for resigned non-Saudi staff should prioritise qualified Saudi candidates.",
            "Saudi employees affected by branch closure or restructuring must be offered redeployment to another branch "
            "before any termination is considered.",
        ]),
        "PAGEBREAK",
        ("4. Compensation and Retention", [
            "Salary bands are reviewed annually against market data. A retention allowance of up to 15% of basic salary may "
            "be approved by the CHRO for pharmacists in cities where 12-month pharmacist turnover exceeds 25%.",
            "Exit interviews are mandatory; the CHRO reports turnover by city and role to the Executive Committee quarterly.",
        ]),
        ("5. Leave", [
            "Annual leave: 21 days, rising to 30 days after 5 years of service. Sick leave per Saudi Labor Law. Maternity "
            "leave: 12 weeks fully paid. Hajj leave: 10-15 days once during service. Leave during Ramadan and Eid peaks "
            "requires Area Manager approval to protect branch staffing.",
        ]),
        ("6. Performance Management", [
            "Performance is rated on a 1-5 scale twice a year. Scores of 4.0 and above qualify for the annual bonus; scores "
            "below 2.5 trigger a 90-day Performance Improvement Plan. Pharmacist goals include prescription accuracy, "
            "customer counselling, and loyalty enrolment.",
        ]),
        ("7. Training", ["Every employee completes at least 24 hours of training per year. Saudi pharmacy graduates join a "
                         "12-month Graduate Pharmacist Program."]),
    ])

    # ------------------------------------------------------------------ 4 Procurement & inventory
    build("Procurement_and_Inventory_Policy.pdf", "Procurement and Inventory Policy (2025)", [
        ("1. Purpose", ["To ensure product availability, product safety, and minimum waste across all branches and the "
                        "central warehouse, in line with SFDA Good Distribution Practice."]),
        ("2. Reorder Rules", [
            "Every SKU has a branch-level reorder level based on 14 days of average sales plus safety stock. When on-hand "
            "quantity falls below the reorder level, an automatic replenishment order is raised to the central warehouse. "
            "Items below reorder level for more than 3 days must be escalated to the Area Manager.",
            "Critical medicines (insulin, inhalers, cardiac and diabetes medicines) must never be out of stock; their safety "
            "stock is 21 days.",
        ]),
        ("3. Expiry Handling", [
            "Stock is managed First-Expiry-First-Out (FEFO). Items expiring within 90 days are flagged; within 60 days they "
            "must be (a) redistributed to higher-selling branches, (b) returned to the supplier where the contract allows, "
            "or (c) marked down 20-40% (non-prescription items only). Items within 30 days of expiry are removed from sale "
            "if not sold and destroyed under SFDA rules.",
            "The COO receives a weekly near-expiry report. Expired-stock waste target: below 0.8% of cost of goods sold.",
        ]),
        "PAGEBREAK",
        ("4. Supplier Approval and Purchasing Limits", [
            table([["Purchase value (SAR)", "Approver"], ["Up to 50,000", "Category Manager"],
                   ["50,001 - 500,000", "Procurement Director"], ["500,001 - 5,000,000", "CFO"],
                   ["Above 5,000,000", "CEO (Board notified above 20 million)"]], [6 * cm, 8 * cm]),
            "New suppliers must hold SFDA registration, pass a quality audit, and be approved by the Supplier Committee. "
            "At least three quotations are required for non-pharmaceutical purchases above SAR 100,000.",
        ]),
        ("5. Cold Chain", ["Temperature-sensitive items (2-8 C) such as insulin and vaccines are monitored with data loggers; "
                           "any excursion is quarantined and reported within 24 hours."]),
        ("6. Stock Counts", ["Cycle counts weekly for high-value items and a full count twice a year. Shrinkage above 0.5% "
                             "triggers an investigation."]),
    ])

    # ------------------------------------------------------------------ 5 Board minutes
    f25 = fin(2025, "2025-09")
    f24p = fin(2024, "2024-09")
    build("Board_Meeting_Minutes_Q3_2025.pdf", "Board of Directors - Minutes of Meeting Q3 2025", [
        ("Meeting details", ["Date: 15 October 2025, Riyadh headquarters. Attendance: Chairman, 7 directors, CEO, CFO, COO, "
                             "CHRO, Chief Digital Officer, Company Secretary. Quorum confirmed."]),
        ("1. Financial performance (Jan-Sep 2025)", [
            f"The CFO reported revenue of {M(f25[0])} for the first nine months of 2025, {100*(f25[0]/f24p[0]-1):+.1f}% vs "
            f"the same period of 2024, and net profit of {M(f25[3])}. Gross margin improved slightly thanks to the mix shift "
            "towards Beauty & Personal Care and Vitamins.",
        ]),
        ("2. Online App growth", [
            "The Chief Digital Officer reported that the Online App continues to grow around 35% year on year, far ahead of "
            "store growth of around 5%. The Board welcomed the results but noted the online share is still below the 22% "
            "target for 2026 and asked management to accelerate express delivery and Wasfaty e-prescription integration.",
            "Resolution 2025-Q3-04: The Board approved an additional SAR 12 million for digital and delivery capacity in 2026.",
        ]),
        "PAGEBREAK",
        ("3. Concerns about the Asir / Abha region", [
            "Directors expressed concern that the Asir region is the only region with a negative net margin in 2025. The two "
            "Abha branches (Al Muftaha and Al Khaldiyah) have been loss-making every quarter in 2025, after a new competitor "
            "opened in the area and footfall in both malls declined. Rents in both locations exceed 10% of revenue.",
            "Resolution 2025-Q3-07: Management is requested to present by Q1 2026 a decision on the two Abha branches - "
            "turnaround, relocation or closure - in line with the Expansion Approval Policy, with a plan to redeploy Saudi "
            "staff. The Khamis Mushait branch remains profitable and should be retained.",
        ]),
        ("4. People", ["The CHRO reported Saudization slightly below the 40% target and high pharmacist turnover in "
                       "Jeddah (above 50%). The Board approved a Jeddah pharmacist retention allowance pilot."]),
        ("5. Inventory and risk", ["The COO noted increased near-expiry stock in vitamins, skincare serums and infant "
                                   "formula. The Board asked for a monthly waste report."]),
        ("6. Expansion", ["Management will present business cases for North Riyadh and East Jeddah openings. Each must "
                          "meet the payback requirement of less than 3 years."]),
    ])

    # ------------------------------------------------------------------ 6 Risk register
    risks = [
        ["ID", "Risk", "Likelihood", "Impact", "Owner", "Mitigation"],
        ["R1", "Pharmacist shortage & turnover (Jeddah)", "High", "High", "CHRO", "Retention allowance, graduate program"],
        ["R2", "Saudization below 40% target", "Medium", "High", "CHRO", "Saudi-first hiring, Nitaqat monitoring"],
        ["R3", "Losses in Asir region branches", "High", "Medium", "COO", "Turnaround/closure review Q1 2026"],
        ["R4", "Near-expiry & expired stock waste", "Medium", "Medium", "COO", "FEFO, redistribution, markdowns"],
        ["R5", "Cybersecurity / app data breach", "Medium", "High", "CDO", "NCA ECC controls, PDPL compliance"],
        ["R6", "Regulated drug price cuts (SFDA)", "Medium", "Medium", "CFO", "Mix shift to Beauty/Vitamins"],
        ["R7", "Competition from e-pharmacies", "High", "Medium", "CDO", "Express delivery, loyalty"],
        ["R8", "Supply disruption of critical medicines", "Low", "High", "COO", "21-day safety stock, dual sourcing"],
        ["R9", "Rent escalation in prime locations", "Medium", "Low", "CFO", "Rent-to-revenue cap 10%"],
    ]
    st = ParagraphStyle("cell", parent=P, fontSize=8, leading=10)
    build("Risk_Register_2025.pdf", "Enterprise Risk Register 2025", [
        ("Overview", ["The risk register is reviewed quarterly by the Audit & Risk Committee. Risks are scored on likelihood "
                      "and impact (Low / Medium / High)."]),
        ("Top Risks", [table([[Paragraph(str(x), st) for x in r] for r in risks],
                             [1 * cm, 4.2 * cm, 1.9 * cm, 1.6 * cm, 1.4 * cm, 4.9 * cm])]),
        "PAGEBREAK",
        ("Risk commentary", [
            "R1/R2 People: pharmacist turnover in Jeddah exceeded 50% in the last 12 months, increasing recruitment cost and "
            "putting the 40% Saudization target at risk.",
            "R3 Asir region: two Abha branches are loss-making; continued operation reduces company profit by about SAR 1 "
            "million per year.",
            "R4 Inventory: vitamins, skincare serums, infant formula and insulin pens show near-expiry concentrations. "
            "Insulin requires cold chain and cannot be marked down.",
            "R5 Cyber: growth of the Online App increases exposure of personal health data under the Personal Data "
            "Protection Law (PDPL).",
        ]),
    ])

    # ------------------------------------------------------------------ 7 Expansion policy
    build("Expansion_Approval_Policy.pdf", "Branch Expansion and Closure Approval Policy", [
        ("1. Purpose", ["Defines the financial and strategic criteria to open, relocate or close a branch."]),
        ("2. Business case requirements for a new branch", [
            "Every new branch requires a business case with: location study, catchment population, competitor map, expected "
            "monthly revenue (with benchmark of comparable branches in the same city), rent, capital expenditure (fit-out and "
            "initial stock, typically SAR 1.6-2.0 million), staffing plan and 5-year P&L.",
        ]),
        ("3. Approval criteria (all must be met)", [
            "(a) Payback period of less than 3 years (36 months) on total capital expenditure.",
            "(b) Rent must not exceed 10% of projected revenue.",
            "(c) Monthly break-even within 12 months of opening.",
            "(d) Projected gross margin at least in line with the company average.",
            "(e) Location consistent with Strategic Plan priority areas (e.g. North Riyadh, East Jeddah, Eastern Province).",
            "Business cases failing any criterion are rejected or returned for re-negotiation (e.g. lower rent, smaller "
            "format, revised location).",
        ]),
        "PAGEBREAK",
        ("4. Approval authority", [
            "Capex up to SAR 5 million: CEO approval. Above SAR 5 million or more than 3 openings per quarter: Board approval.",
        ]),
        ("5. Closure and relocation criteria", [
            "A branch is eligible for closure or relocation when it records net losses for four consecutive quarters and "
            "no viable turnaround plan (rent re-negotiation, format change, staffing optimisation) can restore "
            "profitability within 6 months.",
            "Closure decisions consider: one-off costs (lease exit penalty, typically 3 months' rent; severance; stock "
            "write-off), the share of sales expected to transfer to nearby branches, community access to medicines, and "
            "staff redeployment. Saudi employees must be offered redeployment before termination (see HR Policy).",
            "Closure requires CEO approval and Board notification; the Board must approve closure of more than two "
            "branches in a year.",
        ]),
    ])

    # ------------------------------------------------------------------ Budget 2026 (Excel)
    import pandas as pd
    budget = pd.DataFrame([
        ["Retail Operations (branches)", "COO", 52.0, 56.5, "Salaries, utilities, 5 new branches"],
        ["Rent & Facilities", "CFO", 17.4, 19.2, "Includes new branch leases, 3% escalation"],
        ["Digital & Online App", "Chief Digital Officer", 9.0, 21.0, "Incl. SAR 12M board-approved digital/delivery"],
        ["Marketing", "CMO", 5.4, 6.5, "Ramadan, White Friday, app acquisition"],
        ["Supply Chain & Warehouse", "COO", 8.2, 8.9, "Automated replenishment, cold chain"],
        ["Human Resources & Training", "CHRO", 3.1, 4.6, "Saudi graduate program, Jeddah retention allowance"],
        ["IT & Cybersecurity", "CIO", 4.4, 5.3, "NCA ECC, PDPL compliance"],
        ["Finance & Administration", "CFO", 3.8, 3.9, ""],
        ["Expansion Capex (5 branches)", "CEO", 3.6, 9.0, "5 x SAR 1.8M fit-out & initial stock"],
        ["Private Label Development", "Chief Commercial Officer", 1.2, 3.0, "Vitamins & skincare lines"],
    ], columns=["Department", "Owner", "Actual_2025_SAR_M", "Budget_2026_SAR_M", "Notes"])
    budget["Change_pct"] = (100 * (budget.Budget_2026_SAR_M / budget.Actual_2025_SAR_M - 1)).round(1)
    targets = pd.read_sql_query("SELECT metric, target, unit, owner FROM strategic_targets", con)
    path = os.path.join(DOCS_DIR, "Budget_2026.xlsx")
    with pd.ExcelWriter(path, engine="openpyxl") as xw:
        budget.to_excel(xw, sheet_name="Budget_by_Department", index=False)
        targets.to_excel(xw, sheet_name="Targets_2026", index=False)
        pd.DataFrame({"Note": [DISCLAIMER, "Amounts in SAR millions."]}).to_excel(xw, sheet_name="ReadMe", index=False)
    print("created Budget_2026.xlsx")
    con.close()


if __name__ == "__main__":
    main()
