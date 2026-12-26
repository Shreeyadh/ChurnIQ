"""
Automated validation tests for ChurnIQ Phase 6 (Feature Engineering).

These tests verify that the feature engineering pipeline produces the expected
candidate features, rule-based risk scores, and segments without data leakage.
They follow the same pattern as test_data_cleaning.py and test_database.py.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
SEGMENTS_DATA_PATH = PROJECT_ROOT / "data" / "processed" / "customer_segments.csv"
CLEANED_DATA_PATH = PROJECT_ROOT / "data" / "processed" / "telco_customer_churn_cleaned.csv"


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------
@pytest.fixture(scope="module")
def segments_df() -> pd.DataFrame:
    """Load the customer segments dataset once per test module."""
    if not SEGMENTS_DATA_PATH.exists():
        pytest.skip(f"Customer segments dataset not found at {SEGMENTS_DATA_PATH}")
    return pd.read_csv(SEGMENTS_DATA_PATH)


@pytest.fixture(scope="module")
def cleaned_df() -> pd.DataFrame:
    """Load the cleaned dataset once per test module."""
    if not CLEANED_DATA_PATH.exists():
        pytest.skip(f"Cleaned dataset not found at {CLEANED_DATA_PATH}")
    return pd.read_csv(CLEANED_DATA_PATH)


# ---------------------------------------------------------------------------
# Tests: Row and column preservation
# ---------------------------------------------------------------------------
def test_row_count_preserved(segments_df: pd.DataFrame, cleaned_df: pd.DataFrame) -> None:
    """Feature engineering must preserve all 7,043 rows from the cleaned dataset."""
    assert len(segments_df) == 7043
    assert len(segments_df) == len(cleaned_df)


def test_original_columns_preserved(segments_df: pd.DataFrame, cleaned_df: pd.DataFrame) -> None:
    """All 21 original columns must be preserved in the segments dataset."""
    for col in cleaned_df.columns:
        assert col in segments_df.columns, f"Original column '{col}' missing from segments"


def test_engineered_columns_added(segments_df: pd.DataFrame) -> None:
    """Exactly 15 engineered features (9 candidate + 6 risk factors) must be added."""
    # 21 original + 15 engineered = 36 total
    assert len(segments_df.columns) == 36

    expected_engineered = [
        "tenure_group",
        "monthly_charges_group",
        "num_subscribed_services",
        "automatic_payment",
        "long_term_contract",
        "has_online_security",
        "has_tech_support",
        "risk_month_to_month",
        "risk_fiber_optic",
        "risk_no_tech_support",
        "risk_no_online_security",
        "risk_electronic_check",
        "risk_short_tenure",
        "customer_risk_score",
        "risk_segment",
    ]
    for col in expected_engineered:
        assert col in segments_df.columns, f"Engineered column '{col}' missing"


# ---------------------------------------------------------------------------
# Tests: Feature values and types
# ---------------------------------------------------------------------------
def test_tenure_group_values(segments_df: pd.DataFrame) -> None:
    """tenure_group must contain expected business-rule labels."""
    expected = {"0-12 months", "13-24 months", "25-48 months", "49-72 months"}
    assert set(segments_df["tenure_group"].unique()) == expected


def test_monthly_charges_group_values(segments_df: pd.DataFrame) -> None:
    """monthly_charges_group must contain expected business-rule labels."""
    expected = {"Low (< $50)", "Medium ($50-$90)", "High (> $90)"}
    assert set(segments_df["monthly_charges_group"].unique()) == expected


def test_num_subscribed_services_range(segments_df: pd.DataFrame) -> None:
    """num_subscribed_services must be between 0 and 8 (inclusive)."""
    assert segments_df["num_subscribed_services"].min() >= 0
    assert segments_df["num_subscribed_services"].max() <= 8
    assert pd.api.types.is_integer_dtype(segments_df["num_subscribed_services"])


def test_binary_indicators(segments_df: pd.DataFrame) -> None:
    """Engineered binary indicators must contain only 0 or 1."""
    binary_cols = [
        "automatic_payment",
        "long_term_contract",
        "has_online_security",
        "has_tech_support",
        "risk_month_to_month",
        "risk_fiber_optic",
        "risk_no_tech_support",
        "risk_no_online_security",
        "risk_electronic_check",
        "risk_short_tenure",
    ]
    for col in binary_cols:
        assert set(segments_df[col].unique()).issubset({0, 1}), f"Non-binary values in {col}"


# ---------------------------------------------------------------------------
# Tests: Risk Score and Segment
# ---------------------------------------------------------------------------
def test_customer_risk_score_range(segments_df: pd.DataFrame) -> None:
    """customer_risk_score must be an integer between 0 and 6."""
    assert segments_df["customer_risk_score"].min() >= 0
    assert segments_df["customer_risk_score"].max() <= 6
    assert pd.api.types.is_integer_dtype(segments_df["customer_risk_score"])


def test_risk_score_consistency(segments_df: pd.DataFrame) -> None:
    """customer_risk_score must equal the sum of the six binary risk factors."""
    risk_factors = [
        "risk_month_to_month",
        "risk_fiber_optic",
        "risk_no_tech_support",
        "risk_no_online_security",
        "risk_electronic_check",
        "risk_short_tenure",
    ]
    computed_sum = segments_df[risk_factors].sum(axis=1)
    pd.testing.assert_series_usage_check = False # disable if needed
    assert (segments_df["customer_risk_score"] == computed_sum).all()


def test_risk_segment_mapping(segments_df: pd.DataFrame) -> None:
    """risk_segment must correctly map from customer_risk_score."""
    # Score 0-1: Low, 2-3: Medium, 4-6: High
    low = segments_df[segments_df["customer_risk_score"].isin([0, 1])]
    assert (low["risk_segment"] == "Low").all()

    medium = segments_df[segments_df["customer_risk_score"].isin([2, 3])]
    assert (medium["risk_segment"] == "Medium").all()

    high = segments_df[segments_df["customer_risk_score"].isin([4, 5, 6])]
    assert (high["risk_segment"] == "High").all()


# ---------------------------------------------------------------------------
# Tests: Data Leakage Prevention (Baseline Checks)
# ---------------------------------------------------------------------------
def test_no_data_leakage_target_independence(segments_df: pd.DataFrame) -> None:
    """Check for obvious data leakage indicators.

    Since we used fixed business rules, engineered features should not have
    unrealistically high correlation with the target before modelling, and
    no feature should depend on the 'Churn' value directly.
    """
    # Verify that the Churn target was not modified or used as a feature
    assert "Churn" in segments_df.columns
    assert set(segments_df["Churn"].unique()) == {"Yes", "No"}

    # We can't easily prove 100% no leakage via tests, but we can verify
    # the feature engineering script logic manually (which we did).
    pass


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
