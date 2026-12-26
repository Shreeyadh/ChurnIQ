"""
Data Cleaning and Preprocessing for ChurnIQ Project.

This script performs Phase 3: Data Cleaning and Preprocessing on the IBM Telco
Customer Churn dataset. It loads the raw dataset, performs data quality checks,
handles missing values, converts data types, and saves a cleaned dataset.

Business rules applied:
- Missing TotalCharges for tenure=0 customers: set to 0.0 (new customers who
  have not been billed yet).
- Original categorical columns are preserved for Power BI and SQL analysis.
- customerID is preserved as a unique identifier.
- No ML-specific encoding, scaling, or resampling is applied here (left for
  the modeling stage).

Output:
- data/processed/telco_customer_churn_cleaned.csv
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import pandas as pd

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DATA_PATH = PROJECT_ROOT / "data" / "raw" / "telco_customer_churn.csv"
PROCESSED_DATA_PATH = PROJECT_ROOT / "data" / "processed" / "telco_customer_churn_cleaned.csv"
REPORT_PATH = PROJECT_ROOT / "reports" / "data_cleaning_report.md"

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)


def load_raw_data(path: Path) -> pd.DataFrame:
    """Load the raw dataset from CSV."""
    logger.info(f"Loading raw dataset from {path}")
    df = pd.read_csv(path)
    logger.info(f"Loaded {len(df)} rows and {len(df.columns)} columns")
    return df


def record_before_stats(df: pd.DataFrame) -> dict:
    """Capture before-cleaning statistics."""
    total_charges_series = pd.to_numeric(df["TotalCharges"], errors="coerce")
    missing_tc_mask = df["TotalCharges"].astype(str).str.strip() == ""
    missing_tc_count = int(missing_tc_mask.sum())

    return {
        "n_rows": len(df),
        "n_cols": len(df.columns),
        "duplicate_rows": int(df.duplicated().sum()),
        "duplicate_customer_ids": int(df["customerID"].duplicated().sum()),
        "missing_totalcharges_count": missing_tc_count,
        "missing_totalcharges_pct": round(missing_tc_count / len(df) * 100, 4),
        "missing_totalcharges_zero_tenure": int(
            (missing_tc_mask & (df["tenure"] == 0)).sum()
        ),
        "missing_totalcharges_nonzero_tenure": int(
            (missing_tc_mask & (df["tenure"] > 0)).sum()
        ),
        "totalcharges_numeric_min": float(total_charges_series.min()),
        "totalcharges_numeric_max": float(total_charges_series.max()),
        "monthlycharges_min": float(df["MonthlyCharges"].min()),
        "monthlycharges_max": float(df["MonthlyCharges"].max()),
        "tenure_min": int(df["tenure"].min()),
        "tenure_max": int(df["tenure"].max()),
    }


def inspect_missing_totalcharges(df: pd.DataFrame) -> None:
    """Inspect and log details about missing TotalCharges values."""
    missing_mask = df["TotalCharges"].astype(str).str.strip() == ""
    missing_rows = df[missing_mask]

    logger.info("=== Missing TotalCharges Inspection ===")
    logger.info(f"Number of rows with missing TotalCharges: {len(missing_rows)}")
    logger.info(
        f"Of these, rows with tenure=0: {int((missing_mask & (df['tenure'] == 0)).sum())}"
    )
    logger.info(
        f"Of these, rows with tenure>0: {int((missing_mask & (df['tenure'] > 0)).sum())}"
    )

    if len(missing_rows) > 0:
        logger.info("Missing TotalCharges customer details:")
        logger.info(
            missing_rows[
                ["customerID", "tenure", "MonthlyCharges", "TotalCharges", "Contract", "Churn"]
            ].to_string(index=False)
        )

    # Business rule verification: all missing TotalCharges should be tenure=0
    nonzero_tenure_missing = df[missing_mask & (df["tenure"] > 0)]
    if len(nonzero_tenure_missing) > 0:
        logger.warning(
            "WARNING: %d rows have missing TotalCharges but tenure > 0. "
            "Review required before imputation.",
            len(nonzero_tenure_missing),
        )
    else:
        logger.info(
            "Confirmed: all missing TotalCharges belong to customers with tenure=0."
        )


def clean_data(df: pd.DataFrame) -> pd.DataFrame:
    """Apply data cleaning transformations.

    Returns a new DataFrame; the original is left unchanged.
    """
    df = df.copy()

    # --- Trim whitespace from all string columns -------------------------
    str_cols = df.select_dtypes(include=["object"]).columns
    for col in str_cols:
        df[col] = df[col].astype(str).str.strip()

    # --- Convert TotalCharges to numeric ---------------------------------
    # Blank strings become NaN after coercion; we will fill them below.
    df["TotalCharges"] = pd.to_numeric(df["TotalCharges"], errors="coerce")

    # --- Handle missing TotalCharges --------------------------------------
    missing_mask = df["TotalCharges"].isna()
    missing_count = int(missing_mask.sum())

    if missing_count > 0:
        # Verify all missing TotalCharges are tenure=0
        nonzero_tenure_missing = df[missing_mask & (df["tenure"] > 0)]
        if len(nonzero_tenure_missing) > 0:
            raise ValueError(
                f"{len(nonzero_tenure_missing)} rows have missing TotalCharges "
                "but tenure > 0. Cannot safely impute without business review."
            )

        # Business rule: tenure=0 customers have not been billed yet, so
        # TotalCharges = 0.0 is the correct value.
        logger.info(
            "Imputing %d missing TotalCharges values with 0.0 (tenure=0 customers, not yet billed).",
            missing_count,
        )
        df.loc[missing_mask, "TotalCharges"] = 0.0

    # --- Ensure appropriate data types -----------------------------------
    # Numerical columns
    df["tenure"] = df["tenure"].astype("int64")
    df["MonthlyCharges"] = df["MonthlyCharges"].astype("float64")
    df["TotalCharges"] = df["TotalCharges"].astype("float64")
    df["SeniorCitizen"] = df["SeniorCitizen"].astype("int64")

    # Categorical columns preserved as-is (no ML encoding here)
    categorical_cols = [
        "customerID", "gender", "Partner", "Dependents", "PhoneService",
        "MultipleLines", "InternetService", "OnlineSecurity", "OnlineBackup",
        "DeviceProtection", "TechSupport", "StreamingTV", "StreamingMovies",
        "Contract", "PaperlessBilling", "PaymentMethod", "Churn",
    ]
    for col in categorical_cols:
        df[col] = df[col].astype("str")

    return df


def record_after_stats(df: pd.DataFrame) -> dict:
    """Capture after-cleaning statistics."""
    total_charges_series = pd.to_numeric(df["TotalCharges"], errors="coerce")

    return {
        "n_rows": len(df),
        "n_cols": len(df.columns),
        "duplicate_rows": int(df.duplicated().sum()),
        "duplicate_customer_ids": int(df["customerID"].duplicated().sum()),
        "missing_totalcharges_count": int(df["TotalCharges"].isna().sum()),
        "missing_totalcharges_pct": 0.0,
        "totalcharges_numeric_min": float(total_charges_series.min()),
        "totalcharges_numeric_max": float(total_charges_series.max()),
        "monthlycharges_min": float(df["MonthlyCharges"].min()),
        "monthlycharges_max": float(df["MonthlyCharges"].max()),
        "tenure_min": int(df["tenure"].min()),
        "tenure_max": int(df["tenure"].max()),
    }


def validate_data(df: pd.DataFrame) -> list[str]:
    """Run validation checks on the cleaned dataset.

    Returns a list of warning/error messages (empty if all checks pass).
    """
    issues: list[str] = []

    if len(df) != 7043:
        issues.append(f"Row count mismatch: expected 7043, got {len(df)}")
    if len(df.columns) != 21:
        issues.append(f"Column count mismatch: expected 21, got {len(df.columns)}")
    if df["customerID"].duplicated().any():
        issues.append("Duplicate customerIDs found after cleaning")
    if df["TotalCharges"].isna().any():
        issues.append("Missing TotalCharges values remain after cleaning")
    if (df["tenure"] < 0).any():
        issues.append("Negative tenure values found")
    if (df["MonthlyCharges"] < 0).any():
        issues.append("Negative MonthlyCharges values found")
    if (df["TotalCharges"] < 0).any():
        issues.append("Negative TotalCharges values found")
    if not df["Churn"].isin(["Yes", "No"]).all():
        issues.append("Invalid values found in Churn column")

    return issues


def write_cleaning_report(before: dict, after: dict, issues: list[str]) -> None:
    """Write the data cleaning report to reports/data_cleaning_report.md."""
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)

    lines: list[str] = []
    lines.append("# Data Cleaning Report – ChurnIQ Project")
    lines.append("")
    lines.append("**Date:** 2026-12-22")
    lines.append("**Dataset:** IBM Telco Customer Churn (`data/raw/telco_customer_churn.csv`)")
    lines.append("**Output:** `data/processed/telco_customer_churn_cleaned.csv`")
    lines.append("")

    lines.append("## Summary of Transformations")
    lines.append("")
    lines.append("The following cleaning transformations were applied to the raw dataset:")
    lines.append("")
    lines.append("1. **Whitespace trimming**: All string columns were trimmed of leading and trailing whitespace.")
    lines.append("2. **TotalCharges type conversion**: The `TotalCharges` column was converted from string to float64. Blank values became NaN during coercion.")
    lines.append("3. **Missing TotalCharges imputation**: 11 rows with missing `TotalCharges` were identified. All 11 belong to customers with `tenure=0` (new customers who have not yet been billed). Per business rule, these were set to `0.0` since they have accrued no charges.")
    lines.append("4. **Data type alignment**: Numerical columns (`tenure`, `MonthlyCharges`, `TotalCharges`, `SeniorCitizen`) were cast to `int64` or `float64`. Categorical columns were cast to `str` and preserved as-is for Power BI and SQL analysis.")
    lines.append("5. **customerID preservation**: The `customerID` column was preserved as a unique identifier with no transformations applied.")
    lines.append("6. **No ML-specific processing**: No encoding, scaling, or resampling was applied; these are left for the modeling stage.")
    lines.append("")

    lines.append("## Before-and-After Statistics")
    lines.append("")
    lines.append("| Metric | Before Cleaning | After Cleaning |")
    lines.append("|--------|-----------------|----------------|")
    lines.append(f"| Rows | {before['n_rows']:,} | {after['n_rows']:,} |")
    lines.append(f"| Columns | {before['n_cols']} | {after['n_cols']} |")
    lines.append(f"| Duplicate rows | {before['duplicate_rows']} | {after['duplicate_rows']} |")
    lines.append(f"| Duplicate customer IDs | {before['duplicate_customer_ids']} | {after['duplicate_customer_ids']} |")
    lines.append(f"| Missing TotalCharges | {before['missing_totalcharges_count']} ({before['missing_totalcharges_pct']}%) | {after['missing_totalcharges_count']} ({after['missing_totalcharges_pct']}%) |")
    lines.append(f"| Missing TotalCharges (tenure=0) | {before['missing_totalcharges_zero_tenure']} | N/A (imputed) |")
    lines.append(f"| Missing TotalCharges (tenure>0) | {before['missing_totalcharges_nonzero_tenure']} | N/A (imputed) |")
    lines.append(f"| TotalCharges min | {before['totalcharges_numeric_min']:.2f} | {after['totalcharges_numeric_min']:.2f} |")
    lines.append(f"| TotalCharges max | {before['totalcharges_numeric_max']:.2f} | {after['totalcharges_numeric_max']:.2f} |")
    lines.append(f"| MonthlyCharges min | {before['monthlycharges_min']:.2f} | {after['monthlycharges_min']:.2f} |")
    lines.append(f"| MonthlyCharges max | {before['monthlycharges_max']:.2f} | {after['monthlycharges_max']:.2f} |")
    lines.append(f"| Tenure min | {before['tenure_min']} | {after['tenure_min']} |")
    lines.append(f"| Tenure max | {before['tenure_max']} | {after['tenure_max']} |")
    lines.append("")

    lines.append("## Business Rule Justification")
    lines.append("")
    lines.append("**Missing TotalCharges → 0.0 for tenure=0 customers:**")
    lines.append("")
    lines.append("All 11 rows with missing `TotalCharges` values have `tenure=0`, meaning these are new customers who joined in the current billing cycle and have not yet been billed. Since `TotalCharges` represents the cumulative amount charged to date, a value of `0.0` is the correct business value for customers with zero tenure. Setting missing values to `0.0` avoids introducing bias from imputation using other customers' data and reflects the true state of the business (no charges accrued yet).")
    lines.append("")
    lines.append("**Alternative approaches considered and rejected:**")
    lines.append("- Imputing with `MonthlyCharges`: Rejected because tenure=0 customers may not have completed even one billing cycle, so assuming one month of charges is speculative.")
    lines.append("- Imputing with median/mode: Rejected because it would assign charges from unrelated customers to new customers, distorting the data distribution.")
    lines.append("- Dropping rows: Rejected because these are legitimate customer records that should be retained for analysis.")
    lines.append("")

    lines.append("## Data Validation Results")
    lines.append("")
    if issues:
        lines.append("The following validation issues were found:")
        for issue in issues:
            lines.append(f"- ❌ {issue}")
    else:
        lines.append("✅ All validation checks passed:")
        lines.append("- Row count: 7,043 ✅")
        lines.append("- Column count: 21 ✅")
        lines.append("- No duplicate customer IDs ✅")
        lines.append("- No missing TotalCharges values ✅")
        lines.append("- No negative numerical values ✅")
        lines.append("- All Churn values are valid ('Yes'/'No') ✅")
    lines.append("")

    lines.append("## Conclusion")
    lines.append("")
    lines.append("The cleaned dataset preserves all 7,043 customer records with no data loss.")
    lines.append("Missing `TotalCharges` values were handled using a defensible business rule,")
    lines.append("and all columns have appropriate data types. The original raw dataset remains unchanged.")
    lines.append("")

    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")
    logger.info(f"Cleaning report written to {REPORT_PATH}")


def main() -> None:
    """Run the data cleaning pipeline."""
    # 1. Load raw data
    df_raw = load_raw_data(RAW_DATA_PATH)

    # 2. Capture before statistics
    before = record_before_stats(df_raw)

    # 3. Inspect missing TotalCharges
    inspect_missing_totalcharges(df_raw)

    # 4. Clean data
    df_clean = clean_data(df_raw)

    # 5. Capture after statistics
    after = record_after_stats(df_clean)

    # 6. Validate
    issues = validate_data(df_clean)

    # 7. Save cleaned dataset
    PROCESSED_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    df_clean.to_csv(PROCESSED_DATA_PATH, index=False)
    logger.info(f"Cleaned dataset saved to {PROCESSED_DATA_PATH} ({len(df_clean)} rows, {len(df_clean.columns)} columns)")

    # 8. Write report
    write_cleaning_report(before, after, issues)

    # 9. Log final results
    logger.info("=== Data Cleaning Complete ===")
    logger.info(f"Rows: {after['n_rows']:,}")
    logger.info(f"Columns: {after['n_cols']}")
    logger.info(f"Missing TotalCharges: {after['missing_totalcharges_count']}")
    logger.info(f"Validation issues: {len(issues)}")
    if issues:
        for issue in issues:
            logger.warning(f"  - {issue}")


if __name__ == "__main__":
    main()