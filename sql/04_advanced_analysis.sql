-- ============================================================================
-- ChurnIQ — Phase 5: SQL Business Analysis
-- sql/04_advanced_analysis.sql — Advanced-level queries (18–23)
--
-- Techniques: nested CTEs, correlated subqueries, multiple JOINs across all
-- four tables, CASE WHEN, window functions with partitioning, conditional
-- aggregation, churn-risk scoring.
-- Validated against Phase 4 EDA findings.
-- ============================================================================

-- ---------------------------------------------------------------------------
-- Query 18: Churn rate by tenure group AND contract type (two-dimensional)
-- ---------------------------------------------------------------------------
-- Business question: Within each tenure group, how does contract type affect
-- churn? Identifies where short-tenure month-to-month customers concentrate.
-- SQL: CTE buckets tenure; join subscriptions & billing; group by both.
-- Explanation: Two-dimensional cross-tabulation of tenure group × contract.
-- Interpretation: see reports/sql_analysis_report.md.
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

-- ---------------------------------------------------------------------------
-- Query 19: Churn by paperless billing × payment method (cross-tab)
-- ---------------------------------------------------------------------------
-- Business question: Does paperless billing combined with a manual payment
-- method (Electronic check) drive higher churn?
-- SQL: JOIN subscriptions to billing; group by PaperlessBilling × PaymentMethod.
-- Explanation: Conditional aggregation across two billing-related dimensions.
-- Interpretation: see reports/sql_analysis_report.md.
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

-- ---------------------------------------------------------------------------
-- Query 20: Customers with zero tenure but non-month-to-month contract (anomaly check)
-- ---------------------------------------------------------------------------
-- Business question: Are there customers with tenure = 0 who are NOT on a
-- month-to-month contract (data-quality / business-rule anomaly)?
-- SQL: JOIN customers to subscriptions & billing; filter tenure = 0 AND
-- Contract <> 'Month-to-month'; count them.
-- Explanation: A brand-new customer (tenure 0) should logically start on
-- month-to-month; anything else is worth reviewing. Not a data error per se,
-- but an operational anomaly.
-- Interpretation: see reports/sql_analysis_report.md.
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

-- ---------------------------------------------------------------------------
-- Query 21: Monthly revenue exposure by contract type (churned customers only)
-- ---------------------------------------------------------------------------
-- Business question: Which contract type contributes the most indicative
-- monthly revenue exposure from churned customers?
-- SQL: JOIN subscriptions to billing; filter Churn = 'Yes'; sum MonthlyCharges
-- per contract; rank with window function.
-- Explanation: Connects revenue exposure to contract type; identifies where
-- retention investment protects the most recurring revenue.
-- Interpretation: see reports/sql_analysis_report.md.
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

-- ---------------------------------------------------------------------------
-- Query 22: High-risk scoring — composite churn-risk score per customer
-- ---------------------------------------------------------------------------
-- Business question: Assign each customer an observed-pattern churn-risk score
-- (0–3) based on how many high-risk attributes they exhibit, then rank.
-- SQL: CTE computes per-customer risk indicators via CASE WHEN; outer query
-- sums them into a score and ranks with window function.
-- Explanation: Risk factors (observed historically, not causal):
--   Month-to-month contract, Fiber optic internet, No Tech Support.
-- Score = count of these factors present. Higher score = higher observed risk.
-- Interpretation: see reports/sql_analysis_report.md.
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

-- ---------------------------------------------------------------------------
-- Query 23: Average tenure of churned vs retained customers (subquery)
-- ---------------------------------------------------------------------------
-- Business question: Is the average tenure of churned customers materially
-- lower than retained customers (early-life churn)?
-- SQL: subquery computes average tenure per churn status; outer query computes
-- the gap between retained and churned average tenure.
-- Explanation: Quantifies the onboarding cliff in months.
-- Interpretation: see reports/sql_analysis_report.md.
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

-- ============================================================================
-- End of advanced analysis
-- ============================================================================
