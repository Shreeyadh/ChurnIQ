-- ============================================================================
-- ChurnIQ — Phase 5: SQL Business Analysis
-- sql/02_basic_analysis.sql — Beginner-level queries (1–8)
--
-- Techniques: CASE WHEN, aggregation, JOINs, simple filters.
-- Validated against Phase 4 EDA findings (see reports/eda_report.md).
-- ============================================================================

-- ---------------------------------------------------------------------------
-- Query 1: Total customers, churn rate and retention rate
-- ---------------------------------------------------------------------------
-- Business question: How many customers do we have, and what are the overall
-- churn and retention rates?
-- SQL: shown below.
-- Explanation: Counts all customers in billing and splits them by Churn using
-- CASE WHEN, then computes churn rate and retention rate as percentages of the
-- total. Expected: 7,043 total; 1,869 churned (26.54%); 5,174 retained (73.46%).
-- Interpretation: see reports/sql_analysis_report.md (actual results).
SELECT
    COUNT(*) AS total_customers,
    SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) AS churned_customers,
    SUM(CASE WHEN Churn = 'No' THEN 1 ELSE 0 END) AS retained_customers,
    ROUND(100.0 * SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct,
    ROUND(100.0 * SUM(CASE WHEN Churn = 'No' THEN 1 ELSE 0 END) / COUNT(*), 2) AS retention_rate_pct
FROM billing;

-- ---------------------------------------------------------------------------
-- Query 2: Churn by contract type
-- ---------------------------------------------------------------------------
-- Business question: How does churn vary across contract types (Month-to-month,
-- One year, Two year)?
-- SQL: JOIN subscriptions to billing on customerID, group by Contract.
-- Explanation: Aggregates customers per contract and computes the share that
-- churned. Tests the hypothesis that month-to-month contracts drive churn.
-- Interpretation: see reports/sql_analysis_report.md.
SELECT
    s.Contract AS contract_type,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) AS churned_customers,
    ROUND(100.0 * SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM subscriptions s
JOIN billing b ON s.customerID = b.customerID
GROUP BY s.Contract
ORDER BY churn_rate_pct DESC;

-- ---------------------------------------------------------------------------
-- Query 3: Churn by payment method
-- ---------------------------------------------------------------------------
-- Business question: Which payment method has the highest churn rate?
-- SQL: group billing by PaymentMethod and compute churn share.
-- Explanation: Tests whether manual payment (Electronic check) correlates with
-- higher churn than automated methods. Expected: Electronic check highest.
-- Interpretation: see reports/sql_analysis_report.md.
SELECT
    b.PaymentMethod AS payment_method,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) AS churned_customers,
    ROUND(100.0 * SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM billing b
GROUP BY b.PaymentMethod
ORDER BY churn_rate_pct DESC;

-- ---------------------------------------------------------------------------
-- Query 4: Churn by tenure group (uses a CTE)
-- ---------------------------------------------------------------------------
-- Business question: How does churn vary by customer tenure (months with us)?
-- SQL: CTE buckets tenure into 0-12, 13-24, 25-48, 49-72 months; outer query
-- aggregates churn per bucket.
-- Explanation: New customers (short tenure) are expected to churn more
-- heavily (onboarding cliff). CASE WHEN defines the buckets.
-- Interpretation: see reports/sql_analysis_report.md.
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

-- ---------------------------------------------------------------------------
-- Query 5: Churn by gender (demographics)
-- ---------------------------------------------------------------------------
-- Business question: Does churn differ between Male and Female customers?
-- SQL: JOIN customers to billing, group by gender.
-- Explanation: Simple demographic churn comparison.
-- Interpretation: see reports/sql_analysis_report.md.
SELECT
    c.gender,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) AS churned_customers,
    ROUND(100.0 * SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM customers c
JOIN billing b ON c.customerID = b.customerID
GROUP BY c.gender
ORDER BY churn_rate_pct DESC;

-- ---------------------------------------------------------------------------
-- Query 6: Churn by senior citizen status (demographics)
-- ---------------------------------------------------------------------------
-- Business question: Do senior citizens churn at a different rate?
-- SQL: JOIN customers to billing, group by SeniorCitizen (0/1).
-- Explanation: SeniorCitizen is stored as 0/1; label it for readability.
-- Interpretation: see reports/sql_analysis_report.md.
SELECT
    CASE c.SeniorCitizen WHEN 1 THEN 'Senior Citizen' ELSE 'Not Senior' END AS senior_citizen,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) AS churned_customers,
    ROUND(100.0 * SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM customers c
JOIN billing b ON c.customerID = b.customerID
GROUP BY c.SeniorCitizen
ORDER BY churn_rate_pct DESC;

-- ---------------------------------------------------------------------------
-- Query 7: Churn by partner status (demographics)
-- ---------------------------------------------------------------------------
-- Business question: Do customers with a partner churn less often?
-- SQL: JOIN customers to billing, group by Partner.
-- Explanation: Having a partner may increase account stickiness.
-- Interpretation: see reports/sql_analysis_report.md.
SELECT
    c.Partner AS has_partner,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) AS churned_customers,
    ROUND(100.0 * SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM customers c
JOIN billing b ON c.customerID = b.customerID
GROUP BY c.Partner
ORDER BY churn_rate_pct DESC;

-- ---------------------------------------------------------------------------
-- Query 8: Churn by dependents status (demographics)
-- ---------------------------------------------------------------------------
-- Business question: Do customers with dependents churn less often?
-- SQL: JOIN customers to billing, group by Dependents.
-- Explanation: Dependents may increase switching costs / stickiness.
-- Interpretation: see reports/sql_analysis_report.md.
SELECT
    c.Dependents AS has_dependents,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) AS churned_customers,
    ROUND(100.0 * SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM customers c
JOIN billing b ON c.customerID = b.customerID
GROUP BY c.Dependents
ORDER BY churn_rate_pct DESC;

-- ============================================================================
-- End of basic analysis
-- ============================================================================
