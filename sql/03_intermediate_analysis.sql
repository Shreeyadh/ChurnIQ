-- ============================================================================
-- ChurnIQ — Phase 5: SQL Business Analysis
-- sql/03_intermediate_analysis.sql — Intermediate-level queries (9–17)
--
-- Techniques: subqueries, CTEs, JOINs across multiple tables, CASE WHEN,
-- window functions (ROW_NUMBER, RANK), aggregations with GROUP BY.
-- Validated against Phase 4 EDA findings.
-- ============================================================================

-- ---------------------------------------------------------------------------
-- Query 9: Churn by internet service
-- ---------------------------------------------------------------------------
-- Business question: How does churn differ across internet service types
-- (DSL, Fiber optic, No internet service)?
-- SQL: JOIN subscriptions to billing, group by InternetService.
-- Explanation: Tests whether Fiber optic customers churn more than DSL or
-- non-internet customers. Expected: Fiber optic highest churn.
-- Interpretation: see reports/sql_analysis_report.md.
SELECT
    s.InternetService AS internet_service,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) AS churned_customers,
    ROUND(100.0 * SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM subscriptions s
JOIN billing b ON s.customerID = b.customerID
GROUP BY s.InternetService
ORDER BY churn_rate_pct DESC;

-- ---------------------------------------------------------------------------
-- Query 10: Monthly charges associated with churned customers (revenue exposure)
-- ---------------------------------------------------------------------------
-- Business question: How much monthly recurring revenue is associated with
-- churned customers (indicative revenue exposure)?
-- SQL: sum MonthlyCharges where Churn = 'Yes', plus share of total.
-- Explanation: Mirrors the EDA revenue exposure metric: cumulative MonthlyCharges
-- of churned customers. Labeled indicative, not confirmed net loss.
-- Interpretation: see reports/sql_analysis_report.md. Expected ~$139,130.85
-- (~30.50% of total monthly revenue).
SELECT
    SUM(CASE WHEN Churn = 'Yes' THEN MonthlyCharges ELSE 0 END) AS monthly_revenue_exposure_churned_usd,
    SUM(MonthlyCharges) AS total_monthly_revenue_usd,
    ROUND(
        100.0 * SUM(CASE WHEN Churn = 'Yes' THEN MonthlyCharges ELSE 0 END)
        / SUM(MonthlyCharges), 2
    ) AS pct_of_total_monthly_revenue,
    SUM(CASE WHEN Churn = 'Yes' THEN TotalCharges ELSE 0 END) AS total_cumulative_revenue_exposure_churned_usd
FROM billing;

-- ---------------------------------------------------------------------------
-- Query 11: Churn by tech support (add-on service)
-- ---------------------------------------------------------------------------
-- Business question: Do customers without Tech Support churn more?
-- SQL: JOIN add_on_services to billing, group by TechSupport.
-- Explanation: Technical enablement may reduce defection risk.
-- Expected: TechSupport = 'No' churns much higher than 'Yes'.
-- Interpretation: see reports/sql_analysis_report.md.
SELECT
    a.TechSupport AS has_tech_support,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) AS churned_customers,
    ROUND(100.0 * SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM add_on_services a
JOIN billing b ON a.customerID = b.customerID
GROUP BY a.TechSupport
ORDER BY churn_rate_pct DESC;

-- ---------------------------------------------------------------------------
-- Query 12: Churn by online security (add-on service)
-- ---------------------------------------------------------------------------
-- Business question: Do customers without Online Security churn more?
-- SQL: JOIN add_on_services to billing, group by OnlineSecurity.
-- Explanation: Security add-ons may increase stickiness.
-- Expected: OnlineSecurity = 'No' churns much higher than 'Yes'.
-- Interpretation: see reports/sql_analysis_report.md.
SELECT
    a.OnlineSecurity AS has_online_security,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) AS churned_customers,
    ROUND(100.0 * SUM(CASE WHEN b.Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS churn_rate_pct
FROM add_on_services a
JOIN billing b ON a.customerID = b.customerID
GROUP BY a.OnlineSecurity
ORDER BY churn_rate_pct DESC;

-- ---------------------------------------------------------------------------
-- Query 13: High-risk segment — month-to-month + fiber optic + no tech support
-- ---------------------------------------------------------------------------
-- Business question: Which combination of attributes defines a high-risk
-- churn segment based on observed historical patterns?
-- SQL: JOIN all four tables, filter to the observed high-risk combination,
-- compute its churn rate and customer count.
-- Explanation: Combines the three strongest individual churn drivers identified
-- in EDA (Month-to-month contract, Fiber optic internet, no Tech Support) into
-- a single observed high-risk segment. No causal claim — purely descriptive.
-- Interpretation: see reports/sql_analysis_report.md.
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

-- ---------------------------------------------------------------------------
-- Query 14: High-risk segments ranked (all contract × internet × tech support combos)
-- ---------------------------------------------------------------------------
-- Business question: Rank every contract × internet service × tech support
-- combination by churn rate to prioritize retention targeting.
-- SQL: CTE aggregates per combination; outer query orders by churn rate desc.
-- Explanation: Surface-level segment ranking using only observed historical
-- patterns. Supports prioritizing retention interventions.
-- Interpretation: see reports/sql_analysis_report.md.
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

-- ---------------------------------------------------------------------------
-- Query 15: Customer ranking by monthly charges using window functions
-- ---------------------------------------------------------------------------
-- Business question: Rank all customers by their monthly charges, showing both
-- a dense rank and a row number for tie handling.
-- SQL: window functions RANK() and ROW_NUMBER() over ORDER BY MonthlyCharges DESC.
-- Explanation: Demonstrates window functions for customer-level ranking.
-- Interpretation: see reports/sql_analysis_report.md.
SELECT
    b.customerID,
    b.MonthlyCharges,
    b.Churn,
    RANK() OVER (ORDER BY b.MonthlyCharges DESC) AS monthly_charges_rank,
    ROW_NUMBER() OVER (ORDER BY b.MonthlyCharges DESC) AS monthly_charges_row_number
FROM billing b
ORDER BY b.MonthlyCharges DESC
LIMIT 20;

-- ---------------------------------------------------------------------------
-- Query 16: Customer ranking by tenure within each contract type (window function)
-- ---------------------------------------------------------------------------
-- Business question: Within each contract type, which customers have the
-- longest tenure (most loyal), ranked?
-- SQL: RANK() partitioned by Contract, ordered by tenure DESC.
-- Explanation: Shows how window functions can rank within groups (partitions).
-- Interpretation: see reports/sql_analysis_report.md.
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

-- ---------------------------------------------------------------------------
-- Query 17: Average monthly charges by churn status (subquery)
-- ---------------------------------------------------------------------------
-- Business question: Do churned customers pay higher or lower average monthly
-- charges than retained customers?
-- SQL: subquery computes per-status averages; outer query labels them.
-- Explanation: Connects charges to churn outcome for revenue-risk context.
-- Interpretation: see reports/sql_analysis_report.md.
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

-- ============================================================================
-- End of intermediate analysis
-- ============================================================================
