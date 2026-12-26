# SQL Business Analysis Report — ChurnIQ Phase 5

**Date:** 2026-12-26  
**Dataset:** Cleaned IBM Telco Customer Churn (`data/processed/telco_customer_churn_cleaned.csv`)  
**Database:** `data/processed/churniq.db` (SQLite, 7,043 customer records)  
**Scope:** 25 business-focused SQL queries across beginner, intermediate and advanced levels  
**Schema:** `sql/01_schema.sql` (4 normalized tables: customers, subscriptions, add_on_services, billing)  
**Query files:** `sql/02_basic_analysis.sql` (Q1–8), `sql/03_intermediate_analysis.sql` (Q9–17), `sql/04_advanced_analysis.sql` (Q18–23), `sql/05_business_views.sql` (views + Q24–25)  
**Query results:** `reports/sql_query_results.csv`, `reports/sql_query_results.json`

> **Important caveat:** All figures below describe *observed historical patterns* in the cleaned dataset. Revenue exposure is *indicative* (cumulative monthly billing associated with churned customers), not confirmed net revenue loss. No causal claims are made.

---

## 0. Executive Summary & Core KPIs

| Metric | Value |
|--------|-------|
| Total Customers | 7,043 |
| Churned Customers | 1,869 (26.54%) |
| Retained Customers | 5,174 (73.46%) |
| Monthly Revenue Exposure (churned) | $139,130.85 (30.50% of total monthly revenue) |
| Total Cumulative Revenue Exposure (churned) | $2,862,926.90 |

All SQL results reproduce the Phase 4 EDA findings exactly, confirming the database build and query logic are correct.

---

## Beginner-Level Queries (Q1–Q8)

### Q1: Total customers, churn rate and retention rate

**Business question:** How many customers do we have, and what are the overall churn and retention rates?

**SQL:**
```sql
SELECT
    COUNT(*) AS total_customers,
    SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) AS churned_customers,
    SUM(CASE WHEN Churn = 'No' THEN 1 ELSE 0 END) AS retained_customers,
    ROUND(100.0 * SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct,
    ROUND(100.0 * SUM(CASE WHEN Churn = 'No' THEN 1 ELSE 0 END) / COUNT(*), 2) AS retention_rate_pct
FROM billing;
```

**Explanation:** Counts all 7,043 customers in the billing table and splits them by `Churn` using `CASE WHEN`, then computes churn rate and retention rate as percentages of the total. Demonstrates `COUNT`, `SUM`, `CASE WHEN` and `ROUND`.

**Interpretation:** 7,043 total customers; 1,869 churned (26.54%); 5,174 retained (73.46%). Matches EDA exactly. The baseline churn rate of ~26.5% is the reference point against which every segment is compared.

**Source:** `sql/02_basic_analysis.sql` — Query 1

---

### Q2: Churn by contract type

**Business question:** How does churn vary across contract types (Month-to-month, One year, Two year)?

**SQL:**
```sql
SELECT
    s.Contract AS contract_type,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) AS churned_customers,
    ROUND(100.0 * SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM subscriptions s
JOIN billing b ON s.customerID = b.customerID
GROUP BY s.Contract
ORDER BY churn_rate_pct DESC;
```

**Explanation:** `JOIN`s subscriptions to billing on `customerID`, groups by `Contract`, and computes the churn share per contract using conditional aggregation. Demonstrates `JOIN`, `GROUP BY` and `CASE WHEN`.

**Interpretation (actual results):**
| Contract type | Total customers | Churned | Churn rate |
|---|---|---|---|
| Month-to-month | 3,875 | 1,655 | 42.71% |
| One year | 1,473 | 166 | 11.27% |
| Two year | 1,695 | 48 | 2.83% |

Month-to-month customers churn at ~15× the rate of two-year customers (42.71% vs 2.83%). Contract commitment is the strongest structural deterrent to churn — consistent with EDA Finding 1.

**Source:** `sql/02_basic_analysis.sql` — Query 2

---

### Q3: Churn by payment method

**Business question:** Which payment method has the highest churn rate?

**SQL:**
```sql
SELECT
    b.PaymentMethod AS payment_method,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) AS churned_customers,
    ROUND(100.0 * SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM billing b
GROUP BY b.PaymentMethod
ORDER BY churn_rate_pct DESC;
```

**Explanation:** Groups billing by `PaymentMethod` and computes churn share per method. Demonstrates `GROUP BY` and conditional aggregation on a single table.

**Interpretation (actual results):**
| Payment method | Total customers | Churned | Churn rate |
|---|---|---|---|
| Electronic check | 2,365 | 1,071 | 45.29% |
| Mailed check | 1,612 | 308 | 19.11% |
| Bank transfer (automatic) | 1,544 | 258 | 16.71% |
| Credit card (automatic) | 1,522 | 232 | 15.24% |

Electronic check (manual payment) churns at 45.29% — nearly 3× the rate of credit card (automatic) at 15.24%. Matches EDA Finding 5: payment friction and lack of automatic billing correlate with churn.

**Source:** `sql/02_basic_analysis.sql` — Query 3

---

### Q4: Churn by tenure group (CTE)

**Business question:** How does churn vary by customer tenure (months with us)?

**SQL:**
```sql
WITH tenure_grouped AS (
    SELECT
        b.customerID,
        b.Churn,
        CASE
            WHEN c.tenure BETWEEN 0 AND 12 THEN '0-12 months'
            WHEN c.tenure BETWEEN 13 AND 24 THEN '13-24 months'
            WHEN c.tenure BETWEEN 25 AND 48 THEN '25-48 months'
            ELSE '49-72 months'
        END AS tenure_group
    FROM customers c
    JOIN billing b ON c.customerID = b.customerID
)
SELECT
    tenure_group,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) AS churned_customers,
    ROUND(100.0 * SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM tenure_grouped
GROUP BY tenure_group
ORDER BY
    CASE tenure_group
        WHEN '0-12 months' THEN 1
        WHEN '13-24 months' THEN 2
        WHEN '25-48 months' THEN 3
        ELSE 4
    END;
```

**Explanation:** Uses a CTE to bucket `tenure` into four groups with `CASE WHEN`, then aggregates churn per bucket. Demonstrates `WITH` (CTE), `JOIN`, `GROUP BY`, `CASE WHEN` and custom sort ordering.

**Interpretation (actual results):**
| Tenure group | Total customers | Churned | Churn rate |
|---|---|---|---|
| 0-12 months | 2,186 | 1,037 | 47.44% |
| 13-24 months | 1,024 | 294 | 28.71% |
| 25-48 months | 1,594 | 325 | 20.39% |
| 49-72 months | 2,239 | 213 | 9.51% |

New customers (0-12 months) churn at 47.44% — the highest of any group — dropping to 9.51% for long-tenure customers (49-72 months). This is the "onboarding cliff" (EDA Finding 2): acquisition is heavily undermined by early-stage churn.

**Source:** `sql/02_basic_analysis.sql` — Query 4

---

### Q5: Churn by gender (demographics)

**Business question:** Does churn differ between Male and Female customers?

**SQL:**
```sql
SELECT
    c.gender,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) AS churned_customers,
    ROUND(100.0 * SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM customers c
JOIN billing b ON c.customerID = b.customerID
GROUP BY c.gender
ORDER BY churn_rate_pct DESC;
```

**Explanation:** `JOIN`s customers to billing, groups by `gender`, computes churn share. Simple demographic comparison using `JOIN` and `GROUP BY`.

**Interpretation (actual results):**
| Gender | Total customers | Churned | Churn rate |
|---|---|---|---|
| Female | 3,488 | 939 | 26.92% |
| Male | 3,555 | 930 | 26.16% |

Churn is nearly identical between genders (26.92% vs 26.16%). Gender is not a meaningful churn driver in this dataset.

**Source:** `sql/02_basic_analysis.sql` — Query 5

---

### Q6: Churn by senior citizen status (demographics)

**Business question:** Do senior citizens churn at a different rate?

**SQL:**
```sql
SELECT
    CASE c.SeniorCitizen WHEN 1 THEN 'Senior Citizen' ELSE 'Not Senior' END AS senior_citizen,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) AS churned_customers,
    ROUND(100.0 * SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM customers c
JOIN billing b ON c.customerID = b.customerID
GROUP BY c.SeniorCitizen
ORDER BY churn_rate_pct DESC;
```

**Explanation:** `SeniorCitizen` is stored as 0/1 and labeled for readability with `CASE WHEN`. Groups by status and computes churn share.

**Interpretation (actual results):**
| Senior citizen | Total customers | Churned | Churn rate |
|---|---|---|---|
| Senior Citizen | 1,142 | 476 | 41.68% |
| Not Senior | 5,901 | 1,393 | 23.61% |

Senior citizens churn at 41.68% vs 23.61% for non-seniors — a material difference (18.07 percentage points). Senior status is a notable demographic risk factor.

**Source:** `sql/02_basic_analysis.sql` — Query 6

---

### Q7: Churn by partner status (demographics)

**Business question:** Do customers with a partner churn less often?

**SQL:**
```sql
SELECT
    c.Partner AS has_partner,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) AS churned_customers,
    ROUND(100.0 * SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM customers c
JOIN billing b ON c.customerID = b.customerID
GROUP BY c.Partner
ORDER BY churn_rate_pct DESC;
```

**Explanation:** Groups customers by `Partner` status and computes churn share. Having a partner is hypothesized to increase account stickiness.

**Interpretation (actual results):**
| Has partner | Total customers | Churned | Churn rate |
|---|---|---|---|
| No | 3,641 | 1,200 | 32.96% |
| Yes | 3,402 | 669 | 19.66% |

Customers without a partner churn at 32.96% vs 19.66% with a partner. Partnership is associated with higher account stickiness.

**Source:** `sql/02_basic_analysis.sql` — Query 7

---

### Q8: Churn by dependents status (demographics)

**Business question:** Do customers with dependents churn less often?

**SQL:**
```sql
SELECT
    c.Dependents AS has_dependents,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) AS churned_customers,
    ROUND(100.0 * SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM customers c
JOIN billing b ON c.customerID = b.customerID
GROUP BY c.Dependents
ORDER BY churn_rate_pct DESC;
```

**Explanation:** Groups customers by `Dependents` status and computes churn share. Dependents are hypothesized to increase switching costs/stickiness.

**Interpretation (actual results):**
| Has dependents | Total customers | Churned | Churn rate |
|---|---|---|---|
| No | 4,933 | 1,543 | 31.28% |
| Yes | 2,110 | 326 | 15.45% |

Customers without dependents churn at 31.28% vs 15.45% with dependents — the largest demographic gap in this batch (~15.8 points). Dependents strongly associate with retention.

**Source:** `sql/02_basic_analysis.sql` — Query 8

---

## Intermediate-Level Queries (Q9–Q17)

### Q9: Churn by internet service

**Business question:** How does churn differ across internet service types (DSL, Fiber optic, No internet service)?

**SQL:**
```sql
SELECT
    s.InternetService AS internet_service,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) AS churned_customers,
    ROUND(100.0 * SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM subscriptions s
JOIN billing b ON s.customerID = b.customerID
GROUP BY s.InternetService
ORDER BY churn_rate_pct DESC;
```

**Explanation:** `JOIN`s subscriptions to billing, groups by `InternetService`. Tests whether Fiber optic customers churn more than DSL or non-internet customers.

**Interpretation (actual results):**
| Internet service | Total customers | Churned | Churn rate |
|---|---|---|---|
| Fiber optic | 3,096 | 1,297 | 41.89% |
| DSL | 2,421 | 459 | 18.96% |
| No | 1,526 | 113 | 7.40% |

Fiber optic churns at 41.89% vs 18.96% for DSL and 7.40% with no internet service. Matches EDA Finding 3: Fiber optic carries significant churn risk despite generating higher monthly charges.

**Source:** `sql/03_intermediate_analysis.sql` — Query 9

---

### Q10: Monthly charges associated with churned customers (revenue exposure)

**Business question:** How much monthly recurring revenue is associated with churned customers (indicative revenue exposure)?

**SQL:**
```sql
SELECT
    SUM(CASE WHEN Churn = 'Yes' THEN MonthlyCharges ELSE 0 END) AS monthly_revenue_exposure_churned_usd,
    SUM(MonthlyCharges) AS total_monthly_revenue_usd,
    ROUND(
        100.0 * SUM(CASE WHEN Churn = 'Yes' THEN MonthlyCharges ELSE 0 END)
        / SUM(MonthlyCharges), 2
    ) AS pct_of_total_monthly_revenue,
    SUM(CASE WHEN Churn = 'Yes' THEN TotalCharges ELSE 0 END) AS total_cumulative_revenue_exposure_churned_usd
FROM billing;
```

**Explanation:** Sums `MonthlyCharges` where `Churn = 'Yes'`, plus share of total monthly revenue, and cumulative `TotalCharges` exposure. Mirrors the EDA revenue exposure metric. Labeled indicative, not confirmed net loss.

**Interpretation (actual results):**
| Metric | Value |
|---|---|
| Monthly revenue exposure (churned) | $139,130.85 |
| Total monthly revenue | $456,116.60 |
| Share of total monthly revenue | 30.50% |
| Total cumulative revenue exposure (churned) | $2,862,926.90 |

~30.5% of total monthly recurring revenue is associated with churned customers. Matches EDA exactly ($139,130.85 / 30.50%). This is indicative revenue at risk, not confirmed net loss.

**Source:** `sql/03_intermediate_analysis.sql` — Query 10

---

### Q11: Churn by tech support (add-on service)

**Business question:** Do customers without Tech Support churn more?

**SQL:**
```sql
SELECT
    a.TechSupport AS has_tech_support,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) AS churned_customers,
    ROUND(100.0 * SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM add_on_services a
JOIN billing b ON a.customerID = b.customerID
GROUP BY a.TechSupport
ORDER BY churn_rate_pct DESC;
```

**Explanation:** `JOIN`s add_on_services to billing, groups by `TechSupport`. Technical enablement is hypothesized to reduce defection risk.

**Interpretation (actual results):**
| Tech support | Total customers | Churned | Churn rate |
|---|---|---|---|
| No | 3,473 | 1,446 | 41.64% |
| Yes | 2,044 | 310 | 15.17% |
| No internet service | 1,526 | 113 | 7.40% |

Customers without Tech Support churn at 41.64% vs 15.17% with it. Matches EDA Finding 4: security and technical enablement dramatically lower defection risk.

**Source:** `sql/03_intermediate_analysis.sql` — Query 11

---

### Q12: Churn by online security (add-on service)

**Business question:** Do customers without Online Security churn more?

**SQL:**
```sql
SELECT
    a.OnlineSecurity AS has_online_security,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) AS churned_customers,
    ROUND(100.0 * SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM add_on_services a
JOIN billing b ON a.customerID = b.customerID
GROUP BY a.OnlineSecurity
ORDER BY churn_rate_pct DESC;
```

**Explanation:** `JOIN`s add_on_services to billing, groups by `OnlineSecurity`. Security add-ons are hypothesized to increase stickiness.

**Interpretation (actual results):**
| Online security | Total customers | Churned | Churn rate |
|---|---|---|---|
| No | 3,498 | 1,461 | 41.77% |
| Yes | 2,019 | 295 | 14.61% |
| No internet service | 1,526 | 113 | 7.40% |

Customers without Online Security churn at 41.77% vs 14.61% with it. Matches EDA Finding 4 (Online Security variant).

**Source:** `sql/03_intermediate_analysis.sql` — Query 12

---

### Q13: High-risk segment — month-to-month + fiber optic + no tech support

**Business question:** Which combination of attributes defines a high-risk churn segment based on observed historical patterns?

**SQL:**
```sql
SELECT
    COUNT(*) AS segment_customers,
    SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) AS churned_in_segment,
    ROUND(
        100.0 * SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2
    ) AS segment_churn_rate_pct
FROM customers c
JOIN subscriptions s ON c.customerID = s.customerID
JOIN add_on_services a ON c.customerID = a.customerID
JOIN billing b ON c.customerID = b.customerID
WHERE s.Contract = 'Month-to-month'
  AND s.InternetService = 'Fiber optic'
  AND a.TechSupport = 'No';
```

**Explanation:** Joins all four tables, filters to the observed high-risk combination (month-to-month contract, fiber optic internet, no tech support — the three strongest individual churn drivers from EDA), and computes its churn rate and customer count. No causal claim — purely descriptive of observed patterns.

**Interpretation (actual results):**
| Metric | Value |
|---|---|
| Segment customers | 1,796 |
| Churned in segment | 1,033 |
| Segment churn rate | 57.52% |

This segment of 1,796 customers churns at 57.52% — more than double the baseline of 26.54%. It represents the highest-risk observable combination in the data and is a prime target for retention intervention.

**Source:** `sql/03_intermediate_analysis.sql` — Query 13

---

### Q14: High-risk segments ranked (all contract × internet × tech support combos)

**Business question:** Rank every contract × internet service × tech support combination by churn rate to prioritize retention targeting.

**SQL:**
```sql
WITH segment_stats AS (
    SELECT
        s.Contract AS contract,
        s.InternetService AS internet_service,
        a.TechSupport AS tech_support,
        COUNT(*) AS total_customers,
        SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) AS churned_customers,
        ROUND(
            100.0 * SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2
        ) AS churn_rate_pct
    FROM subscriptions s
    JOIN add_on_services a ON s.customerID = a.customerID
    JOIN billing b ON s.customerID = b.customerID
    GROUP BY s.Contract, s.InternetService, a.TechSupport
)
SELECT
    contract,
    internet_service,
    tech_support,
    total_customers,
    churned_customers,
    churn_rate_pct
FROM segment_stats
ORDER BY churn_rate_pct DESC;
```

**Explanation:** A CTE aggregates per combination of contract × internet service × tech support; the outer query orders by churn rate descending. Surface-level segment ranking using only observed historical patterns.

**Interpretation (actual results):** Top segments by churn rate:
| Contract | Internet service | Tech support | Customers | Churned | Churn rate |
|---|---|---|---|---|---|
| Month-to-month | Fiber optic | No | 1,796 | 1,033 | 57.52% |
| Month-to-month | Fiber optic | Yes | 332 | 129 | 38.86% |
| Month-to-month | DSL | No | 884 | 317 | 35.86% |
| Month-to-month | DSL | Yes | 339 | 77 | 22.71% |
| One year | Fiber optic | Yes | 226 | 46 | 20.35% |

...down to the safest segment (Two year × No internet service × No internet service) at 0.78% (638 customers, 5 churned). Month-to-month dominates the high-risk end; two-year contracts dominate the low-risk end regardless of other attributes. Supports prioritizing retention interventions on month-to-month customers first.

**Source:** `sql/03_intermediate_analysis.sql` — Query 14

---

### Q15: Customer ranking by monthly charges (window functions)

**Business question:** Rank all customers by their monthly charges, showing both a dense rank and a row number for tie handling.

**SQL:**
```sql
SELECT
    b.customerID,
    b.MonthlyCharges,
    b.Churn,
    RANK() OVER (ORDER BY b.MonthlyCharges DESC) AS monthly_charges_rank,
    ROW_NUMBER() OVER (ORDER BY b.MonthlyCharges DESC) AS monthly_charges_row_number
FROM billing b
ORDER BY b.MonthlyCharges DESC
LIMIT 20;
```

**Explanation:** Demonstrates window functions `RANK()` and `ROW_NUMBER()` over `ORDER BY MonthlyCharges DESC` for customer-level ranking. `RANK()` ties share the same rank; `ROW_NUMBER()` breaks ties arbitrarily.

**Interpretation (actual results):** Top customers by monthly charges:
| Customer | Monthly charges | Churn | Rank | Row number |
|---|---|---|---|---|
| 7569-NMZYQ | $118.75 | No | 1 | 1 |
| 8984-HPEMB | $118.65 | No | 2 | 2 |
| 5989-AXPUC | $118.60 | No | 3 | 3 |
| 5734-EJKXG | $118.60 | No | 3 | 4 |
| 8199-ZLLSA | $118.35 | Yes | 5 | 5 |

Note `RANK()` assigns both 5989-AXPUC and 5734-EJKXG rank 3 (tied at $118.60), while `ROW_NUMBER()` gives them 3 and 4. The highest-charge churned customer (8199-ZLLSA, $118.35) appears at rank 5 — a high-value churn risk worth win-back attention.

**Source:** `sql/03_intermediate_analysis.sql` — Query 15

---

### Q16: Customer ranking by tenure within each contract type (window function)

**Business question:** Within each contract type, which customers have the longest tenure (most loyal), ranked?

**SQL:**
```sql
SELECT
    b.customerID,
    s.Contract,
    c.tenure,
    b.Churn,
    RANK() OVER (PARTITION BY s.Contract ORDER BY c.tenure DESC) AS tenure_rank_within_contract
FROM customers c
JOIN subscriptions s ON c.customerID = s.customerID
JOIN billing b ON c.customerID = b.customerID
ORDER BY s.Contract, tenure_rank_within_contract
LIMIT 30;
```

**Explanation:** Demonstrates `RANK()` partitioned by `Contract` and ordered by `tenure DESC` — ranking within groups rather than globally.

**Interpretation (actual results):** Within Month-to-month, the longest-tenure customers have 72 months tenure (e.g., 9481-IEBZY, 0129-KPTWJ), yet some still churned. Shows that even long tenure doesn't guarantee retention on month-to-month contracts — consistent with Q18's finding that month-to-month churn remains elevated even at 49-72 months (26.02%).

**Source:** `sql/03_intermediate_analysis.sql` — Query 16

---

### Q17: Average monthly charges by churn status (subquery)

**Business question:** Do churned customers pay higher or lower average monthly charges than retained customers?

**SQL:**
```sql
SELECT
    status,
    total_customers,
    churned_customers,
    ROUND(avg_monthly_charges, 2) AS avg_monthly_charges_usd
FROM (
    SELECT
        Churn AS status,
        COUNT(*) AS total_customers,
        SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) AS churned_customers,
        AVG(MonthlyCharges) AS avg_monthly_charges
    FROM billing
    GROUP BY Churn
)
ORDER BY avg_monthly_charges DESC;
```

**Explanation:** An inner subquery computes per-status averages; the outer query labels and orders them. Connects charges to churn outcome for revenue-risk context. Demonstrates a subquery in the `FROM` clause.

**Interpretation (actual results):**
| Status | Total customers | Avg monthly charges |
|---|---|---|
| Yes (churned) | 1,869 | $74.44 |
| No (retained) | 5,174 | $61.27 |

Churned customers pay a higher average monthly charge ($74.44) than retained customers ($61.27) — a $13.17 difference. Higher-spending customers are overrepresented among churners, reinforcing that revenue risk concentrates in higher-value accounts.

**Source:** `sql/03_intermediate_analysis.sql` — Query 17

---

## Advanced-Level Queries (Q18–Q23)

### Q18: Churn rate by tenure group AND contract type (two-dimensional)

**Business question:** Within each tenure group, how does contract type affect churn? Identifies where short-tenure month-to-month customers concentrate.

**SQL:**
```sql
WITH tenure_grouped AS (
    SELECT
        c.customerID,
        c.tenure,
        CASE
            WHEN c.tenure BETWEEN 0 AND 12 THEN '0-12 months'
            WHEN c.tenure BETWEEN 13 AND 24 THEN '13-24 months'
            WHEN c.tenure BETWEEN 25 AND 48 THEN '25-48 months'
            ELSE '49-72 months'
        END AS tenure_group
    FROM customers c
)
SELECT
    tg.tenure_group,
    s.Contract AS contract_type,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) AS churned_customers,
    ROUND(
        100.0 * SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2
    ) AS churn_rate_pct
FROM tenure_grouped tg
JOIN subscriptions s ON tg.customerID = s.customerID
JOIN billing b ON tg.customerID = b.customerID
GROUP BY tg.tenure_group, s.Contract
ORDER BY
    CASE tg.tenure_group
        WHEN '0-12 months' THEN 1
        WHEN '13-24 months' THEN 2
        WHEN '25-48 months' THEN 3
        ELSE 4
    END,
    churn_rate_pct DESC;
```

**Explanation:** A CTE buckets tenure, then joins subscriptions & billing and groups by both tenure group and contract type. Two-dimensional cross-tabulation using `CASE WHEN`, `JOIN` and conditional aggregation.

**Interpretation (actual results):**
| Tenure group | Contract type | Customers | Churned | Churn rate |
|---|---|---|---|---|
| 0-12 months | Month-to-month | 1,994 | 1,024 | 51.35% |
| 0-12 months | One year | 124 | 13 | 10.48% |
| 0-12 months | Two year | 68 | 0 | 0.00% |
| 13-24 months | Month-to-month | 737 | 278 | 37.72% |
| ... | ... | ... | ... | ... |
| 49-72 months | Two year | 1,263 | 42 | 3.33% |

Even among new customers (0-12 months), month-to-month churns at 51.35% vs 0.00% for two-year. Contract commitment protects across all tenure bands. The most dangerous segment is new + month-to-month (1,994 customers, 51.35% churn).

**Source:** `sql/04_advanced_analysis.sql` — Query 18

---

### Q19: Churn by paperless billing × payment method (cross-tab)

**Business question:** Does paperless billing combined with a manual payment method (Electronic check) drive higher churn?

**SQL:**
```sql
SELECT
    s.PaperlessBilling AS paperless_billing,
    b.PaymentMethod AS payment_method,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) AS churned_customers,
    ROUND(
        100.0 * SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2
    ) AS churn_rate_pct
FROM subscriptions s
JOIN billing b ON s.customerID = b.customerID
GROUP BY s.PaperlessBilling, b.PaymentMethod
ORDER BY churn_rate_pct DESC;
```

**Explanation:** Conditional aggregation across two billing-related dimensions (`PaperlessBilling` × `PaymentMethod`). Identifies whether paperless + manual payment compounds churn risk.

**Interpretation (actual results):**
| Paperless billing | Payment method | Customers | Churned | Churn rate |
|---|---|---|---|---|
| Yes | Electronic check | 1,742 | 867 | 49.77% |
| No | Electronic check | 623 | 204 | 32.74% |
| Yes | Mailed check | 656 | 179 | 27.29% |
| Yes | Bank transfer (automatic) | 891 | 186 | 20.88% |
| Yes | Credit card (automatic) | 882 | 168 | 19.05% |

Paperless billing + electronic check churns at 49.77% — the highest combination — vs 32.74% for electronic check without paperless. Paperless billing appears to compound the risk of manual payment, possibly reflecting less payment friction awareness or easier switching.

**Source:** `sql/04_advanced_analysis.sql` — Query 19

---

### Q20: Customers with zero tenure but non-month-to-month contract (anomaly check)

**Business question:** Are there customers with tenure = 0 who are NOT on a month-to-month contract (data-quality / business-rule anomaly)?

**SQL:**
```sql
SELECT
    c.customerID,
    c.tenure,
    s.Contract,
    b.Churn,
    b.MonthlyCharges
FROM customers c
JOIN subscriptions s ON c.customerID = s.customerID
JOIN billing b ON c.customerID = b.customerID
WHERE c.tenure = 0
  AND s.Contract <> 'Month-to-month'
ORDER BY c.customerID;
```

**Explanation:** Filters `tenure = 0` AND `Contract <> 'Month-to-month'`. A brand-new customer should logically start on month-to-month; anything else is an operational anomaly worth reviewing (not necessarily a data error).

**Interpretation (actual results):** 11 customers have tenure = 0 with a non-month-to-month contract (e.g., 1371-DWPAZ on Two year at $56.05, 2520-SGTTA on Two year at $20.00). All are retained (Churn = 'No') in this sample. Small in number (11 of 7,043) but worth an operational review — they may reflect data-entry quirks or mid-term migrations recorded at inception.

**Source:** `sql/04_advanced_analysis.sql` — Query 20

---

### Q21: Monthly revenue exposure by contract type (churned customers only)

**Business question:** Which contract type contributes the most indicative monthly revenue exposure from churned customers?

**SQL:**
```sql
WITH contract_exposure AS (
    SELECT
        s.Contract AS contract_type,
        COUNT(*) AS churned_customers,
        ROUND(SUM(CASE WHEN b.Churn = 'Yes' THEN b.MonthlyCharges ELSE 0 END), 2) AS monthly_revenue_exposure_usd
    FROM subscriptions s
    JOIN billing b ON s.customerID = b.customerID
    WHERE b.Churn = 'Yes'
    GROUP BY s.Contract
)
SELECT
    contract_type,
    churned_customers,
    monthly_revenue_exposure_usd,
    RANK() OVER (ORDER BY monthly_revenue_exposure_usd DESC) AS exposure_rank
FROM contract_exposure
ORDER BY exposure_rank;
```

**Explanation:** Filters to churned customers, sums `MonthlyCharges` per contract type, and ranks contracts by exposure with a window function. Connects revenue exposure to contract type for retention-investment prioritization.

**Interpretation (actual results):**
| Contract type | Churned customers | Monthly revenue exposure | Exposure rank |
|---|---|---|---|
| Month-to-month | 1,655 | $120,847.10 | 1 |
| One year | 166 | $14,118.45 | 2 |
| Two year | 48 | $4,165.30 | 3 |

Month-to-month accounts for $120,847.10 of the $139,130.85 total monthly revenue exposure (~87%). Retention investment in month-to-month customers protects the largest share of recurring revenue.

**Source:** `sql/04_advanced_analysis.sql` — Query 21

---

### Q22: High-risk scoring — composite churn-risk score per customer

**Business question:** Assign each customer an observed-pattern churn-risk score (0–3) based on how many high-risk attributes they exhibit, then rank.

**SQL:**
```sql
WITH risk_factors AS (
    SELECT
        b.customerID,
        b.Churn,
        CASE WHEN s.Contract = 'Month-to-month' THEN 1 ELSE 0 END AS risk_month_to_month,
        CASE WHEN s.InternetService = 'Fiber optic' THEN 1 ELSE 0 END AS risk_fiber_optic,
        CASE WHEN a.TechSupport = 'No' THEN 1 ELSE 0 END AS risk_no_tech_support
    FROM billing b
    JOIN subscriptions s ON b.customerID = s.customerID
    JOIN add_on_services a ON b.customerID = a.customerID
),
scored AS (
    SELECT
        customerID,
        Churn,
        risk_month_to_month,
        risk_fiber_optic,
        risk_no_tech_support,
        (risk_month_to_month + risk_fiber_optic + risk_no_tech_support) AS risk_score
    FROM risk_factors
)
SELECT
    customerID,
    Churn,
    risk_month_to_month,
    risk_fiber_optic,
    risk_no_tech_support,
    risk_score,
    RANK() OVER (ORDER BY risk_score DESC, customerID) AS risk_rank
FROM scored
ORDER BY risk_score DESC, customerID
LIMIT 30;
```

**Explanation:** A CTE computes per-customer risk indicators via `CASE WHEN`; an outer query sums them into a score (0–3) and ranks with `RANK()`. Risk factors (observed historically, not causal): month-to-month contract, fiber optic internet, no tech support.

**Interpretation (actual results):** The top of the ranking is dominated by risk_score = 3 customers (all three risk factors present). Of the first 30 ranked customers, a mix have Churn = 'Yes' and 'No' — confirming these are *observed-pattern risk indicators*, not deterministic predictors. For example, 0004-TLHLJ (score 3) churned, while 0018-NYROU (score 3) did not. This score is useful for prioritizing outreach, not for deterministic classification.

**Source:** `sql/04_advanced_analysis.sql` — Query 22

---

### Q23: Average tenure of churned vs retained customers (subquery + correlated logic)

**Business question:** Is the average tenure of churned customers materially lower than retained customers (early-life churn)?

**SQL:**
```sql
SELECT
    churned.avg_tenure_churned_months,
    retained.avg_tenure_retained_months,
    ROUND(retained.avg_tenure_retained_months - churned.avg_tenure_churned_months, 2) AS tenure_gap_months
FROM (
    SELECT AVG(c.tenure) AS avg_tenure_churned_months
    FROM customers c
    JOIN billing b ON c.customerID = b.customerID
    WHERE b.Churn = 'Yes'
) churned
CROSS JOIN (
    SELECT AVG(c.tenure) AS avg_tenure_retained_months
    FROM customers c
    JOIN billing b ON c.customerID = b.customerID
    WHERE b.Churn = 'No'
) retained;
```

**Explanation:** Two subqueries (one correlated to churn status) compute average tenure per group; a `CROSS JOIN` combines them and the outer query computes the gap. Quantifies the onboarding cliff in months.

**Interpretation (actual results):**
| Metric | Value |
|---|---|
| Avg tenure (churned) | 17.98 months |
| Avg tenure (retained) | 37.57 months |
| Tenure gap | 19.59 months |

Churned customers have ~19.6 months shorter average tenure than retained customers. Quantifies the early-life churn / onboarding cliff: customers who leave do so roughly two years earlier in their lifecycle than those who stay.

**Source:** `sql/04_advanced_analysis.sql` — Query 23

---

## Business Views & Advanced Queries (Q24–Q25)

### Views created in `sql/05_business_views.sql`

**`v_customer_churn_summary`** — Denormalized analytical view joining all four tables into one customer-level row with churn outcome, demographics, subscription, add-on service and billing attributes. Columns include `customerID`, `Churn`, `tenure`, `tenure_group`, `gender`, `SeniorCitizen`, `Partner`, `Dependents`, `PhoneService`, `MultipleLines`, `InternetService`, `Contract`, `PaperlessBilling`, `PaymentMethod`, `MonthlyCharges`, `TotalCharges`, `OnlineSecurity`, `OnlineBackup`, `DeviceProtection`, `TechSupport`, `StreamingTV`, `StreamingMovies`. Written once, reused by downstream queries so joins are maintained in one place.

**`v_churn_by_segment`** — Pre-aggregated churn rate by contract × internet service × tech support. Used for segment prioritization.

---

### Q24: Churn by tenure group × internet service (using the summary view)

**Business question:** Within each tenure group, how does internet service type affect churn? Helps target service-quality improvements by customer lifecycle stage.

**SQL:**
```sql
SELECT
    tenure_group,
    InternetService,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) AS churned_customers,
    ROUND(
        100.0 * SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2
    ) AS churn_rate_pct
FROM v_customer_churn_summary
GROUP BY tenure_group, InternetService
ORDER BY
    CASE tenure_group
        WHEN '0-12 months' THEN 1
        WHEN '13-24 months' THEN 2
        WHEN '25-48 months' THEN 3
        ELSE 4
    END,
    churn_rate_pct DESC;
```

**Explanation:** Two-dimensional cross-tabulation (tenure group × internet service) built on the reusable `v_customer_churn_summary` view rather than re-joining base tables. Demonstrates view reuse + `CASE WHEN` grouping.

**Interpretation (actual results):**
| Tenure group | Internet service | Customers | Churned | Churn rate |
|---|---|---|---|---|
| 0-12 months | Fiber optic | 923 | 645 | 69.88% |
| 0-12 months | DSL | 750 | 300 | 40.00% |
| 0-12 months | No | 513 | 92 | 17.93% |
| 13-24 months | Fiber optic | 449 | 219 | 48.78% |
| ... | ... | ... | ... | ... |
| 49-72 months | No | 437 | 6 | 1.37% |

The most dangerous cell is new customers (0-12 months) on Fiber optic: 69.88% churn. Churn declines with tenure for every internet service type, and "No internet service" customers churn least at every tenure band. Service-quality improvements for Fiber optic should prioritize new subscribers.

**Source:** `sql/05_business_views.sql` — Query 24

---

### Q25: Top churned customers by monthly charges (revenue at risk, ranked)

**Business question:** Which churned customers represent the largest monthly recurring revenue at risk, ranked? Prioritizes win-back outreach by value.

**SQL:**
```sql
SELECT
    customerID,
    tenure_group,
    Contract,
    InternetService,
    PaymentMethod,
    MonthlyCharges AS monthly_charges_usd,
    TotalCharges AS total_charges_usd,
    RANK() OVER (ORDER BY MonthlyCharges DESC) AS revenue_at_risk_rank
FROM v_customer_churn_summary
WHERE Churn = 'Yes'
ORDER BY MonthlyCharges DESC
LIMIT 20;
```

**Explanation:** Window function `RANK()` over `MonthlyCharges DESC`, filtered to `Churn = 'Yes'`, from the summary view. Combines revenue exposure with customer-level ranking for actionable win-back prioritization. Indicative revenue at risk, not confirmed loss.

**Interpretation (actual results):** Top churned customers by monthly charges (revenue at risk):
| Rank | Customer | Tenure group | Contract | Internet service | Payment method | Monthly charges | Total charges |
|---|---|---|---|---|---|---|---|
| 1 | 8199-ZLLSA | 49-72 months | One year | Fiber optic | Bank transfer (automatic) | $118.35 | $7,804.15 |
| 2 | 2889-FPWRM | 49-72 months | One year | Fiber optic | Bank transfer (automatic) | $117.80 | $8,684.80 |
| 3 | 2302-ANTDP | 25-48 months | Month-to-month | Fiber optic | Electronic check | $117.45 | $5,438.90 |
| 4 | 9053-JZFKV | 49-72 months | Two year | Fiber optic | Credit card (automatic) | $116.20 | $7,752.30 |
| 5 | 1444-VVSGW | 49-72 months | One year | Fiber optic | Credit card (automatic) | $115.65 | $7,968.85 |

The highest-value churned customer pays $118.35/month. Notably, rank 1 is a long-tenure (49-72 months) one-year contract customer — showing churn can strike even committed, long-tenure accounts. Win-back outreach should prioritize these high-monthly-charge churners first.

**Source:** `sql/05_business_views.sql` — Query 25

---

## Validation Against EDA Findings

Every SQL result was checked against the Phase 4 EDA reference values in `reports/eda_report.md` and `reports/eda_summary.csv`:

| Metric | EDA reference | SQL result | Match |
|---|---|---|---|
| Total customers | 7,043 | 7,043 | ✓ |
| Churned | 1,869 (26.54%) | 1,869 (26.54%) | ✓ |
| Retained | 5,174 (73.46%) | 5,174 (73.46%) | ✓ |
| Monthly revenue exposure | $139,130.85 (30.50%) | $139,130.85 (30.50%) | ✓ |
| Total cumulative exposure | $2,862,926.90 | $2,862,926.90 | ✓ |
| Contract: Month-to-month | 42.71% | 42.71% | ✓ |
| Contract: One year | 11.27% | 11.27% | ✓ |
| Contract: Two year | 2.83% | 2.83% | ✓ |
| Internet: Fiber optic | 41.89% | 41.89% | ✓ |
| Internet: DSL | 18.96% | 18.96% | ✓ |
| Internet: No | 7.40% | 7.40% | ✓ |
| Payment: Electronic check | 45.29% | 45.29% | ✓ |
| Payment: Mailed check | 19.11% | 19.11% | ✓ |
| Tech Support: No | 41.64% | 41.64% | ✓ |
| Online Security: No | 41.77% | 41.77% | ✓ |
| Tenure 0-12 months | 47.44% | 47.44% | ✓ |
| High-risk segment (M2M+Fiber+NoTechSupport) | — | 57.52% | (SQL-derived) |

All 25 queries execute successfully against `data/processed/churniq.db` and reproduce the EDA findings exactly where comparable. The database build passed all 8 validation checks (row counts, PK uniqueness, FK integrity, churn values, tenure range, TotalCharges non-negativity, tenure=0 ⇒ TotalCharges=0 business rule).

---

## Deliverables

| Deliverable | Path | Status |
|---|---|---|
| Schema DDL | `sql/01_schema.sql` | Complete |
| Beginner analysis (Q1–8) | `sql/02_basic_analysis.sql` | Complete |
| Intermediate analysis (Q9–17) | `sql/03_intermediate_analysis.sql` | Complete |
| Advanced analysis (Q18–23) | `sql/04_advanced_analysis.sql` | Complete |
| Business views + Q24–25 | `sql/05_business_views.sql` | Complete |
| Database build script | `src/build_database.py` | Complete (executed, validated) |
| Query executor | `src/execute_sql_queries.py` | Complete |
| Query results (CSV) | `reports/sql_query_results.csv` | Complete (25 queries) |
| Query results (JSON) | `reports/sql_query_results.json` | Complete (25 queries) |
| This analysis report | `reports/sql_analysis_report.md` | Complete |
| Database validation tests | `tests/test_database.py` | Pending (see below) |

---

## Remaining: Database Validation Tests

Per the Phase 5 task list, database validation tests should be added to `tests/` following the pattern of `tests/test_data_cleaning.py`. These tests would assert:
- `data/processed/churniq.db` exists
- All 4 tables have 7,043 rows
- `customerID` is unique in `customers`
- No orphaned `customerID`s in `subscriptions`, `add_on_services`, `billing`
- `billing.Churn` ∈ {'Yes','No'}, with 1,869 / 5,174 split
- `tenure` range 0–72
- `TotalCharges` ≥ 0
- `tenure = 0` ⇒ `TotalCharges = 0`

**Next step:** Add `tests/test_database.py`, run `pytest` in `tests/`, then update `README.md` with verified Phase 5 progress and stop (per instructions: no ML modeling, no Power BI, no git commits yet).
