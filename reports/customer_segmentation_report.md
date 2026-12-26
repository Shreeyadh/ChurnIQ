# Customer Segmentation Report – ChurnIQ Phase 6

**Date:** 2026-12-26  |  **Source:** `data/processed/customer_segments.csv`  |  **Segmented dataset:** 7,043 customers, 36 attributes (21 original + 15 engineered)

## Executive Summary

- **Total customers:** 7,043
- **Churned customers:** 1,869 (26.54%)
- **Retained customers:** 5,174 (73.46%)
- **Total monthly charges:** $456,116.60
- **Monthly revenue exposure (churned):** $139,130.85 (30.50% of total)

Customers were segmented by tenure group, monthly charges group, contract type, and number of subscribed services. A rule-based customer risk score (0-6) was computed from pre-churn attributes and used to assign each customer to a Low / Medium / High risk segment. High-value customers (top 20% by MonthlyCharges who are retained) and historically vulnerable segments (churn rate above the overall rate with meaningful size) were identified for targeted retention action.

## Overall Customer Profile

| Metric | Value |
|--------|-------|
| Total customers | 7,043 |
| Churned customers | 1,869 (26.54%) |
| Retained customers | 5,174 (73.46%) |
| Mean tenure | 32.37 months |
| Mean monthly charges | $64.76 |
| Mean subscribed services | 3.36 |
| Automatic payment customers | 3,066 (43.53%) |
| Long-term contract customers | 3,168 (44.98%) |
| Tech support subscribers | 2,044 (29.02%) |
| Online security subscribers | 2,019 (28.67%) |
| Total monthly charges (all customers) | $456,116.60 |
| Monthly charges (historical churned) | $139,130.85 (30.50% of total) |

### Segmentation by Tenure Group

| Segment | Customers | Churned | Churn Rate % | Monthly Charges (Sum) | Mean Monthly Charges |
|---------|-----------|---------|--------------|-----------------------|----------------------|
| 0-12 months | 2,186 | 1,037 | 47.44% | $122,629.75 | $56.10 |
| 13-24 months | 1,024 | 294 | 28.71% | $62,829.85 | $61.36 |
| 25-48 months | 1,594 | 325 | 20.39% | $105,093.30 | $65.93 |
| 49-72 months | 2,239 | 213 | 9.51% | $165,563.70 | $73.95 |

### Segmentation by Monthly Charges Group

| Segment | Customers | Churned | Churn Rate % | Monthly Charges (Sum) | Mean Monthly Charges |
|---------|-----------|---------|--------------|-----------------------|----------------------|
| Low (< $50) | 2,299 | 361 | 15.70% | $63,190.10 | $27.49 |
| Medium ($50-$90) | 3,005 | 938 | 31.21% | $217,255.00 | $72.30 |
| High (> $90) | 1,739 | 570 | 32.78% | $175,671.50 | $101.02 |

### Segmentation by Contract Type

| Segment | Customers | Churned | Churn Rate % | Monthly Charges (Sum) | Mean Monthly Charges |
|---------|-----------|---------|--------------|-----------------------|----------------------|
| Month-to-month | 3,875 | 1,655 | 42.71% | $257,294.15 | $66.40 |
| One year | 1,473 | 166 | 11.27% | $95,816.60 | $65.05 |
| Two year | 1,695 | 48 | 2.83% | $103,005.85 | $60.77 |

### Segmentation by Number of Subscribed Services

| Segment | Customers | Churned | Churn Rate % | Monthly Charges (Sum) | Mean Monthly Charges |
|---------|-----------|---------|--------------|-----------------------|----------------------|
| 0.0 | 80 | 35 | 43.75% | $1,992.30 | $24.90 |
| 1.0 | 1,701 | 359 | 21.11% | $51,165.70 | $30.08 |
| 2.0 | 1,188 | 390 | 32.83% | $60,738.20 | $51.13 |
| 3.0 | 965 | 352 | 36.48% | $66,928.55 | $69.36 |
| 4.0 | 922 | 289 | 31.34% | $72,586.00 | $78.73 |
| 5.0 | 908 | 232 | 25.55% | $78,366.35 | $86.31 |
| 6.0 | 676 | 152 | 22.49% | $63,302.25 | $93.64 |
| 7.0 | 395 | 49 | 12.41% | $39,273.75 | $99.43 |
| 8.0 | 208 | 11 | 5.29% | $21,763.50 | $104.63 |

### Segmentation by Risk Segment

| Segment | Customers | Churned | Churn Rate % | Monthly Charges (Sum) | Mean Monthly Charges |
|---------|-----------|---------|--------------|-----------------------|----------------------|
| Low | 2,341 | 88 | 3.76% | $116,950.25 | $49.96 |
| Medium | 2,135 | 396 | 18.55% | $141,408.65 | $66.23 |
| High | 2,567 | 1,385 | 53.95% | $197,757.70 | $77.04 |

## High-Value Customers

High-value customers are defined as retained customers (Churn = 'No') whose MonthlyCharges are at or above the 80th percentile ($94.25). 948 customers qualify.

| customerID | MonthlyCharges | Contract | Tenure (months) | Risk Score | Risk Segment |
|------------|----------------|----------|-----------------|------------|--------------|
| 7569-NMZYQ | $118.75 | Two year | 72 | 1 | Low |
| 8984-HPEMB | $118.65 | Two year | 71 | 2 | Medium |
| 5734-EJKXG | $118.60 | One year | 61 | 2 | Medium |
| 5989-AXPUC | $118.60 | Two year | 68 | 1 | Low |
| 9924-JPRMC | $118.20 | Two year | 72 | 2 | Medium |
| 3810-DVDQQ | $117.60 | Two year | 72 | 1 | Low |
| 9739-JLPQJ | $117.50 | Two year | 72 | 1 | Low |
| 6904-JLBGY | $117.35 | Two year | 72 | 1 | Low |
| 4282-MSACW | $117.20 | One year | 68 | 1 | Low |
| 6650-BWFRT | $117.15 | Two year | 72 | 1 | Low |
| 9788-HNGUT | $116.95 | Two year | 72 | 1 | Low |
| 1488-PBLJN | $116.85 | Two year | 72 | 1 | Low |
| 0017-IUDMW | $116.80 | Two year | 72 | 1 | Low |
| 8628-MFKAX | $116.75 | Two year | 72 | 1 | Low |
| 3258-ZKPAI | $116.60 | Two year | 72 | 1 | Low |

## Historically Vulnerable Segments

A segment is flagged as vulnerable when its historical churn rate exceeds the overall rate (26.54%) and it represents at least 1% of the customer base.

### Vulnerable Segments by Tenure Group

| Segment | Customers | Churned | Churn Rate % | Monthly Charges (Sum) | Mean Monthly Charges |
|---------|-----------|---------|--------------|-----------------------|----------------------|
| 0-12 months | 2,186 | 1,037 | 47.44% | $122,629.75 | $56.10 |
| 13-24 months | 1,024 | 294 | 28.71% | $62,829.85 | $61.36 |

### Vulnerable Segments by Contract Type

| Segment | Customers | Churned | Churn Rate % | Monthly Charges (Sum) | Mean Monthly Charges |
|---------|-----------|---------|--------------|-----------------------|----------------------|
| Month-to-month | 3,875 | 1,655 | 42.71% | $257,294.15 | $66.40 |

### Vulnerable Segments by Monthly Charges Group

| Segment | Customers | Churned | Churn Rate % | Monthly Charges (Sum) | Mean Monthly Charges |
|---------|-----------|---------|--------------|-----------------------|----------------------|
| Medium ($50-$90) | 3,005 | 938 | 31.21% | $217,255.00 | $72.30 |
| High (> $90) | 1,739 | 570 | 32.78% | $175,671.50 | $101.02 |

### Vulnerable Segments by Subscribed Services

| Segment | Customers | Churned | Churn Rate % | Monthly Charges (Sum) | Mean Monthly Charges |
|---------|-----------|---------|--------------|-----------------------|----------------------|
| 0.0 | 80 | 35 | 43.75% | $1,992.30 | $24.90 |
| 2.0 | 1,188 | 390 | 32.83% | $60,738.20 | $51.13 |
| 3.0 | 965 | 352 | 36.48% | $66,928.55 | $69.36 |
| 4.0 | 922 | 289 | 31.34% | $72,586.00 | $78.73 |

### Vulnerable Segments by Risk Segment

| Segment | Customers | Churned | Churn Rate % | Monthly Charges (Sum) | Mean Monthly Charges |
|---------|-----------|---------|--------------|-----------------------|----------------------|
| High | 2,567 | 1,385 | 53.95% | $197,757.70 | $77.04 |

## Targeted Retention Recommendations

1. Early-tenure onboarding: '0-12 months' has the highest tenure-based churn rate at 47.44% (1,037 of 2,186 customers). Deploy dedicated success check-ins in the first 6 months.
2. Contract migration: 'Month-to-month' customers churn at 42.71% (1,655 of 3,875). Offer incentives to move month-to-month customers to one- or two-year terms.
3. Spend-tier attention: 'Medium ($50-$90)' customers churn at 31.21%. Review pricing and value perception for this spend band.
4. Service bundling: customers with 0.0 subscribed service(s) churn at 43.75%. Encourage adoption of security, tech support, and streaming add-ons to increase stickiness.
5. High-risk outreach: 2,567 customers are in the 'High' risk segment (score 4-6) with a 53.95% historical churn rate and $197,757.70 in monthly charges associated with this segment. Prioritize proactive retention offers.
6. Rule-based vs ML distinction: The customer_risk_score and risk_segment used here are rule-based heuristics computed from pre-churn attributes (month-to-month contract, fiber optic internet, no tech support, no online security, electronic check, short tenure). They are NOT ML predictions, do not use the Churn target, and should be used for segmentation and prioritization only — not as churn probabilities.

## Rule-Based Risk Score vs. ML Predictions

The `customer_risk_score` (0-6) and `risk_segment` (Low/Medium/High) used throughout this report are **rule-based heuristics**, not machine-learning predictions. They are computed exclusively from pre-churn customer attributes:

- Month-to-month contract

- Fiber optic internet service

- No tech support

- No online security

- Electronic check payment

- Short tenure (<= 12 months)

Each factor contributes 1 point. Because the Churn target is never used to construct the score, it can be calculated for any customer before their churn outcome is known. This makes it suitable for segmentation and outreach prioritization, but it is **not** a churn probability and should not be interpreted as one. ML model training and probabilistic churn prediction are intentionally out of scope for Phase 6.

## Data Preservation

The original raw dataset (`data/raw/telco_customer_churn.csv`) and the cleaned dataset (`data/processed/telco_customer_churn_cleaned.csv`) are not modified. All segmentation output is written to a new file, `data/processed/customer_segments.csv`.
