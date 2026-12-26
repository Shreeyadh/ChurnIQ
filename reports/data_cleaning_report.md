# Data Cleaning Report – ChurnIQ Project

**Date:** 2026-12-22
**Dataset:** IBM Telco Customer Churn (`data/raw/telco_customer_churn.csv`)
**Output:** `data/processed/telco_customer_churn_cleaned.csv`

## Summary of Transformations

The following cleaning transformations were applied to the raw dataset:

1. **Whitespace trimming**: All string columns were trimmed of leading and trailing whitespace.
2. **TotalCharges type conversion**: The `TotalCharges` column was converted from string to float64. Blank values became NaN during coercion.
3. **Missing TotalCharges imputation**: 11 rows with missing `TotalCharges` were identified. All 11 belong to customers with `tenure=0` (new customers who have not yet been billed). Per business rule, these were set to `0.0` since they have accrued no charges.
4. **Data type alignment**: Numerical columns (`tenure`, `MonthlyCharges`, `TotalCharges`, `SeniorCitizen`) were cast to `int64` or `float64`. Categorical columns were cast to `str` and preserved as-is for Power BI and SQL analysis.
5. **customerID preservation**: The `customerID` column was preserved as a unique identifier with no transformations applied.
6. **No ML-specific processing**: No encoding, scaling, or resampling was applied; these are left for the modeling stage.

## Before-and-After Statistics

| Metric | Before Cleaning | After Cleaning |
|--------|-----------------|----------------|
| Rows | 7,043 | 7,043 |
| Columns | 21 | 21 |
| Duplicate rows | 0 | 0 |
| Duplicate customer IDs | 0 | 0 |
| Missing TotalCharges | 11 (0.1562%) | 0 (0.0%) |
| Missing TotalCharges (tenure=0) | 11 | N/A (imputed) |
| Missing TotalCharges (tenure>0) | 0 | N/A (imputed) |
| TotalCharges min | 18.80 | 0.00 |
| TotalCharges max | 8684.80 | 8684.80 |
| MonthlyCharges min | 18.25 | 18.25 |
| MonthlyCharges max | 118.75 | 118.75 |
| Tenure min | 0 | 0 |
| Tenure max | 72 | 72 |

## Business Rule Justification

**Missing TotalCharges → 0.0 for tenure=0 customers:**

All 11 rows with missing `TotalCharges` values have `tenure=0`, meaning these are new customers who joined in the current billing cycle and have not yet been billed. Since `TotalCharges` represents the cumulative amount charged to date, a value of `0.0` is the correct business value for customers with zero tenure. Setting missing values to `0.0` avoids introducing bias from imputation using other customers' data and reflects the true state of the business (no charges accrued yet).

**Alternative approaches considered and rejected:**
- Imputing with `MonthlyCharges`: Rejected because tenure=0 customers may not have completed even one billing cycle, so assuming one month of charges is speculative.
- Imputing with median/mode: Rejected because it would assign charges from unrelated customers to new customers, distorting the data distribution.
- Dropping rows: Rejected because these are legitimate customer records that should be retained for analysis.

## Data Validation Results

✅ All validation checks passed:
- Row count: 7,043 ✅
- Column count: 21 ✅
- No duplicate customer IDs ✅
- No missing TotalCharges values ✅
- No negative numerical values ✅
- All Churn values are valid ('Yes'/'No') ✅

## Conclusion

The cleaned dataset preserves all 7,043 customer records with no data loss.
Missing `TotalCharges` values were handled using a defensible business rule,
and all columns have appropriate data types. The original raw dataset remains unchanged.
