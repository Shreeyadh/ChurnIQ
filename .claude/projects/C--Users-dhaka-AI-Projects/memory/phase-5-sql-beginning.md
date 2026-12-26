---
name: phase-5-sql-beginning
description: Phase 5 SQL Business Analysis start state and plan
metadata:
  type: project
---

Phase 5: SQL Business Analysis is beginning (per pasted task content id "8b5f"). All EDA Phase 4 deliverables are complete and validated.

EDA reference values (for SQL query result validation):
- Total Customers: 7,043 | Churned: 1,869 | Retained: 5,174 | Churn Rate: 26.54% | Retention Rate: 73.46%
- Monthly Revenue Exposure: $139,130.85 (30.50%) | Total Cumulative: $2,862,926.90
- Contract churn: Month-to-month 42.71%, One year 11.27%, Two year 2.83%
- InternetService churn: DSL 18.96%, Fiber optic 41.89%, No 7.40%
- PaymentMethod churn: Bank transfer (automatic) 16.71%, Credit card (automatic) 15.24%, Electronic check 45.29%, Mailed check 19.11%
- TechSupport: No 41.64% vs Yes 15.17% | OnlineSecurity: No 41.77% vs Yes 14.61%
- Tenure groups: 0-12 months 47.44%, 13-24 months 28.71%, 49-72 months 9.51%

Source data: data/processed/telco_customer_churn_cleaned.csv (21 cols, 7,043 rows, customerID unique PK)
Venv: C:\Users\dhaka\AI-Projects\ChurnIQ\.venv\Scripts\python.exe (Python 3.15.2). pandas/numpy/matplotlib/seaborn OK; sqlalchemy MISSING -> use built-in sqlite3.

Unexpected files found (report to user, do not delete without instruction):
- src/feature_engineering.py + data/processed/telco_customer_churn_featured.csv (feature engineering never part of completed scope; README claims it complete inaccurately)
- inspect_csv.py (debug scratch)
- .claude/scheduled_tasks.lock (stale; PID 14188 not running)

Deliverables:
- sql/01_schema.sql, sql/02_basic_analysis.sql, sql/03_intermediate_analysis.sql, sql/04_advanced_analysis.sql, sql/05_business_views.sql
- src/build_database.py (builds data/processed/churniq.db, imports cleaned data, validates 7,043 records)
- reports/sql_analysis_report.md (25 queries: business question, SQL, explanation, interpretation)
- reports/sql_query_results.csv
- DB validation tests in tests/
- Update README.md
Constraints: no ML models, no Power BI, no git commits. Stop after Phase 5.
Schema plan: customers (demographics PK customerID), subscriptions (FK customerID: PhoneService, MultipleLines, InternetService, Contract, PaperlessBilling), add_on_services (FK customerID: OnlineSecurity, OnlineBackup, DeviceProtection, TechSupport, StreamingTV, StreamingMovies), billing (PK customerID: PaymentMethod, MonthlyCharges, TotalCharges, Churn). Join on customerID.