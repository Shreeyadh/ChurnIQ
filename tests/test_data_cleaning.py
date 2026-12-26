"""
Automated data validation tests for ChurnIQ data cleaning.

These tests verify that the data cleaning pipeline produces a valid,
well-formed cleaned dataset. They run independently of the modeling stage
and do not perform ML-specific encoding, scaling, or resampling.
"""

from __future__ import annotations

import pandas as pd
import pytest
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEANED_DATA_PATH = PROJECT_ROOT / "data" / "processed" / "telco_customer_churn_cleaned.csv"
RAW_DATA_PATH = PROJECT_ROOT / "data" / "raw" / "telco_customer_churn.csv"


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------
@pytest.fixture(scope="module")
def cleaned_df() -> pd.DataFrame:
    """Load the cleaned dataset once per test module."""
    if not CLEANED_DATA_PATH.exists():
        pytest.skip(f"Cleaned dataset not found at {CLEANED_DATA_PATH}")
    return pd.read_csv(CLEANED_DATA_PATH)


@pytest.fixture(scope="module")
def raw_df() -> pd.DataFrame:
    """Load the raw dataset once per test module."""
    return pd.read_csv(RAW_DATA_PATH)


# ---------------------------------------------------------------------------
# Tests: Row and column counts
# ---------------------------------------------------------------------------
def test_row_count_matches_expected(cleaned_df: pd.DataFrame) -> None:
    """The cleaned dataset must contain exactly 7,043 rows."""
    assert len(cleaned_df) == 7043, f"Expected 7043 rows, got {len(cleaned_df)}"


def test_column_count_matches_expected(cleaned_df: pd.DataFrame) -> None:
    """The cleaned dataset must contain exactly 21 columns."""
    assert len(cleaned_df.columns) == 21, f"Expected 21 columns, got {len(cleaned_df.columns)}"


def test_all_original_columns_preserved(cleaned_df: pd.DataFrame, raw_df: pd.DataFrame) -> None:
    """No original column should be dropped during cleaning."""
    missing_cols = set(raw_df.columns) - set(cleaned_df.columns)
    assert missing_cols == set(), f"Columns dropped during cleaning: {missing_cols}"


# ---------------------------------------------------------------------------
# Tests: No duplicates
# ---------------------------------------------------------------------------
def test_no_duplicate_rows(cleaned_df: pd.DataFrame) -> None:
    """No exact duplicate rows should exist."""
    assert cleaned_df.duplicated().sum() == 0, "Duplicate rows found in cleaned dataset"


def test_no_duplicate_customer_ids(cleaned_df: pd.DataFrame) -> None:
    """customerID must remain a unique identifier."""
    assert cleaned_df["customerID"].duplicated().sum() == 0, "Duplicate customerIDs found"


# ---------------------------------------------------------------------------
# Tests: Missing values
# ---------------------------------------------------------------------------
def test_no_missing_totalcharges(cleaned_df: pd.DataFrame) -> None:
    """No missing values should remain in TotalCharges after cleaning."""
    assert cleaned_df["TotalCharges"].isna().sum() == 0, "Missing TotalCharges values remain"


def test_no_missing_values_in_critical_columns(cleaned_df: pd.DataFrame) -> None:
    """Critical columns (customerID, Churn, tenure, MonthlyCharges) must have no missing values."""
    critical_cols = ["customerID", "Churn", "tenure", "MonthlyCharges", "TotalCharges"]
    for col in critical_cols:
        assert cleaned_df[col].isna().sum() == 0, f"Missing values found in {col}"


# ---------------------------------------------------------------------------
# Tests: Data types
# ---------------------------------------------------------------------------
def test_numerical_column_dtypes(cleaned_df: pd.DataFrame) -> None:
    """Numerical columns must have appropriate numeric dtypes."""
    assert pd.api.types.is_integer_dtype(cleaned_df["tenure"]), "tenure should be integer type"
    assert pd.api.types.is_float_dtype(cleaned_df["MonthlyCharges"]), "MonthlyCharges should be float type"
    assert pd.api.types.is_float_dtype(cleaned_df["TotalCharges"]), "TotalCharges should be float type"
    assert pd.api.types.is_integer_dtype(cleaned_df["SeniorCitizen"]), "SeniorCitizen should be integer type"


def test_categorical_columns_preserved_as_strings(cleaned_df: pd.DataFrame) -> None:
    """Categorical columns should be preserved as strings (no ML encoding)."""
    categorical_cols = [
        "gender", "Partner", "Dependents", "PhoneService", "MultipleLines",
        "InternetService", "OnlineSecurity", "OnlineBackup", "DeviceProtection",
        "TechSupport", "StreamingTV", "StreamingMovies", "Contract",
        "PaperlessBilling", "PaymentMethod", "Churn",
    ]
    for col in categorical_cols:
        assert pd.api.types.is_string_dtype(cleaned_df[col]) or pd.api.types.is_object_dtype(cleaned_df[col]), \
            f"{col} should be preserved as string/object type"


# ---------------------------------------------------------------------------
# Tests: Value ranges
# ---------------------------------------------------------------------------
def test_tenure_range(cleaned_df: pd.DataFrame) -> None:
    """tenure must be between 0 and 72 (inclusive)."""
    assert cleaned_df["tenure"].min() >= 0, "Negative tenure values found"
    assert cleaned_df["tenure"].max() <= 72, f"Unexpected tenure max: {cleaned_df['tenure'].max()}"


def test_monthlycharges_range(cleaned_df: pd.DataFrame) -> None:
    """MonthlyCharges must be non-negative."""
    assert cleaned_df["MonthlyCharges"].min() >= 0, "Negative MonthlyCharges found"


def test_totalcharges_range(cleaned_df: pd.DataFrame) -> None:
    """TotalCharges must be non-negative."""
    assert cleaned_df["TotalCharges"].min() >= 0, "Negative TotalCharges found"


# ---------------------------------------------------------------------------
# Tests: Categorical values
# ---------------------------------------------------------------------------
def test_churn_values_valid(cleaned_df: pd.DataFrame) -> None:
    """Churn column must contain only 'Yes' or 'No'."""
    valid = cleaned_df["Churn"].isin(["Yes", "No"]).all()
    assert valid, f"Invalid Churn values found: {cleaned_df.loc[~cleaned_df['Churn'].isin(['Yes', 'No']), 'Churn'].unique()}"


def test_contract_values_valid(cleaned_df: pd.DataFrame) -> None:
    """Contract column must contain only expected values."""
    expected = {"Month-to-month", "One year", "Two year"}
    actual = set(cleaned_df["Contract"].unique())
    assert actual == expected, f"Unexpected Contract values: {actual - expected}"


def test_payment_method_values_valid(cleaned_df: pd.DataFrame) -> None:
    """PaymentMethod column must contain only expected values."""
    expected = {"Bank transfer (automatic)", "Credit card (automatic)", "Electronic check", "Mailed check"}
    actual = set(cleaned_df["PaymentMethod"].unique())
    assert actual == expected, f"Unexpected PaymentMethod values: {actual - expected}"


def test_gender_values_valid(cleaned_df: pd.DataFrame) -> None:
    """gender column must contain only 'Male' or 'Female'."""
    expected = {"Male", "Female"}
    actual = set(cleaned_df["gender"].unique())
    assert actual == expected, f"Unexpected gender values: {actual - expected}"


def test_internet_service_values_valid(cleaned_df: pd.DataFrame) -> None:
    """InternetService column must contain only expected values."""
    expected = {"DSL", "Fiber optic", "No"}
    actual = set(cleaned_df["InternetService"].unique())
    assert actual == expected, f"Unexpected InternetService values: {actual - expected}"


# ---------------------------------------------------------------------------
# Tests: Business rule – TotalCharges for tenure=0 customers
# ---------------------------------------------------------------------------
def test_zero_tenure_totalcharges_is_zero(cleaned_df: pd.DataFrame) -> None:
    """All customers with tenure=0 must have TotalCharges=0.0."""
    zero_tenure = cleaned_df[cleaned_df["tenure"] == 0]
    if len(zero_tenure) > 0:
        nonzero_tc = zero_tenure[zero_tenure["TotalCharges"] != 0.0]
        assert len(nonzero_tc) == 0, \
            f"{len(nonzero_tc)} customers with tenure=0 have non-zero TotalCharges"


# ---------------------------------------------------------------------------
# Tests: Raw dataset unchanged
# ---------------------------------------------------------------------------
def test_raw_dataset_unchanged(raw_df: pd.DataFrame) -> None:
    """The raw dataset must still contain missing TotalCharges (i.e., it was not modified)."""
    missing_in_raw = raw_df["TotalCharges"].astype(str).str.strip() == ""
    assert missing_in_raw.sum() > 0, "Raw dataset appears to have been modified (no missing TotalCharges found)"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])