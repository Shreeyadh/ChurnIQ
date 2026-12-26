# Feature Dictionary – ChurnIQ Phase 6 (Feature Engineering)

**Date:** 2026-12-26  |  **Source:** `data/processed/telco_customer_churn_cleaned.csv`  |  **Output:** `data/processed/customer_segments.csv`

## Data Leakage Prevention

All engineered features are rule-based and constructed exclusively from **pre-churn customer attributes**. The `Churn` target column is never used to construct any feature, so no target information leaks into the feature set. No encoding, scaling, or resampling is applied to the full dataset, and all thresholds are fixed business rules rather than values learned from the data. This keeps the feature engineering step safe to apply before any train/test split.

## Original (Preserved) Columns

All 21 columns from the cleaned dataset are preserved unchanged in `customer_segments.csv`: `customerID`, `gender`, `SeniorCitizen`, `Partner`, `Dependents`, `tenure`, `PhoneService`, `MultipleLines`, `InternetService`, `OnlineSecurity`, `OnlineBackup`, `DeviceProtection`, `TechSupport`, `StreamingTV`, `StreamingMovies`, `Contract`, `PaperlessBilling`, `PaymentMethod`, `MonthlyCharges`, `TotalCharges`, `Churn`.

## Engineered Candidate Features

| Feature | Type | Definition / Rule | Notes |
|---------|------|-------------------|-------|
| tenure_group | Categorical (ordinal) | pd.cut(tenure, [0, 12, 24, 48, 72]) → '0-12 months', '13-24 months', '25-48 months', '49-72 months' | Fixed business thresholds consistent with SQL Q18 tenure groups. |
| monthly_charges_group | Categorical (ordinal) | pd.cut(MonthlyCharges, [0, 50, 90, inf]) → 'Low (< $50)', 'Medium ($50-$90)', 'High (> $90)' | Round-number business spend tiers; not fitted on data. |
| num_subscribed_services | Numerical (int) | Count of service columns equal to 'Yes' across PhoneService, MultipleLines, OnlineSecurity, OnlineBackup, DeviceProtection, TechSupport, StreamingTV, StreamingMovies. | 'No phone service' / 'No internet service' count as not subscribed. |
| automatic_payment | Binary (1/0) | 1 if PaymentMethod in {Bank transfer (automatic), Credit card (automatic)}, else 0. | Rule-based; not derived from churn rates. |
| long_term_contract | Binary (1/0) | 1 if Contract in {One year, Two year}, else 0. | Month-to-month is the non-long-term baseline. |
| has_online_security | Binary (1/0) | 1 if OnlineSecurity == 'Yes', else 0. | 'No internet service' counts as 0. |
| has_tech_support | Binary (1/0) | 1 if TechSupport == 'Yes', else 0. | 'No internet service' counts as 0. |
| customer_risk_score | Numerical (int, 0-6) | Sum of six binary risk factors (1 point each): month-to-month contract, fiber optic internet, no tech support, no online security, electronic check payment, short tenure (<= 12 months). | Rule-based heuristic from pre-churn attributes only. NOT an ML prediction and NOT derived from the Churn target. |
| risk_segment | Categorical | customer_risk_score 0-1 → 'Low', 2-3 → 'Medium', 4-6 → 'High'. | Segments customers for targeted retention actions. |

## Risk Score Composition

The `customer_risk_score` is an interpretable, rule-based score ranging from 0 (lowest observed risk) to 6 (highest observed risk). Each of the six factors below contributes 1 point. Because every factor is a pre-churn customer attribute, the score can be computed for any customer without knowing their churn outcome, distinguishing it clearly from an ML churn probability.

- **risk_month_to_month**: Contract == 'Month-to-month'
- **risk_fiber_optic**: InternetService == 'Fiber optic'
- **risk_no_tech_support**: TechSupport == 'No'
- **risk_no_online_security**: OnlineSecurity == 'No'
- **risk_electronic_check**: PaymentMethod == 'Electronic check'
- **risk_short_tenure**: tenure <= 12

## Risk Segment Mapping

| customer_risk_score | risk_segment |
|---------------------|--------------|
| 0-1 | Low |
| 2-3 | Medium |
| 4-6 | High |

## Preservation Statement

The original raw dataset (`data/raw/telco_customer_churn.csv`) and the cleaned dataset (`data/processed/telco_customer_churn_cleaned.csv`) are not modified by this script. All engineered output is written to a new file, `data/processed/customer_segments.csv`.
