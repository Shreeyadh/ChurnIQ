-- ============================================================================
-- ChurnIQ — Phase 5: SQL Business Analysis
-- sql/05_business_views.sql — Business views + advanced queries (24–25)
--
-- Creates reusable documented views over the normalized schema, then runs two
-- final analytical queries against them.
-- Techniques: CREATE VIEW, JOINs across all four tables, CASE WHEN, window
-- functions.
-- Validated against Phase 4 EDA findings.
-- ============================================================================

-- ---------------------------------------------------------------------------
-- View: v_customer_churn_summary
-- ---------------------------------------------------------------------------
-- A denormalized analytical view joining all four tables into one
-- customer-level row with churn outcome, demographics, subscription, add-on
-- service and billing attributes. Reused by downstream queries so joins are
-- written once and maintained in one place.
-- Columns:
--   customerID, Churn, tenure, tenure_group, gender, SeniorCitizen, Partner,
--   Dependents, PhoneService, MultipleLines, InternetService, Contract,
--   PaperlessBilling, PaymentMethod, MonthlyCharges, TotalCharges,
--   OnlineSecurity, OnlineBackup, DeviceProtection, TechSupport,
--   StreamingTV, StreamingMovies
-- ---------------------------------------------------------------------------
CREATE VIEW v_customer_churn_summary AS
WITH tenure_grouped AS (
    SELECT
        customerID,
        tenure,
        CASE
            WHEN tenure BETWEEN 0 AND 12 THEN '0-12 months'
            WHEN tenure BETWEEN 13 AND 24 THEN '13-24 months'
            WHEN tenure BETWEEN 25 AND 48 THEN '25-48 months'
            ELSE '49-72 months'
        END AS tenure_group
    FROM customers
)
SELECT
    c.customerID,
    b.Churn,
    c.tenure,
    tg.tenure_group,
    c.gender,
    c.SeniorCitizen,
    c.Partner,
    c.Dependents,
    s.PhoneService,
    s.MultipleLines,
    s.InternetService,
    s.Contract,
    s.PaperlessBilling,
    b.PaymentMethod,
    b.MonthlyCharges,
    b.TotalCharges,
    a.OnlineSecurity,
    a.OnlineBackup,
    a.DeviceProtection,
    a.TechSupport,
    a.StreamingTV,
    a.StreamingMovies
FROM customers c
JOIN tenure_grouped tg ON c.customerID = tg.customerID
JOIN subscriptions s ON c.customerID = s.customerID
JOIN add_on_services a ON c.customerID = a.customerID
JOIN billing b ON c.customerID = b.customerID;

-- ---------------------------------------------------------------------------
-- View: v_churn_by_segment
-- ---------------------------------------------------------------------------
-- Pre-aggregated churn rate by contract × internet service × tech support.
-- Used for segment prioritization and by query 25.
-- ---------------------------------------------------------------------------
CREATE VIEW v_churn_by_segment AS
SELECT
    Contract,
    InternetService,
    TechSupport,
    COUNT(*) AS total_customers,
    SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) AS churned_customers,
    ROUND(
        100.0 * SUM(CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2
    ) AS churn_rate_pct
FROM v_customer_churn_summary
GROUP BY Contract, InternetService, TechSupport;

-- ============================================================================
-- Query 24: Churn by tenure group × internet service (using the summary view)
-- ---------------------------------------------------------------------------
-- Business question: Within each tenure group, how does internet service type
-- affect churn? Helps target service-quality improvements by customer lifecycle
-- stage.
-- SQL: groups v_customer_churn_summary by tenure_group × InternetService.
-- Explanation: Two-dimensional cross-tabulation built on the reusable view
-- rather than re-joining base tables.
-- Interpretation: see reports/sql_analysis_report.md.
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

-- ============================================================================
-- Query 25: Top churned customers by monthly charges (revenue at risk, ranked)
-- ---------------------------------------------------------------------------
-- Business question: Which churned customers represent the largest monthly
-- recurring revenue at risk, ranked? Prioritizes win-back outreach by value.
-- SQL: window function RANK() over MonthlyCharges DESC, filtered to Churn =
-- 'Yes', from the summary view.
-- Explanation: Combines revenue exposure with customer-level ranking for
-- actionable win-back prioritization. Indicative revenue at risk, not confirmed
-- loss.
-- Interpretation: see reports/sql_analysis_report.md.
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

-- ============================================================================
-- End of business views
-- ============================================================================
