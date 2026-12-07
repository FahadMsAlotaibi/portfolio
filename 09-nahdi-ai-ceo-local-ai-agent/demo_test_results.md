# Demo Test Results

Model: `qwen2.5:7b` via Ollama (local). Generated 2026-12-07 07:43.
All 10 questions were run through the real agent (`agent/core.py`) by `tests/run_demo_questions.py`.

---
## Q1. Give me an executive summary of our financial performance in 2025 vs 2024.

- Mode: CEO agent
- Response time: 14.7 s
- Keyword-router fallback used: False
- Tools called: `CEO:financial_summary`, `CEO:financial_summary`

**Answer:**

### Executive Summary of Financial Performance in 2025 vs 2024

**Revenue:**
- **2025 (Jan-Nov):** **393.76M SAR** (8.1% growth vs 2024 Jan-Nov)
- **2024 (Full Year):** **399.51M SAR** (8.2% growth vs 2023)

**Gross Profit:**
- **2025 (Jan-Nov):** **128.79M SAR** (8.8% growth vs 2024 Jan-Nov)
- **2024 (Full Year):** **129.93M SAR** (8.4% growth vs 2023)

**Net Profit:**
- **2025 (Jan-Nov):** **61.80M SAR** (16.1% growth vs 2024 Jan-Nov)
- **2024 (Full Year):** **58.85M SAR** (15.9% growth vs 2023)

**Net Margin:**
- **2025 (Jan-Nov):** **15.7%**
- **2024 (Full Year):** **14.7%**

**Operational Expenses:**
- **2025 (Jan-Nov):** **67.00M SAR** (2.8% growth vs 2024 Jan-Nov)
- **2024 (Full Year):** **71.08M SAR** (2.8% growth vs 2023)

**Average Basket:**
- **2025 (Jan-Nov):** **99.3 SAR**
- **2024 (Full Year):** **97.9 SAR**

**Key Observations:**
- Revenue and gross profit growth are in line, with net profit growth slightly higher in 2025.
- Net margin has improved slightly from 14.7% in 2024 to 15.7% in 2025.
- Operational expenses have increased but remain in check.

**Rationale:** The slight improvement in net margin and net profit growth indicate effective cost management and operational efficiency.

**Sources:** financial_summary(2025), financial_summary(2024)

**Decision:** Continue with current strategies to maintain and improve operational efficiency.
**Rationale:** The growth in revenue and net profit, along with the slight improvement in net margin, suggest that our current strategies are effective.
**Risks:** Potential for increased competition or supply chain disruptions could impact future performance.
**Next steps:** Monitor market trends and operational costs closely to ensure continued growth and profitability.

---

## Q2. Which region is underperforming and why? What should we do?

- Mode: CEO agent
- Response time: 11.6 s
- Keyword-router fallback used: False
- Tools called: `CEO:branch_performance`
- Logged to decision_log id 5

**Answer:**

### Underperforming Region and Analysis

**Underperforming Region:** Asir/Abha

- **Branches with Net Losses:** Abha - Al Khaldiyah, Abha - Al Muftaha
- **Revenue per Branch:** 5.40M SAR
- **Net Profit:** -513.3K SAR
- **Net Margin:** -3.2%
- **Online Share:** 14.2% - 16.6%
- **Rent to Revenue Ratio:** 11.7% - 10.4%

**Rationale:**
The branches in Asir/Abha are underperforming due to significant net losses and negative margins. The online share is relatively low, and the rent-to-revenue ratio is high, indicating high operating costs. The revenue per branch is also lower compared to other regions.

### Recommendations

1. **Review Cost Structure:**
   - Analyze the rent-to-revenue ratio and consider negotiating better lease terms or exploring alternative locations.
   - Review operational costs and identify areas for cost reduction.

2. **Enhance Online Presence:**
   - Increase online marketing efforts to boost the online share, which is currently lower than other regions.
   - Implement targeted online promotions and discounts to attract more customers.

3. **Customer Engagement:**
   - Conduct customer satisfaction surveys to understand the reasons behind low margins and address any issues.
   - Implement loyalty programs to retain existing customers and attract new ones.

4. **Strategic Partnerships:**
   - Explore partnerships with local businesses or community organizations to increase foot traffic and sales.

### Next Steps

1. **Conduct a Cost-Benefit Analysis:**
   - Evaluate the feasibility of negotiating better lease terms or relocating branches in Asir/Abha.

2. **Develop an Online Marketing Strategy:**
   - Create a detailed plan to increase online visibility and sales.

3. **Customer Feedback:**
   - Initiate customer satisfaction surveys to gather insights and improve service.

4. **Monitor Performance:**
   - Regularly review branch performance and adjust strategies as needed.

**Decision:** Implement a cost-reduction strategy and enhance online presence in Asir/Abha.
**Rationale:** Addressing high operating costs and low online engagement can improve branch profitability.
**Risks:** Potential resistance from local management and limited immediate financial impact.
**Next Steps:** Form a task force to develop and execute the plan.

_Sources: branch_performance (SQLite)_

---

## Q3. How is our online app channel doing compared to stores?

- Mode: CEO agent
- Response time: 10.0 s
- Keyword-router fallback used: False
- Tools called: `CEO:category_channel_analysis`

**Answer:**

The online app channel is growing significantly compared to the store channel. Here are the key figures for 2025:

- **Online App Channel:**
  - Revenue: **67.07M SAR** (17.0% of total revenue)
  - Gross Margin: **36.2%**
  - Average Basket Size: **168.2 SAR**
  - Transactions: **398,872**
  - Year-over-Year Growth: **34.0%**

- **Store Channel:**
  - Revenue: **326.69M SAR** (83.0% of total revenue)
  - Gross Margin: **32.0%**
  - Average Basket Size: **91.6 SAR**
  - Transactions: **3,567,278**
  - Year-over-Year Growth: **4.0%**

The online app channel has seen a remarkable 34.0% growth, outpacing the 4.0% growth of the store channel. The online share of revenue has increased from 11.2% in 2023 to 17.0% in 2025, and the target for 2026 is set at 22.0%.

**Sources:** SQLite monthly_sales, strategic_targets

This strong growth indicates that the online app channel is performing well and is a key driver of our revenue. We should continue to invest in digital marketing and user experience to meet the 2026 target.

---

## Q4. What does our strategic plan say about digital health, and are we on track?

- Mode: CEO agent
- Response time: 13.2 s
- Keyword-router fallback used: False
- Tools called: `CEO:search_company_documents`, `CEO:search_company_documents`, `CEO:kpi_dashboard`

**Answer:**

**Digital Health Strategy:**
- **Vision:** Digital health is a top priority, with targets of 22% online revenue share by 2026, rising to 35% by 2030.
- **Initiatives:** E-prescription integration, tele-pharmacy consultations, chronic-disease refill subscriptions, and personalized offers.
- **Investment:** SAR 45 million over 2026-2028 in technology, dark-store micro-fulfilment, and last-mile delivery.

**Current Performance:**
- **Online Share of Revenue:** 18.73% in 2025, compared to the 2026 target of 22%.
- **Trend:** Online share has grown by 3.28 percentage points from the start of the year.
- **Status:** Below target by 3.27 percentage points.

**Are We on Track?**
- **Online Share of Revenue:** The current online share is **18.73%**, which is **BELOW TARGET** by 3.27 percentage points.

**Decision:** Increase focus on digital health initiatives, particularly on expanding online revenue share.
**Rationale:** The online share is lagging behind the strategic target, and there is a significant gap to close.
**Risks:** Potential resistance from existing customers and operational challenges in scaling digital services.
**Next steps:** Develop a detailed action plan to boost online revenue, including targeted marketing campaigns, integration with e-prescription systems, and enhancing tele-pharmacy services. Monitor progress closely and adjust strategies as needed.

_Sources: Strategic_Plan_2026_2030.pdf p.1; kpi_dashboard (SQLite)_

---

## Q5. Are there inventory risks I should worry about this month?

- Mode: CEO agent
- Response time: 6.0 s
- Keyword-router fallback used: False
- Tools called: `CEO:inventory_alerts`

**Answer:**

Based on the current inventory data, there are several items that are expiring soon and below the reorder level, which could pose inventory risks. Here are the key points:

- **Expiring Soon:**
  - **Top Items:** Vitamin C Serum 30ml, Infant Formula Stage 1 800g, Insulin Glargine Pen, Cold & Flu Day/Night, Probiotic 10B 30, and others.
  - **Branches Affected:** Multiple branches across different regions, with significant value at risk (456.7K SAR).

- **Below Reorder Level:**
  - **Count:** 55 items.
  - **Examples:** Metformin 850mg Tabs, Knee Support Brace, Oud Body Lotion, Whitening Toothpaste, Baby Diapers Size 3 (60), Amoxicillin 500mg Caps, and others.

**Decision:** Review and update inventory management policies to ensure timely action on expiring items and maintain adequate stock levels.

**Rationale:** Ensuring that critical medications and products are not lost due to expiration and maintaining optimal stock levels to meet customer demand.

**Risks:** Potential loss of revenue from expired products, customer dissatisfaction, and non-compliance with procurement and inventory policies.

**Next Steps:** 
1. Implement a near-expiry alert system.
2. Develop a clear policy for handling near-expiry items (e.g., markdowns, return to supplier).
3. Conduct a training session for branch managers on inventory management best practices.

_Sources: inventory_alerts (SQLite)_

---

## Q6. What is our Saudization rate and are we meeting the 2026 target per HR policy?

- Mode: CEO agent
- Response time: 5.1 s
- Keyword-router fallback used: False
- Tools called: `CEO:hr_analytics`, `CEO:kpi_dashboard`

**Answer:**

**Saudization Rate:** The current Saudization rate for the whole company as of November 2025 is **39.8%**, which is **BELOW the 2026 target of 40.0%** by 0.2 percentage points.

**Are We Meeting the 2026 Target:** According to the KPI dashboard, the Saudization rate is **BELOW TARGET** by 0.24 percentage points, indicating that we are **NOT meeting the 2026 target**.

**Decision:** Increase Saudization efforts, particularly in roles with lower Saudization rates such as Cashiers, Delivery, and Pharmacists.

**Rationale:** The current Saudization rate is below the target, and there is a risk of not meeting the 2026 goal. Focusing on Saudization initiatives can help improve our compliance with local regulations and enhance our corporate social responsibility.

**Risks:** Implementing Saudization initiatives may face challenges such as finding qualified Saudi candidates, training, and potential short-term impacts on productivity.

**Next Steps:** Develop a targeted Saudization plan, collaborate with HR to identify and attract more Saudi candidates, and provide necessary training and support to ensure smooth integration.

_Sources: hr_analytics (SQLite); kpi_dashboard (SQLite)_

---

## Q7. Should we close the loss-making branches in Abha?

- Mode: Executive Board (CFO + COO + CHRO -> CEO)
- Response time: 12.2 s
- Keyword-router fallback used: False
- Tools called: `CFO:scenario_simulator`, `COO:branch_performance`, `CHRO:scenario_simulator`
- Logged to decision_log id 6

**CFO opinion** (3.0 s, tools: scenario_simulator):

Position: SUPPORT

- Closing Abha branches would improve net profit by SAR 2.19M annually, significantly boosting overall financial performance.
- Both branches have been loss-making for the past 4 quarters, meeting the closure criteria outlined in the Expansion Approval Policy.
- The redeployment of Saudi employees will be feasible within 3 months, minimizing disruption and aligning with our HR policies.

**COO opinion** (3.2 s, tools: branch_performance):

Position: CONDITIONAL

1. **Worst Performing Branches**: Abha - Al Khaldiyah and Abha - Al Muftaha are the worst performers, with net profits of -531.8K SAR and -477.3K SAR, respectively. (Source: branch_performance)
2. **Revenue per Branch**: The average revenue per branch in Abha is 5.40M SAR, which is lower than the regional average of 16.19M SAR. (Source: branch_performance)
3. **Online Share**: Both branches have an online share of less than 15%, indicating potential for growth in digital sales. (Source: branch_performance)

Closing these branches could save costs but might impact local market access. A strategic analysis considering digital expansion and local market dynamics is recommended.

**CHRO opinion** (2.2 s, tools: scenario_simulator):

Position: CONDITIONAL

1. **20 Employees Affected**: 20 employees will be impacted by closing Abha branches, requiring redeployment or severance.
2. **9 Saudi Employees to Redeploy**: 9 Saudi employees will be redeployed, aligning with Saudization goals.
3. **Annual Profit Improvement**: Closing both branches could improve annual profit by 2.19M SAR, enhancing financial health.

Consider redeployment and morale impacts before finalizing the decision.

**Answer:**

**Decision:** APPROVE WITH CONDITIONS

**Rationale:** Closing the loss-making branches in Abha, specifically Abha - Al Khaldiyah and Abha - Al Muftaha, is supported by the financial benefits and alignment with HR policies. The potential annual profit improvement of SAR 2.19M is significant, and redeploying 9 Saudi employees aligns with Saudization goals. However, the COO's concerns about local market access and the potential for growth in digital sales should be addressed through a strategic analysis.

**Risks:** The closure could impact local market access and employee morale. The redeployment of 20 employees, particularly 9 Saudi employees, must be managed carefully to avoid disruption and maintain employee satisfaction.

**Next steps:** 
1. Conduct a strategic analysis of the local market and digital sales potential.
2. Develop a redeployment plan for the 20 affected employees, ensuring alignment with HR policies.
3. Implement the closure plan within 3 months, focusing on minimizing disruption and maintaining customer service.
4. Monitor the impact on local sales and digital performance post-closure and adjust strategies as needed.

Sources: branch_performance, financial_summary, HR policies, kpi_dashboard.

---

## Q8. Simulate opening a new branch in North Riyadh with 40,000 SAR monthly rent and 450,000 SAR expected monthly revenue. Approve or reject based on the expansion policy.

- Mode: CEO agent
- Response time: 6.7 s
- Keyword-router fallback used: False
- Tools called: `CEO:scenario_simulator`
- Logged to decision_log id 4

**Answer:**

**Decision:** Reject opening a new branch in North Riyadh.  
**Rationale:** The payback period is 65.6 months, which exceeds the 36-month threshold set by the expansion policy. Additionally, the rent-to-revenue ratio is 8.9%, which is within the acceptable limit, but the monthly net profit is only 27.4K SAR, indicating that the branch may not achieve profitability within the acceptable timeframe.  
**Risks:** The branch may not generate sufficient revenue to cover its operational costs and achieve the desired profitability, leading to potential financial losses.  
**Next steps:** Re-evaluate the market potential and financial projections for North Riyadh, considering alternative locations or business models that could improve the payback period and profitability.

_Sources: scenario_simulator (SQLite)_

---

## Q9. Generate a board report for the next board meeting.

- Mode: CEO agent
- Response time: 4.9 s
- Keyword-router fallback used: False
- Tools called: `CEO:generate_board_report`

**Answer:**

The board report for the next meeting has been generated and is available at the following path:

**Path:** reports\Board_Report_20261207_074243.pdf

The report includes the following key sections:
- KPIs vs 2026 targets
- Financials for 2023-2025
- Channel and region performance charts
- Loss-making branches
- Inventory risks
- HR and Saudization status
- Recent decisions

Sources: generate_board_report

The report will provide a comprehensive overview of the company's performance and strategic direction for the upcoming year.

---

## Q10. Top 5 branches by profit margin in 2025

- Mode: CEO agent
- Response time: 4.5 s
- Keyword-router fallback used: False
- Tools called: `CEO:run_sql`

**Answer:**

**Top 5 branches by profit margin in 2025:**

- **Riyadh - King Fahd Road**: 19.5% net margin, SAR 2,734,113 net profit
- **Riyadh - Al Yasmin**: 19.0% net margin, SAR 2,403,069 net profit
- **Riyadh - Al Naseem**: 18.3% net margin, SAR 2,331,246 net profit
- **Dammam - Al Faisaliyah**: 18.3% net margin, SAR 2,136,191 net profit
- **Jeddah - Al Safa**: 18.1% net margin, SAR 2,123,442 net profit

Sources: [run_sql]

These branches are performing exceptionally well, with high profit margins. The Riyadh branches dominate the top positions, indicating strong local market performance. The Eastern/Dammam and Makkah/Jeddah branches also show promising results.

---
