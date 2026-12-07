# Demo Questions (for the recorded video)

Ask these in **💬 CEO Chat**. For Q7 switch on **🏛️ Executive Board mode** first.
Open the "🔧 Tools called" expander under each answer to show which tools ran, with inputs and outputs.

| # | Question | Mode | Expected tools | Insight to highlight |
|---|----------|------|----------------|----------------------|
| 1 | Give me an executive summary of our financial performance in 2025 vs 2024. | CEO | financial_summary | Revenue +8% like-for-like, net profit +16% |
| 2 | Which region is underperforming and why? What should we do? | CEO | branch_performance | Asir/Abha negative net margin; 2 loss-making Abha branches, rent >10% of revenue |
| 3 | How is our online app channel doing compared to stores? | CEO | category_channel_analysis | Online ~+34% YoY vs stores ~+4%; basket 168 vs 92 SAR |
| 4 | What does our strategic plan say about digital health, and are we on track? | CEO | search_company_documents + kpi_dashboard | Target 22% online share in 2026 vs ~18.7% now |
| 5 | Are there inventory risks I should worry about this month? | CEO | inventory_alerts | ~39 lines expiring within 60 days (~457K SAR), items below reorder |
| 6 | What is our Saudization rate and are we meeting the 2026 target per HR policy? | CEO | hr_analytics + search_company_documents | 39.8% vs 40% target; Jeddah pharmacist turnover |
| 7 | Should we close the loss-making branches in Abha? | **Executive Board** | CFO/COO/CHRO tools → CEO synthesis | Board opinions + logged decision |
| 8 | Simulate opening a new branch in North Riyadh with 40,000 SAR monthly rent and 450,000 SAR expected monthly revenue. Approve or reject based on the expansion policy. | CEO | scenario_simulator | Payback ~66 months > 36 → REJECT |
| 9 | Generate a board report for the next board meeting. | CEO | generate_board_report | PDF in `reports/` (download it in 📄 Reports) |
| 10 | Top 5 branches by profit margin in 2025 | CEO | run_sql | Agent writes its own read-only SQL |

Bonus ideas: "Which city has the highest pharmacist turnover?", "What is the budget for Digital & Online App in 2026?",
"What if we raise non-prescription prices by 3%?", "ما هي نسبة السعودة لدينا؟" (Arabic works too).
