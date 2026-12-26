"""
Customer Feature Engineering for ChurnIQ Project (Phase 6).

This script creates candidate features for customer segmentation and risk
scoring from the cleaned IBM Telco Customer Churn dataset. All features are
rule-based and constructed from pre-churn customer attributes only -- the
Churn target is never used to construct any predictive feature, preventing
data leakage.

Candidate features created:
- tenure_group: tenure bucket (fixed business thresholds)
- monthly_charges_group: monthly spend bucket (fixed business thresholds)
- num_subscribed_services: count of subscribed services
- automatic_payment: indicator for automatic payment method
- long_term_contract: indicator for one-year or two-year contract
- has_online_security: indicator for online security subscription
- has_tech_support: indicator for tech support subscription
- customer_risk_score: rule-based risk score (0-6) from pre-churn attributes
- risk_segment: low/medium/high risk segment derived from the risk score

Data leakage prevention:
- No Churn or target-derived information is used to construct features.
- No encoding, scaling, or resampling is applied to the full dataset.
- Thresholds are fixed business rules, not learned from the full dataset.
- The original raw and cleaned datasets are preserved unchanged.

Output:
- data/processed/customer_segments.csv — cleaned data + candidate features +
  risk score + risk segment
- reports/feature_dictionary.md — data dictionary for every engineered feature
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
CLEANED_DATA_PATH = PROJECT_ROOT / "data" / "processed" / "telco_customer_churn_cleaned.csv"
SEGMENTS_DATA_PATH = PROJECT_ROOT / "data" / "processed" / "customer_segments.csv"
REPORT_PATH = PROJECT_ROOT / "reports" / "feature_dictionary.md"

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Fixed business thresholds (NOT learned from data)
# These are round-number, domain-driven rules so no target information leaks
# into feature construction. They are NOT fitted on the full dataset.
# ---------------------------------------------------------------------------
TENURE_BINS = [0, 12, 24, 48, 72]
TENURE_LABELS = ["0-12 months", "13-24 months", "25-48 months", "49-72 months"]

MONTHLY_CHARGES_BINS = [0, 50, 90, float("inf")]
MONTHLY_CHARGES_LABELS = ["Low (< $50)", "Medium ($50-$90)", "High (> $90)"]

# Service columns considered "subscribed" when equal to "Yes".
# "No phone service" / "No internet service" are treated as not subscribed.
SERVICE_COLUMNS = [
    "PhoneService",
    "MultipleLines",
    "OnlineSecurity",
    "OnlineBackup",
    "DeviceProtection",
    "TechSupport",
    "StreamingTV",
    "StreamingMovies",
]

# Automatic payment methods (rule-based, not derived from churn).
AUTOMATIC_PAYMENT_METHODS = {
    "Bank transfer (automatic)",
    "Credit card (automatic)",
}

# Long-term contracts.
LONG_TERM_CONTRACTS = {"One year", "Two year"}

# Risk factors — each is a pre-churn customer attribute, NOT the Churn target.
# Each factor contributes 1 point to the rule-based customer risk score (0-6).
RISK_FACTORS = {
    "risk_month_to_month": "Contract == 'Month-to-month'",
    "risk_fiber_optic": "InternetService == 'Fiber optic'",
    "risk_no_tech_support": "TechSupport == 'No'",
    "risk_no_online_security": "OnlineSecurity == 'No'",
    "risk_electronic_check": "PaymentMethod == 'Electronic check'",
    "risk_short_tenure": "tenure <= 12",
}

RISK_SCORE_COLUMNS = list(RISK_FACTORS.keys())

# Risk segment thresholds on the 0-6 score.
RISK_SEGMENT_MAP = [
    (0, 1, "Low"),
    (2, 3, "Medium"),
    (4, 6, "High"),
]


def load_cleaned_data(path: Path) -> pd.DataFrame:
    """Load the cleaned dataset.

    Args:
        path: Path to the cleaned CSV.

    Returns:
        Cleaned DataFrame.
    """
    logger.info(f"Loading cleaned data from {path}")
    df = pd.read_csv(path)
    logger.info(f"Loaded {len(df):,} rows × {len(df.columns)} columns")
    return df


def create_tenure_group(df: pd.DataFrame) -> pd.DataFrame:
    """Bucket tenure into fixed business groups.

    Args:
        df: Input DataFrame with a 'tenure' column.

    Returns:
        DataFrame with a 'tenure_group' column added.
    """
    df = df.copy()
    df["tenure_group"] = pd.cut(
        df["tenure"],
        bins=TENURE_BINS,
        labels=TENURE_LABELS,
        include_lowest=True,
        right=True,
    )
    return df


def create_monthly_charges_group(df: pd.DataFrame) -> pd.DataFrame:
    """Bucket MonthlyCharges into fixed spend groups.

    Args:
        df: Input DataFrame with a 'MonthlyCharges' column.

    Returns:
        DataFrame with a 'monthly_charges_group' column added.
    """
    df = df.copy()
    df["monthly_charges_group"] = pd.cut(
        df["MonthlyCharges"],
        bins=MONTHLY_CHARGES_BINS,
        labels=MONTHLY_CHARGES_LABELS,
        include_lowest=True,
        right=True,
    )
    return df


def create_num_subscribed_services(df: pd.DataFrame) -> pd.DataFrame:
    """Count the number of subscribed services per customer.

    A service counts as subscribed when its column equals "Yes".
    "No phone service" / "No internet service" are treated as not subscribed.

    Args:
        df: Input DataFrame.

    Returns:
        DataFrame with a 'num_subscribed_services' column added.
    """
    df = df.copy()
    service_df = df[SERVICE_COLUMNS].apply(lambda col: col == "Yes")
    df["num_subscribed_services"] = service_df.sum(axis=1).astype(int)
    return df


def create_automatic_payment(df: pd.DataFrame) -> pd.DataFrame:
    """Indicator for automatic payment method.

    Args:
        df: Input DataFrame with a 'PaymentMethod' column.

    Returns:
        DataFrame with an 'automatic_payment' column (1/0) added.
    """
    df = df.copy()
    df["automatic_payment"] = (
        df["PaymentMethod"].isin(AUTOMATIC_PAYMENT_METHODS).astype(int)
    )
    return df


def create_long_term_contract(df: pd.DataFrame) -> pd.DataFrame:
    """Indicator for long-term (one-year or two-year) contract.

    Args:
        df: Input DataFrame with a 'Contract' column.

    Returns:
        DataFrame with a 'long_term_contract' column (1/0) added.
    """
    df = df.copy()
    df["long_term_contract"] = df["Contract"].isin(LONG_TERM_CONTRACTS).astype(int)
    return df


def create_service_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Indicators for online security and tech support subscriptions.

    Args:
        df: Input DataFrame.

    Returns:
        DataFrame with 'has_online_security' and 'has_tech_support' columns
        (1/0 each) added.
    """
    df = df.copy()
    df["has_online_security"] = (df["OnlineSecurity"] == "Yes").astype(int)
    df["has_tech_support"] = (df["TechSupport"] == "Yes").astype(int)
    return df


def create_risk_score(df: pd.DataFrame) -> pd.DataFrame:
    """Compute the rule-based customer risk score (0-6).

    Each risk factor is a pre-churn customer attribute. The Churn target is
    never used, so this score is a rule-based heuristic, not an ML prediction.

    Risk factors (1 point each):
    - Month-to-month contract
    - Fiber optic internet service
    - No tech support
    - No online security
    - Electronic check payment
    - Short tenure (<= 12 months)

    Args:
        df: Input DataFrame.

    Returns:
        DataFrame with one column per risk factor plus a 'customer_risk_score'
        column (integer 0-6) added.
    """
    df = df.copy()
    for factor_name, condition in RISK_FACTORS.items():
        df[factor_name] = df.eval(condition).astype(int)

    df["customer_risk_score"] = df[RISK_SCORE_COLUMNS].sum(axis=1).astype(int)
    return df


def create_risk_segment(df: pd.DataFrame) -> pd.DataFrame:
    """Assign each customer to a low/medium/high risk segment.

    Mapping on the 0-6 customer_risk_score:
    - 0-1: Low
    - 2-3: Medium
    - 4-6: High

    Args:
        df: Input DataFrame with a 'customer_risk_score' column.

    Returns:
        DataFrame with a 'risk_segment' column added.
    """
    df = df.copy()

    def _segment(score: int) -> str:
        for low, high, label in RISK_SEGMENT_MAP:
            if low <= score <= high:
                return label
        return "High"

    df["risk_segment"] = df["customer_risk_score"].apply(_segment)
    return df


def build_customer_segments(df: pd.DataFrame) -> pd.DataFrame:
    """Apply all feature-engineering transformations to build the segments table.

    The original cleaned columns are preserved; candidate features and the
    risk score / segment are appended. No encoding, scaling, or resampling is
    performed, and the Churn column is left untouched.

    Args:
        df: Cleaned DataFrame.

    Returns:
        DataFrame with engineered candidate features and risk segmentation.
    """
    df = create_tenure_group(df)
    df = create_monthly_charges_group(df)
    df = create_num_subscribed_services(df)
    df = create_automatic_payment(df)
    df = create_long_term_contract(df)
    df = create_service_indicators(df)
    df = create_risk_score(df)
    df = create_risk_segment(df)
    return df


def write_feature_dictionary(df: pd.DataFrame, path: Path) -> None:
    """Write the feature dictionary documenting every engineered feature.

    Args:
        df: Feature-engineered DataFrame (used only to confirm columns exist).
        path: Output Markdown path.
    """
    path.parent.mkdir(parents=True, exist_ok=True)

    engineered_cols = [
        "tenure_group",
        "monthly_charges_group",
        "num_subscribed_services",
        "automatic_payment",
        "long_term_contract",
        "has_online_security",
        "has_tech_support",
        "customer_risk_score",
        "risk_segment",
    ]

    missing = [c for c in engineered_cols if c not in df.columns]
    if missing:
        raise ValueError(f"Missing engineered columns: {missing}")

    lines: list[str] = []
    lines.append("# Feature Dictionary – ChurnIQ Phase 6 (Feature Engineering)")
    lines.append("")
    lines.append(
        "**Date:** 2026-12-26  |  **Source:** `data/processed/telco_customer_churn_cleaned.csv`  |  "
        "**Output:** `data/processed/customer_segments.csv`"
    )
    lines.append("")
    lines.append("## Data Leakage Prevention")
    lines.append("")
    lines.append(
        "All engineered features are rule-based and constructed exclusively from "
        "**pre-churn customer attributes**. The `Churn` target column is never "
        "used to construct any feature, so no target information leaks into the "
        "feature set. No encoding, scaling, or resampling is applied to the full "
        "dataset, and all thresholds are fixed business rules rather than values "
        "learned from the data. This keeps the feature engineering step safe to "
        "apply before any train/test split."
    )
    lines.append("")
    lines.append("## Original (Preserved) Columns")
    lines.append("")
    lines.append(
        "All 21 columns from the cleaned dataset are preserved unchanged in "
        "`customer_segments.csv`: `customerID`, `gender`, `SeniorCitizen`, "
        "`Partner`, `Dependents`, `tenure`, `PhoneService`, `MultipleLines`, "
        "`InternetService`, `OnlineSecurity`, `OnlineBackup`, `DeviceProtection`, "
        "`TechSupport`, `StreamingTV`, `StreamingMovies`, `Contract`, "
        "`PaperlessBilling`, `PaymentMethod`, `MonthlyCharges`, `TotalCharges`, `Churn`."
    )
    lines.append("")
    lines.append("## Engineered Candidate Features")
    lines.append("")
    lines.append(
        "| Feature | Type | Definition / Rule | Notes |"
    )
    lines.append(
        "|---------|------|-------------------|-------|"
    )

    feature_defs = [
        (
            "tenure_group",
            "Categorical (ordinal)",
            "pd.cut(tenure, [0, 12, 24, 48, 72]) → '0-12 months', '13-24 months', '25-48 months', '49-72 months'",
            "Fixed business thresholds consistent with SQL Q18 tenure groups.",
        ),
        (
            "monthly_charges_group",
            "Categorical (ordinal)",
            "pd.cut(MonthlyCharges, [0, 50, 90, inf]) → 'Low (< $50)', 'Medium ($50-$90)', 'High (> $90)'",
            "Round-number business spend tiers; not fitted on data.",
        ),
        (
            "num_subscribed_services",
            "Numerical (int)",
            "Count of service columns equal to 'Yes' across PhoneService, MultipleLines, OnlineSecurity, OnlineBackup, DeviceProtection, TechSupport, StreamingTV, StreamingMovies.",
            "'No phone service' / 'No internet service' count as not subscribed.",
        ),
        (
            "automatic_payment",
            "Binary (1/0)",
            "1 if PaymentMethod in {Bank transfer (automatic), Credit card (automatic)}, else 0.",
            "Rule-based; not derived from churn rates.",
        ),
        (
            "long_term_contract",
            "Binary (1/0)",
            "1 if Contract in {One year, Two year}, else 0.",
            "Month-to-month is the non-long-term baseline.",
        ),
        (
            "has_online_security",
            "Binary (1/0)",
            "1 if OnlineSecurity == 'Yes', else 0.",
            "'No internet service' counts as 0.",
        ),
        (
            "has_tech_support",
            "Binary (1/0)",
            "1 if TechSupport == 'Yes', else 0.",
            "'No internet service' counts as 0.",
        ),
        (
            "customer_risk_score",
            "Numerical (int, 0-6)",
            "Sum of six binary risk factors (1 point each): month-to-month contract, fiber optic internet, no tech support, no online security, electronic check payment, short tenure (<= 12 months).",
            "Rule-based heuristic from pre-churn attributes only. NOT an ML prediction and NOT derived from the Churn target.",
        ),
        (
            "risk_segment",
            "Categorical",
            "customer_risk_score 0-1 → 'Low', 2-3 → 'Medium', 4-6 → 'High'.",
            "Segments customers for targeted retention actions.",
        ),
    ]

    for name, ftype, definition, notes in feature_defs:
        lines.append(f"| {name} | {ftype} | {definition} | {notes} |")

    lines.append("")
    lines.append("## Risk Score Composition")
    lines.append("")
    lines.append(
        "The `customer_risk_score` is an interpretable, rule-based score ranging "
        "from 0 (lowest observed risk) to 6 (highest observed risk). Each of the "
        "six factors below contributes 1 point. Because every factor is a "
        "pre-churn customer attribute, the score can be computed for any customer "
        "without knowing their churn outcome, distinguishing it clearly from an "
        "ML churn probability."
    )
    lines.append("")
    for factor_name in RISK_SCORE_COLUMNS:
        condition = RISK_FACTORS[factor_name]
        lines.append(f"- **{factor_name}**: {condition}")
    lines.append("")
    lines.append("## Risk Segment Mapping")
    lines.append("")
    lines.append("| customer_risk_score | risk_segment |")
    lines.append("|---------------------|--------------|")
    for low, high, label in RISK_SEGMENT_MAP:
        lines.append(f"| {low}-{high} | {label} |")
    lines.append("")
    lines.append("## Preservation Statement")
    lines.append("")
    lines.append(
        "The original raw dataset (`data/raw/telco_customer_churn.csv`) and the "
        "cleaned dataset (`data/processed/telco_customer_churn_cleaned.csv`) are "
        "not modified by this script. All engineered output is written to a new "
        "file, `data/processed/customer_segments.csv`."
    )
    lines.append("")

    path.write_text("\n".join(lines), encoding="utf-8")
    logger.info(f"Feature dictionary written to {path}")


def main() -> None:
    """Run the feature engineering pipeline and persist outputs."""
    logger.info("=== ChurnIQ Phase 6: Feature Engineering ===")

    df = load_cleaned_data(CLEANED_DATA_PATH)
    original_columns = list(df.columns)

    df = build_customer_segments(df)

    # Confirm all engineered columns were added.
    engineered_cols = [
        "tenure_group",
        "monthly_charges_group",
        "num_subscribed_services",
        "automatic_payment",
        "long_term_contract",
        "has_online_security",
        "has_tech_support",
        "customer_risk_score",
        "risk_segment",
    ]
    missing = [c for c in engineered_cols if c not in df.columns]
    if missing:
        raise RuntimeError(f"Feature engineering failed to add columns: {missing}")

    # Persist segments table (raw + cleaned inputs untouched).
    SEGMENTS_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(SEGMENTS_DATA_PATH, index=False)
    logger.info(
        f"Customer segments saved to {SEGMENTS_DATA_PATH} "
        f"({len(df):,} rows × {len(df.columns)} columns)"
    )
    logger.info(
        f"Added {len(engineered_cols)} engineered features: {engineered_cols}"
    )

    # Risk score distribution summary.
    score_dist = df["customer_risk_score"].value_counts().sort_index()
    logger.info("Risk score distribution:")
    for score, count in score_dist.items():
        logger.info(f"  Score {score}: {count:,} customers")
    seg_dist = df["risk_segment"].value_counts()
    logger.info("Risk segment distribution:")
    for segment, count in seg_dist.items():
        logger.info(f"  {segment}: {count:,} customers")

    # Write feature dictionary.
    write_feature_dictionary(df, REPORT_PATH)

    logger.info("=== Feature Engineering Complete ===")


if __name__ == "__main__":
    main()
