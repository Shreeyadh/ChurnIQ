# ChurnIQ – Customer Churn Analytics and Prediction

## Project Overview

**ChurnIQ** is a professional portfolio project that builds an end-to-end customer churn analytics and prediction system using the IBM Telco Customer Churn dataset. The project integrates Python, SQL, machine learning, and Power BI/DAX to deliver actionable insights into customer churn behavior.

## Project Objectives

1. **Data Understanding**: Analyze the IBM Telco Customer Churn dataset to understand customer demographics, contract terms, and service usage patterns.
2. **Exploratory Data Analysis (EDA) ✓ Complete**: Investigate key factors influencing churn, including tenure, contract type, internet service, and payment methods.
3. **SQL Business Analysis ✓ Complete**: Build a SQLite database and run 25 business-focused SQL queries covering beginner, intermediate and advanced techniques.
4. **Predictive Modeling**: Train and evaluate machine learning models (logistic regression, random forest, gradient boosting) to predict customer churn.
5. **Model Evaluation**: Assess model performance using precision, recall, F1-score, and ROC-AUC. Identify the most informative features for churn prediction.
6. **Power BI Integration**: Create DAX calculations and Power BI visualizations to embed churn predictions into business reporting.
7. **Streamlit Dashboard**: Deploy an interactive web application for exploring predictions, adjusting features, and visualizing results in real time.

## EDA Progress ✓

**Phase complete — Phase 4 Exploratory Data Analysis.** Analyzed `data/processed/telco_customer_churn_cleaned.csv` (7,043 customers).

**Key findings:**
- Churn rate: **26.5%** (1,869 churned / 7,043 total); Retention rate: **73.5%**
- **Contract**: Month-to-month churn 42.7% vs two-year 2.8% (strongest association)
- **InternetService**: Fiber optic churn 41.9% vs no internet service 7.4%
- **OnlineSecurity**: No = 41.8% churn vs Yes = 14.6%
- **TechSupport**: No = 41.6% churn vs Yes = 15.2%
- **PaymentMethod**: Electronic check 45.3% churn — highest among payment methods
- **Tenure**: 0–12 months churn 47.4% vs 49–72 months 9.5%
- **Revenue exposure**: $139,130.85/month indicative monthly charges from churned customers

**Deliverables:**
- `notebooks/01_exploratory_data_analysis.ipynb` — executed EDA notebook
- `src/eda.py` — reusable EDA pipeline module
- `reports/eda_report.md` — full analysis report with all 11 required sections
- `reports/eda_summary.csv` — key numerical findings
- `reports/figures/` — 10 professional visualisation PNGs

## SQL Business Analysis Progress ✓

**Phase complete — Phase 5 SQL Business Analysis.** Built `data/processed/churniq.db` (SQLite, 7,043 customer records) from `data/processed/telco_customer_churn_cleaned.csv` and executed 25 business-focused SQL queries across beginner, intermediate and advanced levels. All results verified against Phase 4 EDA findings.

**Database:** `data/processed/churniq.db` — 4 normalized tables (customers, subscriptions, add_on_services, billing) with primary keys, foreign keys (ON DELETE CASCADE), CHECK constraints, and indexes.

**25 queries delivered:**
- **Q1–Q8 (Beginner)**: Total customers/churn/retention rate; churn by contract type, payment method, tenure group, gender, senior citizen, partner, dependents
- **Q9–Q17 (Intermediate)**: Churn by internet service; monthly revenue exposure; churn by tech support and online security; high-risk segment (month-to-month + fiber + no tech support); segment ranking; customer ranking by monthly charges (RANK/ROW_NUMBER); tenure ranking within contract; avg monthly charges by churn (subquery)
- **Q18–Q23 (Advanced)**: Tenure group × contract cross-tab; paperless billing × payment method cross-tab; tenure=0 anomaly check; revenue exposure by contract (ranked window); composite risk score 0–3; avg tenure gap churned vs retained
- **Q24–Q25 (Business views)**: Views `v_customer_churn_summary` and `v_churn_by_segment`; tenure group × internet service via view; top churned customers by monthly revenue at risk

**Key results:**
- Churned: 1,869 (26.54%); Retained: 5,174 (73.46%)
- Month-to-month churn: 42.71% vs two-year 2.83%
- High-risk segment churn: 57.52% (1,033 of 1,796 customers)
- Monthly revenue exposure from churned: $139,130.85 (30.50% of total)

**Deliverables:**
- `sql/01_schema.sql` — relational schema DDL with PKs, FKs, CHECK constraints
- `sql/02_basic_analysis.sql` — queries Q1–Q8
- `sql/03_intermediate_analysis.sql` — queries Q9–Q17
- `sql/04_advanced_analysis.sql` — queries Q18–Q23
- `sql/05_business_views.sql` — views + queries Q24–Q25
- `src/build_database.py` — database build + 8 validation checks (all pass)
- `src/execute_sql_queries.py` — executes all 25 queries, writes results to CSV/JSON
- `reports/sql_query_results.csv` — long-format results for all 25 queries
- `reports/sql_query_results.json` — structured results for all 25 queries
- `reports/sql_analysis_report.md` — full analysis report (business question, SQL, explanation, interpretation)
- `tests/test_database.py` — 17 database validation tests (all pass)

## Customer Segmentation & Feature Engineering Progress ✓

**Phase complete — Phase 6 Customer Segmentation and Feature Engineering.** Engineered 15 new candidate features and risk factors from `data/processed/telco_customer_churn_cleaned.csv` and performed rule-based segmentation. All features are rule-based and constructed from pre-churn customer attributes to prevent data leakage.

**Key engineered features:**
- **tenure_group**: Business-defined buckets (0-12, 13-24, 25-48, 49-72 months)
- **monthly_charges_group**: Spend tiers (Low <$50, Medium $50-$90, High >$90)
- **num_subscribed_services**: Count of active services (0-8)
- **automatic_payment** & **long_term_contract**: Binary indicators
- **customer_risk_score**: Rule-based score (0-6) from pre-churn attributes (Month-to-month, Fiber optic, No tech support, No online security, Electronic check, Short tenure)
- **risk_segment**: Mapping of risk score into Low (0-1), Medium (2-3), and High (4-6) segments

**Key segmentation findings:**
- **Overall Churn Rate**: 26.54% | **Total Monthly Charges (Historical Churn)**: $139,130.85 (30.50%)
- **High-Risk Segment**: 53.95% churn rate; 2,567 customers; $197,757.70 in monthly charges associated with this segment
- **High-Value Retained Customers**: 948 customers (retained customers in top 20% of MonthlyCharges)
- **Service Bundling**: Churn drops significantly as the number of subscribed services increases (e.g., 5.29% for 8 services vs 43.75% for 0 services)

**Deliverables:**
- `src/feature_engineering.py` — pipeline to create candidate features and risk scores
- `src/customer_segmentation.py` — pipeline for segmentation and report generation
- `notebooks/02_customer_segmentation.ipynb` — executed segmentation notebook
- `data/processed/customer_segments.csv` — dataset with 36 attributes (21 original + 15 engineered)
- `reports/feature_dictionary.md` — data dictionary for all engineered features
- `reports/customer_segmentation_report.md` — full segmentation report with recommendations
- `reports/figures/segmentation/` — 7 visualization charts
- `tests/test_feature_engineering.py` — 11 validation tests (all pass)
- `tests/test_segmentation.py` — 6 validation tests (all pass)

## Predictive Modeling & Machine Learning Progress ✓

**Phase complete — Phase 7 Machine Learning and Churn Prediction.** Built a robust, leakage-free modeling pipeline comparing 5 classifiers using scikit-learn and XGBoost, with stratified 5-fold cross-validation on the training set.

**Key results:**
- **Best Model:** `LogisticRegression` (Cross-validated Average Precision: **0.6642**, ROC-AUC: **0.8415**, F1-score: **0.6121**), outperforming Dummy (0.2654), Decision Tree (0.3798), Random Forest (0.6082), and XGBoost (0.6281).
- **Leakage Prevention:** All learned transformations (imputation, standard scaling, one-hot encoding) are fitted strictly within cross-validation folds via scikit-learn `Pipeline` and `ColumnTransformer`. `customerID` is excluded; the test set (1,409 rows) remains untouched.
- **Class Weighting & Tuning:** Class weighting (`class_weight="balanced"` and `scale_pos_weight=2.76`) was applied to handle class imbalance (~26.5% churn). Hyperparameter tuning was not performed (fixed a-priori configurations).

**Deliverables:**
- `src/preprocessing.py` — reusable preprocessing pipeline (ColumnTransformer)
- `src/train.py` — model training, evaluation, comparison, and artifact serialization pipeline
- `notebooks/03_model_training.ipynb` — executed model experimentation and validation notebook
- `models/best_model.joblib` — serialized best model pipeline
- `reports/model_comparison.csv` — metrics table for all 5 evaluated models
- `reports/model_training_report.md` — comprehensive training and validation report
- `reports/figures/modeling/` — 6 visualization charts (accuracy, avg precision, F1, precision, recall, ROC-AUC)
- `tests/test_preprocessing.py` — unit tests for preprocessing
- `tests/test_model_training.py` — unit tests for model training and serialization

## Model Evaluation, Explainability and Business Recommendations Progress ✓

**Phase complete — Phase 8 Model Evaluation, Explainability and Business Recommendations.** Tuned the LogisticRegression model, selected an optimal classification threshold (0.600) via out-of-fold training predictions, and evaluated the final frozen model on the held-out test set. Explored feature associations (coefficients) and validated performance across risk segments.

**Key results (Test Set):**
- **Accuracy**: 77.64%
- **Precision**: 56.21%
- **Recall**: 71.39%
- **F1-Score**: 62.90%
- **Average Precision**: 0.6356
- **Best Threshold**: 0.6000

**Deliverables:**
- `src/evaluate.py` — Phase 8 evaluation pipeline
- `src/explainability.py` — Phase 8 explainability and segment-wise analysis
- `notebooks/04_model_evaluation.ipynb` — Phase 8 evaluation notebook
- `models/final_model.joblib` — serialized final frozen pipeline
- `models/model_metadata.json` — frozen metadata and configuration
- `reports/test_metrics.csv` — test performance at thresholds 0.5 and 0.6
- `reports/classification_report.json` — classification report for selected threshold
- `reports/feature_importance.csv` — LR coefficients mapped to transformed features
- `reports/segment_performance.csv` — performance by risk segment
- `reports/explainability_limitations.md` — limitations and caveats
- `reports/model_evaluation_report.md` — evaluation findings
- `reports/model_explainability_report.md` — explainability insights
- `reports/retention_strategy.md` — business recommendations
- `tests/test_evaluation.py` — Phase 8 unit tests (evaluation)
- `tests/test_explainability.py` — Phase 8 unit tests (explainability)

## Methodology

1. **Data Loading**: Use Python `pandas` to load the IBM Telco Churn CSV dataset.
2. **SQL preprocessing & business analysis**: Write SQL scripts in the `sql/` directory to define schema, transform data, and run business-focused churn analysis queries.
3. **EDA & Visualization**: Python `matplotlib`, `seaborn`, and `plotly` for exploratory analysis and charts.
4. **Preprocessing**: Handle missing values, encode categorical variables (one-hot, label encoding), scale numerical features, and split into train/test sets. All transforms live inside scikit-learn `Pipeline`/`ColumnTransformer` so they are fitted only within training and cross-validation folds.
5. **Model Training**: Multiple classifiers (`Dummy`, Logistic Regression, Decision Tree, Random Forest, XGBoost) compared with stratified 5-fold cross-validation on the training set; Average Precision is the primary selection metric.
6. **Model Evaluation**: Precision, recall, F1-score, ROC-AUC and Average Precision, with feature importance/coefficient analysis to understand churn drivers.
7. **Hyperparameter tuning**: Not yet performed. Phase 7 used fixed a-priori configurations; a tuning stage (e.g. `GridSearchCV`) remains a candidate future step.
8. **Power BI/DAX**: Model churn probability calculations and KPI metrics using DAX expressions.
9. **Streamlit App**: Interactive dashboard in `app/` where users can input customer features and receive churn predictions.
10. **Reporting**: Generate PDF/HTML reports in `reports/` summarizing findings, model performance, and business implications.

## Repository Structure

```
ChurnIQ/
├── data/
│   ├── raw/            # Original IBM Telco Customer Churn dataset
│   └── processed/      # Cleaned/engineered datasets
├── sql/
│   └── *.sql           # SQL scripts for data preprocessing
├── notebooks/
│   └── *.ipynb         # Jupyter notebooks for EDA and experimentation
├── src/
│   └── *.py            # Source code for preprocessing, modeling, dashboard
├── models/
│   └── *.pkl / *.joblib  # Trained model artifacts
├── dashboard/
│   └── powerbi/        # Power BI .pbix files and DAX calculations
├── reports/
│   └── *.md / *.pdf    # Analysis reports
├── screenshots/
│   └── *.png / *.jpg   # Dashboard screenshots and visualizations
├── app/
│   └── streamlit/      # Streamlit application files
├── tests/
│   └── *.py            # Unit tests and test data
├── requirements.txt    # Python dependencies
├── .gitignore          # Git ignore rules
└── README.md           # This file
```

## Planned Dependencies

See `requirements.txt` for the full list of Python packages.

## Getting Started

1. Clone the repository and navigate to the project directory.
2. Create a virtual environment: `python -m venv .venv`
3. Activate the virtual environment.
4. Install dependencies: `pip install -r requirements.txt`
5. Place the IBM Telco Customer Churn dataset in `data/raw/`.
6. Begin exploring with Jupyter notebooks in `notebooks/` or the Streamlit app in `app/`.

---

*ChurnIQ – Transforming customer churn data into predictive intelligence.*