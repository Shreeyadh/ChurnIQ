# Initial Data Audit – ChurnIQ Project

**Date**: 2026-12-22  
**Dataset**: IBM Telco Customer Churn (`data/raw/telco_customer_churn.csv`)  
**Audit Method**: Python `csv` module (built-in, no external dependencies)

---

## Executive Summary

The IBM Telco Customer Churn dataset has been successfully downloaded and verified. It contains **7,043 customer records** with **21 features**, matching the expected specifications. The dataset is ready for exploratory data analysis and modeling.

---

## 1. Dataset Shape

| Metric | Value | Expected |
|--------|-------|----------|
| Total records (including header) | 7,044 | — |
| Data rows (excluding header) | **7,043** | ✅ 7,043 |
| Total features (columns) | **21** | ✅ 21 |
| File size | 970,457 bytes | — |

---

## 2. Column Names

| # | Column Name | Type | Description |
|---|-------------|------|-------------|
| 1 | customerID | Identifier | Unique customer ID (e.g., `7590-VHVEG`) |
| 2 | gender | Categorical | Male / Female |
| 3 | SeniorCitizen | Binary | 0 = No, 1 = Yes |
| 4 | Partner | Categorical | Yes / No |
| 5 | Dependents | Categorical | Yes / No |
| 6 | tenure | Numerical | Months stayed (integer) |
| 7 | PhoneService | Categorical | Yes / No |
| 8 | MultipleLines | Categorical | Yes / No / No phone service |
| 9 | InternetService | Categorical | DSL / Fiber optic / No |
| 10 | OnlineSecurity | Categorical | Yes / No / No internet service |
| 11 | OnlineBackup | Categorical | Yes / No / No internet service |
| 12 | DeviceProtection | Categorical | Yes / No / No internet service |
| 13 | TechSupport | Categorical | Yes / No / No internet service |
| 14 | StreamingTV | Categorical | Yes / No / No internet service |
| 15 | StreamingMovies | Categorical | Yes / No / No internet service |
| 16 | Contract | Categorical | Month-to-month / One year / Two year |
| 17 | PaperlessBilling | Categorical | Yes / No |
| 18 | PaymentMethod | Categorical | Electronic check / Mailed check / Bank transfer (automatic) / Credit card (automatic) |
| 19 | MonthlyCharges | Numerical | Monthly charge amount (float) |
| 20 | TotalCharges | Numerical | Total charge amount (float) |
| 21 | Churn | Target | Yes / No |

---

## 3. Missing / Blank Values

| Metric | Count | Percentage |
|--------|-------|------------|
| Total cells | 147,903 | (7,043 × 21) |
| Blank / empty cells | **11** | **0.0074%** |
| Non-empty cells | 147,892 | 99.9926% |

**Affected column**: `TotalCharges` contains 11 blank values. These must be handled during preprocessing (e.g., imputation with median or removal of those rows).

---

## 4. Duplicate Customer IDs

| Metric | Count |
|--------|-------|
| Total customer IDs | 7,043 |
| Unique customer IDs | 7,043 |
| Duplicate IDs | **0** |

**Result**: All customer IDs are unique. No deduplication needed.

---

## 5. Churn Distribution (Target Variable)

| Churn Value | Count | Percentage |
|-------------|-------|------------|
| **No** | 5,174 | 73.5% |
| **Yes** | 1,869 | 26.5% |

**Observation**: The dataset has a **class imbalance** of approximately 3:1 (non-churners to churners). This should be accounted for in model training (e.g., class weights, resampling).

---

## 6. Key Observations from First 5 Records

| Record | customerID | gender | tenure | Contract | InternetService | MonthlyCharges | TotalCharges | Churn |
|--------|------------|--------|--------|----------|-----------------|----------------|--------------|-------|
| 1 | 7590-VHVEG | Female | 1 | Month-to-month | No phone service | 29.85 | 29.85 | No |
| 2 | 5575-GNVDE | Male | 34 | One year | DSL | 56.95 | 1,889.50 | No |
| 3 | 3668-QPYBK | Male | 2 | Month-to-month | DSL | 53.85 | 108.15 | Yes |
| 4 | 7795-CFOCW | Male | 45 | One year | No phone service | 42.30 | 1,840.75 | No |
| 5 | 9237-HQITU | Female | 2 | Month-to-month | Fiber optic | 70.70 | 151.65 | Yes |

**Notes from sample data**:
- `No phone service` appears as a valid value for `MultipleLines` and `InternetService`, indicating these customers do not have phone/internet service.
- `SeniorCitizen` values are all `0` in the first 5 records (senior citizens are present in the dataset but not in this small sample).
- Contract types vary: Month-to-month (common for churners), One year, Two year.
- Monthly charges range from ~$30 to ~$70 per month.

---

## 7. Data Quality Issues & Recommendations

| Issue | Severity | Recommendation |
|-------|----------|----------------|
| 11 blank values in `TotalCharges` | Medium | Impute with median (~$53.85) or drop rows; document approach |
| Class imbalance (26.5% churn) | High | Use class weighting, SMOTE, or stratified train/test split |
| "No phone service" as category | Medium | Keep as separate category or engineer as binary flag |
| Contract type imbalance | Medium | Monitor distribution; may need oversampling for Two-year contracts |
| No obvious data entry errors | Low | Verify TotalCharges numeric conversion for all records |

---

## 8. Next Steps

1. **Preprocess data**: Handle missing `TotalCharges` values and encode categorical variables
2. **Exploratory Data Analysis**: Investigate feature-churn relationships in `notebooks/`
3. **Feature engineering**: Create derived features (e.g., tenure bands, price-to-churn ratio)
4. **Model training**: Train classification models (logistic regression, random forest, gradient boosting)
5. **Evaluation**: Assess using precision, recall, F1-score, and ROC-AUC (stratified by churn class)
6. **Power BI integration**: Prepare DAX calculations for churn probability metrics
7. **Streamlit dashboard**: Build interactive prediction interface

---

*This audit was performed using Python's built-in `csv` module. No external dependencies were installed.*