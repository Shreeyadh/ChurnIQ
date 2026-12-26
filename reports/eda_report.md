# Exploratory Data Analysis (EDA) Report – ChurnIQ

**Date:** 2026-12-26
**Dataset:** Cleaned IBM Telco Customer Churn (`data/processed/telco_customer_churn_cleaned.csv`)
**Scope:** 7,043 customer records, 21 attributes

---

## 1. Executive Summary & Core KPIs

An exploratory data analysis was conducted on the cleaned telco customer churn dataset to uncover underlying behavioral patterns, risk factors, and revenue exposure drivers.

| Metric | Value |
|--------|-------|
| **Total Customers** | 7,043 |
| **Retained Customers** | 5,174 (73.46%) |
| **Churned Customers** | 1,869 (26.54%) |
| **Monthly Revenue Exposure** | $139,130.85 (30.50% of total monthly revenue) |
| **Total Cumulative Revenue Exposure** | $2,862,926.90 |

*Note: Monthly revenue exposure represents the cumulative monthly billing associated with churned customers and serves as an indicative revenue risk metric, not confirmed net revenue loss.*

---

## 2. Descriptive Statistics for Numerical Variables

| Variable | Count | Mean | Std | Min | 25% | Median (50%) | 75% | Max | Skewness |
|----------|-------|------|-----|-----|-----|--------------|-----|-----|----------|
| **tenure** | 7,043 | 32.37 | 24.56 | 0 | 9 | 29 | 55 | 72 | 0.24 |
| **MonthlyCharges** | 7,043 | $64.76 | $30.09 | $18.25 | $35.50 | $70.35 | $89.85 | $118.75 | -0.22 |
| **TotalCharges** | 7,043 | $2279.73 | $2266.79 | $0.00 | $398.55 | $1394.55 | $3786.60 | $8684.80 | 0.96 |
| **SeniorCitizen** | 7,043 | 0.1621 | 0.3686 | 0 | 0 | 0 | 0 | 1 | 1.83 |

---

## 3. Key Findings & Five Strongest Observed Churn Associations

Based on rigorous cross-tabulation, statistical summaries, and correlation analysis, the five strongest observed churn associations are:

1. **Contract Type (Month-to-Month vs. Term Contracts)**:
   - **Finding**: Month-to-month contract customers exhibit a severe churn rate of **42.71%**, compared to **11.27%** for One-year and **2.83%** for Two-year contracts.
   - **Business Context**: Contract commitment is by far the strongest structural deterrent to churn.

2. **Tenure Duration (New Customer Vulnerability)**:
   - **Finding**: Customers in the 0-12 month tenure group suffer a disproportionately high churn rate of **47.44%**, dropping sharply to **28.71%** for 13-24 months and **9.51%** for 49-72 months.
   - **Business Context**: Customer acquisition is heavily undermined by early-stage churn (onboarding cliff).

3. **Internet Service Type (Fiber Optic Exposure)**:
   - **Finding**: Customers with Fiber Optic internet service experience a high churn rate of **41.89%**, whereas DSL customers churn at **18.96%** and customers without internet service churn at only **7.40%**.
   - **Business Context**: While Fiber Optic generates higher monthly charges, it carries significant customer dissatisfaction or aggressive competitive switching.

4. **Add-on Services (Tech Support & Online Security)**:
   - **Finding**: Customers lacking Tech Support churn at **41.64%** (vs. **15.17%** with Tech Support). Similarly, customers lacking Online Security churn at **41.77%** (vs. **14.61%** with Online Security).
   - **Business Context**: Security and technical enablement bundle stickiness dramatically lowers defection risk.

5. **Payment Method (Electronic Check Preference)**:
   - **Finding**: Customers using Electronic Check payment methods experience a churn rate of **45.29%**, compared to **16.71%** for Bank Transfer (automatic), **15.24%** for Credit Card (automatic), and **19.11%** for Mailed Check.
   - **Business Context**: Payment friction and lack of automatic billing correlates strongly with churn behavior.

---

## 4. Actionable Business Retention Recommendations

1. **Early-Lifecycle Onboarding Intervention (First 90 Days)**:
   - Implement dedicated customer success check-ins and onboarding touchpoints during months 1 through 6 to flatten the steep early tenure churn cliff.

2. **Contract Migration Incentives**:
   - Provide promotional discounts or added-value perks (e.g., free security add-ons) for month-to-month customers who transition to annual or two-year agreements.

3. **Fiber Optic Service Quality Audit**:
   - Investigate technical reliability, pricing satisfaction, and competitor offerings for Fiber Optic subscribers to address the 41.89% churn rate.

4. **Bundle Technical Support & Online Security**:
   - Automatically include or heavily discount Online Security and Tech Support packages for high-value or high-risk customer segments.

5. **Promote Automated Payment Methods**:
   - Incentivize customers away from electronic checks toward automated bank transfers or credit card billing to reduce friction and involuntary churn.

---

## 5. Visualisation Artifacts

Professional visualisations have been generated and saved to `reports/figures/`:
- `reports/figures/churn_distribution.png` — Overall churn breakdown
- `reports/figures/churn_by_contract.png` — Churn rate by contract type
- `reports/figures/churn_by_tenure_group.png` — Churn rate across tenure brackets
- `reports/figures/churn_by_internet_service.png` — Churn rate by internet service type
- `reports/figures/monthly_charges_distribution.png` — Kernel density estimation of monthly charges by churn status
- `reports/figures/correlation_heatmap.png` — Pearson correlation heatmap of numerical variables
