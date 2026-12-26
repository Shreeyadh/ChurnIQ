-- ============================================================================
-- ChurnIQ — Phase 5: SQL Business Analysis
-- Schema definition: sql/01_schema.sql
--
-- Relational schema for the IBM Telco Customer Churn dataset (7,043 customers).
--
-- Tables:
--   customers        — customer demographics & account identity (PK: customerID)
--   subscriptions    — phone / contract / billing preferences (FK: customerID)
--   add_on_services  — value-added service subscriptions (FK: customerID)
--   billing          — charges and churn outcome (PK: customerID)
--
-- All customer-level tables share customerID as the join key. customerID is the
-- primary key of customers and a foreign key in the other three tables. A
-- CHECK constraint on billing.Churn restricts values to 'Yes'/'No'.
-- ============================================================================

PRAGMA foreign_keys = ON;

-- ---------------------------------------------------------------------------
-- Drop tables if they exist (idempotent re-runs)
-- ---------------------------------------------------------------------------
DROP TABLE IF EXISTS billing;
DROP TABLE IF EXISTS add_on_services;
DROP TABLE IF EXISTS subscriptions;
DROP TABLE IF EXISTS customers;

-- ---------------------------------------------------------------------------
-- customers — demographics and account identity
-- ---------------------------------------------------------------------------
CREATE TABLE customers (
    customerID   TEXT NOT NULL PRIMARY KEY,
    gender       TEXT NOT NULL CHECK (gender IN ('Male', 'Female')),
    SeniorCitizen INTEGER NOT NULL CHECK (SeniorCitizen IN (0, 1)),
    Partner      TEXT NOT NULL CHECK (Partner IN ('Yes', 'No')),
    Dependents   TEXT NOT NULL CHECK (Dependents IN ('Yes', 'No')),
    tenure       INTEGER NOT NULL CHECK (tenure >= 0 AND tenure <= 72)
);

-- ---------------------------------------------------------------------------
-- subscriptions — phone service, contract type, paperless billing
-- ---------------------------------------------------------------------------
CREATE TABLE subscriptions (
    customerID     TEXT NOT NULL PRIMARY KEY,
    PhoneService   TEXT NOT NULL CHECK (PhoneService IN ('Yes', 'No')),
    MultipleLines  TEXT NOT NULL CHECK (MultipleLines IN ('Yes', 'No', 'No phone service')),
    InternetService TEXT NOT NULL CHECK (InternetService IN ('DSL', 'Fiber optic', 'No')),
    Contract       TEXT NOT NULL CHECK (Contract IN ('Month-to-month', 'One year', 'Two year')),
    PaperlessBilling TEXT NOT NULL CHECK (PaperlessBilling IN ('Yes', 'No')),
    FOREIGN KEY (customerID) REFERENCES customers(customerID) ON DELETE CASCADE
);

-- ---------------------------------------------------------------------------
-- add_on_services — value-added services ("No internet service" category
-- appears where InternetService = 'No')
-- ---------------------------------------------------------------------------
CREATE TABLE add_on_services (
    customerID       TEXT NOT NULL PRIMARY KEY,
    OnlineSecurity   TEXT NOT NULL CHECK (OnlineSecurity IN ('Yes', 'No', 'No internet service')),
    OnlineBackup     TEXT NOT NULL CHECK (OnlineBackup IN ('Yes', 'No', 'No internet service')),
    DeviceProtection TEXT NOT NULL CHECK (DeviceProtection IN ('Yes', 'No', 'No internet service')),
    TechSupport      TEXT NOT NULL CHECK (TechSupport IN ('Yes', 'No', 'No internet service')),
    StreamingTV      TEXT NOT NULL CHECK (StreamingTV IN ('Yes', 'No', 'No internet service')),
    StreamingMovies  TEXT NOT NULL CHECK (StreamingMovies IN ('Yes', 'No', 'No internet service')),
    FOREIGN KEY (customerID) REFERENCES customers(customerID) ON DELETE CASCADE
);

-- ---------------------------------------------------------------------------
-- billing — payment method, charges, and churn outcome
-- ---------------------------------------------------------------------------
CREATE TABLE billing (
    customerID     TEXT NOT NULL PRIMARY KEY,
    PaymentMethod  TEXT NOT NULL CHECK (PaymentMethod IN (
        'Electronic check',
        'Mailed check',
        'Bank transfer (automatic)',
        'Credit card (automatic)'
    )),
    MonthlyCharges REAL NOT NULL CHECK (MonthlyCharges >= 0),
    TotalCharges   REAL NOT NULL CHECK (TotalCharges >= 0),
    Churn          TEXT NOT NULL CHECK (Churn IN ('Yes', 'No')),
    FOREIGN KEY (customerID) REFERENCES customers(customerID) ON DELETE CASCADE
);

-- ---------------------------------------------------------------------------
-- Indexes to support the analytical queries in 02–04
-- ---------------------------------------------------------------------------
CREATE INDEX idx_billing_churn ON billing(Churn);
CREATE INDEX idx_subscriptions_contract ON subscriptions(Contract);
CREATE INDEX idx_subscriptions_internet ON subscriptions(InternetService);
CREATE INDEX idx_billing_payment ON billing(PaymentMethod);
CREATE INDEX idx_customers_tenure ON customers(tenure);

-- ============================================================================
-- End of schema
-- ============================================================================
