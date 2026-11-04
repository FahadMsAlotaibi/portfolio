# Bank Marketing — Exploratory Data Analysis in Python

**Type:** Individual tutorial · **Course:** MIS 419 Knowledge Management & Data Mining · **Date:** November 2026
**Tools:** Python, pandas, NumPy, Matplotlib, scikit-learn, Jupyter / Google Colab

## The problem
A bank wants to know which customers subscribe to a term deposit. The dataset covers **11,162 customers and 17 variables**.

## What I did
1. **Inspected data quality**: found no NaN values, but many `unknown` values, 688 negative balances, and extreme values in `duration` and `campaign` using the IQR rule. No ages were below 18.
2. **Cleaned the data**: replaced negative balances with the median (550), merged `divorced` and `single` into `not_married`, and converted `deposit` to 1/0.
3. **Answered the analysis questions** and built the charts.
4. **Prepared a modeling copy** with `unknown` converted to NaN, one-hot encoding and feature scaling.

Extreme values were kept, because they are rare but real cases.

## Results
| Question | Answer |
|---|---|
| Customers who subscribed | 47.38% |
| Highest subscription rate by job | Students (74.72%), then retired (66.32%) |
| Average balance | 1,838 euros (subscribed) vs 1,352 euros (not subscribed) |
| Average call duration | 537 seconds (subscribed) vs 223 seconds (not subscribed) |
| Correlation of duration and deposit | 0.45 |
| Customers with both housing and personal loans | 835 |

**Limitation:** `poutcome` is `unknown` for about 75% of customers, so the effect of past campaigns cannot be judged reliably. Correlation also does not prove that longer calls cause subscriptions.

## Charts
<img src="images/subscription_rate_by_job.png" width="600">

<img src="images/duration_vs_balance.png" width="600">

## Files
- [`bank_marketing_eda.ipynb`](bank_marketing_eda.ipynb): full notebook with outputs
- [`bank.csv`](bank.csv): dataset

## Skills demonstrated
Data quality inspection · data cleaning · exploratory data analysis · data visualization · preprocessing for modeling
