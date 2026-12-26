# ChurnIQ – Project Instructions

## Overview

ChurnIQ is a customer churn analytics and prediction portfolio project using the IBM Telco Customer Churn dataset. This file documents project structure, coding standards, and workflow conventions.

## Project Structure

```
ChurnIQ/
├── data/raw/           # Original IBM Telco Customer Churn dataset
├── data/processed/     # Cleaned/engineered datasets
├── sql/                # SQL scripts for data preprocessing
├── notebooks/          # Jupyter notebooks for EDA and experimentation
├── src/                # Python source code (preprocessing, modeling, dashboard)
├── models/             # Trained model artifacts (.pkl, .joblib)
├── dashboard/          # Power BI files and DAX calculations
├── reports/            # Analysis reports (PDF/HTML)
├── screenshots/        # Dashboard screenshots and visualizations
├── app/                # Streamlit application
├── tests/              # Unit tests and test data
├── requirements.txt    # Python dependencies
├── .gitignore          # Git ignore rules
└── README.md           # Project overview and methodology
```

## Coding Standards

- Python code follows PEP 8 (use `black` or `ruff` for formatting)
- Docstrings for all public functions (Google style)
- Type hints encouraged for function signatures
- Meaningful variable names; no single-letter variables except in tight loops
- All scripts should be importable and have a `if __name__ == "__main__"` guard

## Data Handling

- Raw data stays in `data/raw/` — never modify original files
- Processed data goes to `data/processed/` as cleaned CSV or feather format
- SQL scripts in `sql/` transform raw data into analysis-ready format
- Never commit model artifacts or processed data unless versioned intentionally

## Workflow Conventions

1. Start exploration in `notebooks/` — Jupyter notebooks for EDA and experimentation
2. Move proven pipelines to `src/` as reusable Python modules
3. Train models and save artifacts to `models/`
4. Document findings in `reports/`
5. Build the Streamlit dashboard in `app/`
6. Test code in `tests/`

## Directory Conventions

- Add `.gitkeep` files to preserve empty directories in Git
- Use consistent naming: `snake_case` for functions/variables, `PascalCase` for classes
- Keep SQL queries in `sql/` focused on data cleaning/feature engineering
- Streamlit app entry point: `app/main.py`

## Available Scripts

- `python -m src.preprocess` — Run data preprocessing pipeline
- `python -m src.train` — Train models and save artifacts
- `streamlit run app/main.py` — Launch the interactive dashboard

## Python 3.15.2 Compatibility

All dependencies in `requirements.txt` are pinned to versions compatible with Python 3.12+. 
Before installing or upgrading any package, verify compatibility with Python 3.15.2.
Some packages may need version updates or may not yet support Python 3.15.2.

## Git Guidelines

- Commit messages follow the Conventional Commits format
- Feature branches: `feature/short-description` or `bug/short-description`
- Run `pytest` in `tests/` before committing
- Code reviews follow the project's code-review skill guidelines

---

*Start by placing the IBM Telco Customer Churn dataset in `data/raw/` and exploring with notebooks in `notebooks/`.*