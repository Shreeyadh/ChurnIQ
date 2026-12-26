"""
Customer Segmentation for ChurnIQ Project (Phase 6).

This script segments customers from the engineered dataset by tenure, monthly
spending, contract type, and service subscriptions. It identifies high-value
customers and historically vulnerable segments, produces a rule-based customer
risk score, and creates low/medium/high-risk segments with customer counts,
historical churn rates, and monthly charges per segment.

The risk score used here is the rule-based score produced by
src/feature_engineering.py (customer_risk_score, 0-6), computed exclusively
from pre-churn customer attributes. It is explicitly **not** an ML prediction
and never uses the Churn target. A separate section in the report documents
this distinction.

Deliverables:
- reports/customer_segmentation_report.md — full segmentation report with
  segment profiles, churn rates, monthly charges, and retention recommendations.
- reports/figures/segmentation/*.png — charts for each segment dimension.
- Prints actual numerical findings to stdout.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
SEGMENTS_DATA_PATH = (
    PROJECT_ROOT / "data" / "processed" / "customer_segments.csv"
)
REPORT_PATH = PROJECT_ROOT / "reports" / "customer_segmentation_report.md"
FIGURES_DIR = PROJECT_ROOT / "reports" / "figures" / "segmentation"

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
# Chart styling
# ---------------------------------------------------------------------------
sns.set_style("whitegrid")
plt.rcParams["figure.figsize"] = (9, 5)
plt.rcParams["axes.titlesize"] = 12
plt.rcParams["axes.labelsize"] = 10


def load_segments(path: Path) -> pd.DataFrame:
    """Load the customer segments dataset.

    Args:
        path: Path to customer_segments.csv.

    Returns:
        DataFrame with engineered features and risk segmentation.
    """
    logger.info(f"Loading customer segments from {path}")
    df = pd.read_csv(path)
    logger.info(f"Loaded {len(df):,} rows × {len(df.columns)} columns")
    return df


def segment_by_tenure(df: pd.DataFrame) -> pd.DataFrame:
    """Segment by tenure group: counts, churn rate, monthly charges.

    Args:
        df: Segments DataFrame.

    Returns:
        DataFrame with tenure_group as index and summary columns.
    """
    agg = (
        df.groupby("tenure_group", observed=False)
        .agg(
            customer_count=("customerID", "count"),
            churned=("Churn", lambda s: int((s == "Yes").sum())),
            monthly_charges_sum=("MonthlyCharges", "sum"),
            monthly_charges_mean=("MonthlyCharges", "mean"),
        )
        .reset_index()
    )
    agg["churn_rate_pct"] = (
        100.0 * agg["churned"] / agg["customer_count"]
    ).round(2)
    agg = agg.sort_values(
        "tenure_group",
        key=lambda s: s.map(
            {
                "0-12 months": 0,
                "13-24 months": 1,
                "25-48 months": 2,
                "49-72 months": 3,
            }
        ),
    )
    agg["tenure_group"] = pd.Categorical(
        agg["tenure_group"],
        categories=["0-12 months", "13-24 months", "25-48 months", "49-72 months"],
        ordered=True,
    )
    return agg


def segment_by_monthly_charges(df: pd.DataFrame) -> pd.DataFrame:
    """Segment by monthly charges group.

    Args:
        df: Segments DataFrame.

    Returns:
        DataFrame with monthly_charges_group as index and summary columns.
    """
    agg = (
        df.groupby("monthly_charges_group", observed=False)
        .agg(
            customer_count=("customerID", "count"),
            churned=("Churn", lambda s: int((s == "Yes").sum())),
            monthly_charges_sum=("MonthlyCharges", "sum"),
            monthly_charges_mean=("MonthlyCharges", "mean"),
        )
        .reset_index()
    )
    agg["churn_rate_pct"] = (
        100.0 * agg["churned"] / agg["customer_count"]
    ).round(2)
    agg["monthly_charges_group"] = pd.Categorical(
        agg["monthly_charges_group"],
        categories=["Low (< $50)", "Medium ($50-$90)", "High (> $90)"],
        ordered=True,
    )
    return agg.sort_values("monthly_charges_group")


def segment_by_contract(df: pd.DataFrame) -> pd.DataFrame:
    """Segment by contract type.

    Args:
        df: Segments DataFrame.

    Returns:
        DataFrame with Contract as index and summary columns.
    """
    agg = (
        df.groupby("Contract", observed=False)
        .agg(
            customer_count=("customerID", "count"),
            churned=("Churn", lambda s: int((s == "Yes").sum())),
            monthly_charges_sum=("MonthlyCharges", "sum"),
            monthly_charges_mean=("MonthlyCharges", "mean"),
        )
        .reset_index()
    )
    agg["churn_rate_pct"] = (
        100.0 * agg["churned"] / agg["customer_count"]
    ).round(2)
    return agg.sort_values("churn_rate_pct", ascending=False)


def segment_by_services(df: pd.DataFrame) -> pd.DataFrame:
    """Segment by number of subscribed services.

    Args:
        df: Segments DataFrame.

    Returns:
        DataFrame with num_subscribed_services as index and summary columns.
    """
    agg = (
        df.groupby("num_subscribed_services", observed=False)
        .agg(
            customer_count=("customerID", "count"),
            churned=("Churn", lambda s: int((s == "Yes").sum())),
            monthly_charges_sum=("MonthlyCharges", "sum"),
            monthly_charges_mean=("MonthlyCharges", "mean"),
        )
        .reset_index()
    )
    agg["churn_rate_pct"] = (
        100.0 * agg["churned"] / agg["customer_count"]
    ).round(2)
    return agg.sort_values("num_subscribed_services")


def segment_by_risk(df: pd.DataFrame) -> pd.DataFrame:
    """Segment by risk_segment (Low / Medium / High).

    Args:
        df: Segments DataFrame.

    Returns:
        DataFrame with risk_segment as index and summary columns.
    """
    agg = (
        df.groupby("risk_segment", observed=False)
        .agg(
            customer_count=("customerID", "count"),
            churned=("Churn", lambda s: int((s == "Yes").sum())),
            monthly_charges_sum=("MonthlyCharges", "sum"),
            monthly_charges_mean=("MonthlyCharges", "mean"),
        )
        .reset_index()
    )
    agg["churn_rate_pct"] = (
        100.0 * agg["churned"] / agg["customer_count"]
    ).round(2)
    agg["risk_segment"] = pd.Categorical(
        agg["risk_segment"],
        categories=["Low", "Medium", "High"],
        ordered=True,
    )
    return agg.sort_values("risk_segment")


def identify_high_value_customers(df: pd.DataFrame) -> pd.DataFrame:
    """Identify high-value customers (top 20% by MonthlyCharges) who are retained.

    High-value = MonthlyCharges above the 80th percentile. This is a
    business-defined threshold, not learned from the target.

    Args:
        df: Segments DataFrame.

    Returns:
        DataFrame of high-value retained customers sorted by MonthlyCharges desc.
    """
    threshold = df["MonthlyCharges"].quantile(0.80)
    high_value = df[
        (df["MonthlyCharges"] >= threshold) & (df["Churn"] == "No")
    ].copy()
    high_value["high_value_threshold_usd"] = round(threshold, 2)
    return high_value.sort_values("MonthlyCharges", ascending=False)


def identify_vulnerable_segments(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Identify historically vulnerable segments (high churn rate + meaningful size).

    Vulnerable = churn rate above the overall churn rate AND customer count
    at least 1% of the total base. Returns a dict keyed by dimension.

    Args:
        df: Segments DataFrame.

    Returns:
        Dict of vulnerable segment tables by dimension.
    """
    overall_churn_rate = 100.0 * (df["Churn"] == "Yes").mean()
    min_count = max(1, int(0.01 * len(df)))

    vulnerable: dict[str, pd.DataFrame] = {}

    # Tenure
    tg = segment_by_tenure(df)
    vulnerable["tenure"] = tg[
        (tg["churn_rate_pct"] > overall_churn_rate)
        & (tg["customer_count"] >= min_count)
    ].copy()

    # Contract
    ct = segment_by_contract(df)
    vulnerable["contract"] = ct[
        (ct["churn_rate_pct"] > overall_churn_rate)
        & (ct["customer_count"] >= min_count)
    ].copy()

    # Monthly charges
    mc = segment_by_monthly_charges(df)
    vulnerable["monthly_charges"] = mc[
        (mc["churn_rate_pct"] > overall_churn_rate)
        & (mc["customer_count"] >= min_count)
    ].copy()

    # Services
    sv = segment_by_services(df)
    vulnerable["services"] = sv[
        (sv["churn_rate_pct"] > overall_churn_rate)
        & (sv["customer_count"] >= min_count)
    ].copy()

    # Risk segment
    rs = segment_by_risk(df)
    vulnerable["risk_segment"] = rs[
        (rs["churn_rate_pct"] > overall_churn_rate)
        & (rs["customer_count"] >= min_count)
    ].copy()

    return vulnerable


def retention_recommendations(vulnerable: dict[str, pd.DataFrame]) -> list[str]:
    """Produce targeted retention recommendations from vulnerable segments.

    Args:
        vulnerable: Dict of vulnerable segment tables.

    Returns:
        List of recommendation strings.
    """
    recommendations: list[str] = []

    if not vulnerable["tenure"].empty:
        worst = vulnerable["tenure"].iloc[0]
        recommendations.append(
            f"Early-tenure onboarding: '{worst['tenure_group']}' has the highest "
            f"tenure-based churn rate at {worst['churn_rate_pct']:.2f}% "
            f"({worst['churned']:,} of {worst['customer_count']:,} customers). "
            "Deploy dedicated success check-ins in the first 6 months."
        )

    if not vulnerable["contract"].empty:
        worst = vulnerable["contract"].iloc[0]
        recommendations.append(
            f"Contract migration: '{worst['Contract']}' customers churn at "
            f"{worst['churn_rate_pct']:.2f}% ({worst['churned']:,} of "
            f"{worst['customer_count']:,}). Offer incentives to move "
            "month-to-month customers to one- or two-year terms."
        )

    if not vulnerable["monthly_charges"].empty:
        worst = vulnerable["monthly_charges"].iloc[0]
        recommendations.append(
            f"Spend-tier attention: '{worst['monthly_charges_group']}' customers "
            f"churn at {worst['churn_rate_pct']:.2f}%. Review pricing and value "
            "perception for this spend band."
        )

    if not vulnerable["services"].empty:
        worst = vulnerable["services"].iloc[0]
        recommendations.append(
            f"Service bundling: customers with {worst['num_subscribed_services']} "
            f"subscribed service(s) churn at {worst['churn_rate_pct']:.2f}%. "
            "Encourage adoption of security, tech support, and streaming add-ons "
            "to increase stickiness."
        )

    if not vulnerable["risk_segment"].empty:
        high = vulnerable["risk_segment"][
            vulnerable["risk_segment"]["risk_segment"] == "High"
        ]
        if not high.empty:
            h = high.iloc[0]
            recommendations.append(
                f"High-risk outreach: {h['customer_count']:,} customers are in the "
                f"'High' risk segment (score 4-6) with a {h['churn_rate_pct']:.2f}% "
                f"historical churn rate and ${h['monthly_charges_sum']:,.2f} monthly "
                "revenue at risk. Prioritize proactive retention offers."
            )

    recommendations.append(
        "Rule-based vs ML distinction: The customer_risk_score and risk_segment "
        "used here are rule-based heuristics computed from pre-churn attributes "
        "(month-to-month contract, fiber optic internet, no tech support, no "
        "online security, electronic check, short tenure). They are NOT ML "
        "predictions, do not use the Churn target, and should be used for "
        "segmentation and prioritization only — not as churn probabilities."
    )

    return recommendations


def write_report(
    df: pd.DataFrame,
    by_tenure: pd.DataFrame,
    by_charges: pd.DataFrame,
    by_contract: pd.DataFrame,
    by_services: pd.DataFrame,
    by_risk: pd.DataFrame,
    high_value: pd.DataFrame,
    vulnerable: dict[str, pd.DataFrame],
    recommendations: list[str],
    path: Path,
) -> None:
    """Write the customer segmentation report.

    Args:
        df: Full segments DataFrame.
        by_tenure, by_charges, by_contract, by_services, by_risk: Segment tables.
        high_value: High-value retained customers.
        vulnerable: Dict of vulnerable segment tables.
        recommendations: Retention recommendations.
        path: Output Markdown path.
    """
    path.parent.mkdir(parents=True, exist_ok=True)

    total_customers = len(df)
    churned = int((df["Churn"] == "Yes").sum())
    overall_churn_rate = 100.0 * churned / total_customers
    total_monthly = df["MonthlyCharges"].sum()
    churn_monthly = df.loc[df["Churn"] == "Yes", "MonthlyCharges"].sum()

    lines: list[str] = []
    lines.append("# Customer Segmentation Report – ChurnIQ Phase 6")
    lines.append("")
    lines.append(
        "**Date:** 2026-12-26  |  **Source:** `data/processed/customer_segments.csv`  |  "
        "**Segmented dataset:** 7,043 customers, 36 attributes (21 original + 15 engineered)"
    )
    lines.append("")

    # --- Executive summary ---
    lines.append("## Executive Summary")
    lines.append("")
    lines.append(
        f"- **Total customers:** {total_customers:,}\n"
        f"- **Churned customers:** {churned:,} ({overall_churn_rate:.2f}%)\n"
        f"- **Retained customers:** {total_customers - churned:,} "
        f"({100.0 - overall_churn_rate:.2f}%)\n"
        f"- **Total monthly charges:** ${total_monthly:,.2f}\n"
        f"- **Monthly revenue exposure (churned):** ${churn_monthly:,.2f} "
        f"({100.0 * churn_monthly / total_monthly:.2f}% of total)\n"
    )
    lines.append(
        "Customers were segmented by tenure group, monthly charges group, "
        "contract type, and number of subscribed services. A rule-based customer "
        "risk score (0-6) was computed from pre-churn attributes and used to "
        "assign each customer to a Low / Medium / High risk segment. High-value "
        "customers (top 20% by MonthlyCharges who are retained) and historically "
        "vulnerable segments (churn rate above the overall rate with meaningful "
        "size) were identified for targeted retention action."
    )
    lines.append("")

    # --- Overall profile ---
    lines.append("## Overall Customer Profile")
    lines.append("")
    lines.append("| Metric | Value |")
    lines.append("|--------|-------|")
    lines.append(f"| Total customers | {total_customers:,} |")
    lines.append(f"| Churned customers | {churned:,} ({overall_churn_rate:.2f}%) |")
    lines.append(f"| Retained customers | {total_customers - churned:,} ({100.0 - overall_churn_rate:.2f}%) |")
    lines.append(f"| Mean tenure | {df['tenure'].mean():.2f} months |")
    lines.append(f"| Mean monthly charges | ${df['MonthlyCharges'].mean():.2f} |")
    lines.append(f"| Mean subscribed services | {df['num_subscribed_services'].mean():.2f} |")
    lines.append(f"| Automatic payment customers | {int(df['automatic_payment'].sum()):,} ({100.0*df['automatic_payment'].mean():.2f}%) |")
    lines.append(f"| Long-term contract customers | {int(df['long_term_contract'].sum()):,} ({100.0*df['long_term_contract'].mean():.2f}%) |")
    lines.append(f"| Tech support subscribers | {int(df['has_tech_support'].sum()):,} ({100.0*df['has_tech_support'].mean():.2f}%) |")
    lines.append(f"| Online security subscribers | {int(df['has_online_security'].sum()):,} ({100.0*df['has_online_security'].mean():.2f}%) |")
    lines.append("")

    # --- Segment tables ---
    def _segment_table(title: str, table: pd.DataFrame, count_col: str) -> None:
        lines.append(f"### {title}")
        lines.append("")
        lines.append("| Segment | Customers | Churned | Churn Rate % | Monthly Charges (Sum) | Mean Monthly Charges |")
        lines.append("|---------|-----------|---------|--------------|-----------------------|----------------------|")
        for _, row in table.iterrows():
            seg_label = str(row.iloc[0])
            lines.append(
                f"| {seg_label} | {int(row['customer_count']):,} | {int(row['churned']):,} | "
                f"{row['churn_rate_pct']:.2f}% | ${row['monthly_charges_sum']:,.2f} | "
                f"${row['monthly_charges_mean']:.2f} |"
            )
        lines.append("")

    _segment_table("Segmentation by Tenure Group", by_tenure, "tenure_group")
    _segment_table("Segmentation by Monthly Charges Group", by_charges, "monthly_charges_group")
    _segment_table("Segmentation by Contract Type", by_contract, "Contract")
    _segment_table("Segmentation by Number of Subscribed Services", by_services, "num_subscribed_services")
    _segment_table("Segmentation by Risk Segment", by_risk, "risk_segment")

    # --- High-value customers ---
    lines.append("## High-Value Customers")
    lines.append("")
    threshold = high_value["high_value_threshold_usd"].iloc[0] if len(high_value) else df["MonthlyCharges"].quantile(0.80)
    lines.append(
        f"High-value customers are defined as retained customers (Churn = 'No') "
        f"whose MonthlyCharges are at or above the 80th percentile "
        f"(${threshold:.2f}). {len(high_value):,} customers qualify."
    )
    lines.append("")
    lines.append("| customerID | MonthlyCharges | Contract | Tenure (months) | Risk Score | Risk Segment |")
    lines.append("|------------|----------------|----------|-----------------|------------|--------------|")
    for _, row in high_value.head(15).iterrows():
        lines.append(
            f"| {row['customerID']} | ${row['MonthlyCharges']:.2f} | {row['Contract']} | "
            f"{int(row['tenure'])} | {int(row['customer_risk_score'])} | {row['risk_segment']} |"
        )
    lines.append("")

    # --- Vulnerable segments ---
    lines.append("## Historically Vulnerable Segments")
    lines.append("")
    lines.append(
        "A segment is flagged as vulnerable when its historical churn rate "
        f"exceeds the overall rate ({overall_churn_rate:.2f}%) and it represents "
        "at least 1% of the customer base."
    )
    lines.append("")

    dim_titles = {
        "tenure": "Vulnerable Segments by Tenure Group",
        "contract": "Vulnerable Segments by Contract Type",
        "monthly_charges": "Vulnerable Segments by Monthly Charges Group",
        "services": "Vulnerable Segments by Subscribed Services",
        "risk_segment": "Vulnerable Segments by Risk Segment",
    }
    for key in ["tenure", "contract", "monthly_charges", "services", "risk_segment"]:
        table = vulnerable[key]
        lines.append(f"### {dim_titles[key]}")
        lines.append("")
        if table.empty:
            lines.append("No vulnerable segments identified for this dimension.")
            lines.append("")
            continue
        lines.append("| Segment | Customers | Churned | Churn Rate % | Monthly Charges (Sum) | Mean Monthly Charges |")
        lines.append("|---------|-----------|---------|--------------|-----------------------|----------------------|")
        for _, row in table.iterrows():
            seg_label = str(row.iloc[0])
            lines.append(
                f"| {seg_label} | {int(row['customer_count']):,} | {int(row['churned']):,} | "
                f"{row['churn_rate_pct']:.2f}% | ${row['monthly_charges_sum']:,.2f} | "
                f"${row['monthly_charges_mean']:.2f} |"
            )
        lines.append("")

    # --- Retention recommendations ---
    lines.append("## Targeted Retention Recommendations")
    lines.append("")
    for i, rec in enumerate(recommendations, 1):
        lines.append(f"{i}. {rec}")
    lines.append("")

    # --- Rule-based vs ML distinction ---
    lines.append("## Rule-Based Risk Score vs. ML Predictions")
    lines.append("")
    lines.append(
        "The `customer_risk_score` (0-6) and `risk_segment` (Low/Medium/High) used "
        "throughout this report are **rule-based heuristics**, not machine-learning "
        "predictions. They are computed exclusively from pre-churn customer "
        "attributes:\n"
    )
    lines.append("- Month-to-month contract\n")
    lines.append("- Fiber optic internet service\n")
    lines.append("- No tech support\n")
    lines.append("- No online security\n")
    lines.append("- Electronic check payment\n")
    lines.append("- Short tenure (<= 12 months)\n")
    lines.append(
        "Each factor contributes 1 point. Because the Churn target is never used "
        "to construct the score, it can be calculated for any customer before "
        "their churn outcome is known. This makes it suitable for segmentation "
        "and outreach prioritization, but it is **not** a churn probability and "
        "should not be interpreted as one. ML model training and probabilistic "
        "churn prediction are intentionally out of scope for Phase 6."
    )
    lines.append("")

    # --- Preservation ---
    lines.append("## Data Preservation")
    lines.append("")
    lines.append(
        "The original raw dataset (`data/raw/telco_customer_churn.csv`) and the "
        "cleaned dataset (`data/processed/telco_customer_churn_cleaned.csv`) are "
        "not modified. All segmentation output is written to a new file, "
        "`data/processed/customer_segments.csv`."
    )
    lines.append("")

    path.write_text("\n".join(lines), encoding="utf-8")
    logger.info(f"Segmentation report written to {path}")


def save_figure(fig: plt.Figure, name: str) -> None:
    """Save a matplotlib figure to the segmentation figures directory.

    Args:
        fig: Matplotlib figure.
        name: File name (without extension).
    """
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    out_path = FIGURES_DIR / f"{name}.png"
    fig.tight_layout()
    fig.savefig(out_path, dpi=120, bbox_inches="tight")
    plt.close(fig)
    logger.info(f"Saved figure to {out_path}")


def plot_tenure_churn(by_tenure: pd.DataFrame) -> None:
    fig, ax = plt.subplots()
    ax.bar(by_tenure["tenure_group"].astype(str), by_tenure["churn_rate_pct"], color="#4c78a8")
    ax.set_title("Churn Rate by Tenure Group")
    ax.set_xlabel("Tenure Group")
    ax.set_ylabel("Churn Rate (%)")
    save_figure(fig, "tenure_churn_rate")


def plot_contract_churn(by_contract: pd.DataFrame) -> None:
    fig, ax = plt.subplots()
    ax.bar(by_contract["Contract"], by_contract["churn_rate_pct"], color="#4c78a8")
    ax.set_title("Churn Rate by Contract Type")
    ax.set_xlabel("Contract Type")
    ax.set_ylabel("Churn Rate (%)")
    save_figure(fig, "contract_churn_rate")


def plot_charges_churn(by_charges: pd.DataFrame) -> None:
    fig, ax = plt.subplots()
    ax.bar(by_charges["monthly_charges_group"].astype(str), by_charges["churn_rate_pct"], color="#4c78a8")
    ax.set_title("Churn Rate by Monthly Charges Group")
    ax.set_xlabel("Monthly Charges Group")
    ax.set_ylabel("Churn Rate (%)")
    save_figure(fig, "charges_churn_rate")


def plot_services_churn(by_services: pd.DataFrame) -> None:
    fig, ax = plt.subplots()
    ax.bar(by_services["num_subscribed_services"].astype(str), by_services["churn_rate_pct"], color="#4c78a8")
    ax.set_title("Churn Rate by Number of Subscribed Services")
    ax.set_xlabel("Subscribed Services Count")
    ax.set_ylabel("Churn Rate (%)")
    save_figure(fig, "services_churn_rate")


def plot_risk_segment_churn(by_risk: pd.DataFrame) -> None:
    fig, ax = plt.subplots()
    ax.bar(by_risk["risk_segment"].astype(str), by_risk["churn_rate_pct"], color=["#54a24b", "#e5ae38", "#e45756"])
    ax.set_title("Churn Rate by Risk Segment")
    ax.set_xlabel("Risk Segment")
    ax.set_ylabel("Churn Rate (%)")
    save_figure(fig, "risk_segment_churn_rate")


def plot_customer_counts(by_risk: pd.DataFrame) -> None:
    fig, ax = plt.subplots()
    ax.bar(by_risk["risk_segment"].astype(str), by_risk["customer_count"], color=["#54a24b", "#e5ae38", "#e45756"])
    ax.set_title("Customer Count by Risk Segment")
    ax.set_xlabel("Risk Segment")
    ax.set_ylabel("Number of Customers")
    save_figure(fig, "risk_segment_customer_count")


def plot_monthly_exposure(by_risk: pd.DataFrame) -> None:
    fig, ax = plt.subplots()
    ax.bar(by_risk["risk_segment"].astype(str), by_risk["monthly_charges_sum"], color=["#54a24b", "#e5ae38", "#e45756"])
    ax.set_title("Monthly Charges Exposure by Risk Segment (Churned Customers)")
    ax.set_xlabel("Risk Segment")
    ax.set_ylabel("Monthly Charges Sum (USD)")
    save_figure(fig, "risk_segment_monthly_exposure")


def main() -> None:
    """Run the customer segmentation pipeline and persist outputs."""
    logger.info("=== ChurnIQ Phase 6: Customer Segmentation ===")

    df = load_segments(SEGMENTS_DATA_PATH)

    # Segment tables.
    by_tenure = segment_by_tenure(df)
    by_charges = segment_by_monthly_charges(df)
    by_contract = segment_by_contract(df)
    by_services = segment_by_services(df)
    by_risk = segment_by_risk(df)

    # High-value customers.
    high_value = identify_high_value_customers(df)

    # Vulnerable segments.
    vulnerable = identify_vulnerable_segments(df)

    # Retention recommendations.
    recommendations = retention_recommendations(vulnerable)

    # Print actual numerical findings.
    logger.info("=== Segmentation Findings ===")
    logger.info(f"Total customers: {len(df):,}")
    logger.info(f"Overall churn rate: {100.0*(df['Churn']=='Yes').mean():.2f}%")
    logger.info("\n-- By Tenure Group --")
    for _, r in by_tenure.iterrows():
        logger.info(
            f"  {r['tenure_group']}: {int(r['customer_count']):,} customers, "
            f"{int(r['churned']):,} churned ({r['churn_rate_pct']:.2f}%), "
            f"mean monthly charges ${r['monthly_charges_mean']:.2f}"
        )
    logger.info("\n-- By Contract Type --")
    for _, r in by_contract.iterrows():
        logger.info(
            f"  {r['Contract']}: {int(r['customer_count']):,} customers, "
            f"{int(r['churned']):,} churned ({r['churn_rate_pct']:.2f}%), "
            f"mean monthly charges ${r['monthly_charges_mean']:.2f}"
        )
    logger.info("\n-- By Monthly Charges Group --")
    for _, r in by_charges.iterrows():
        logger.info(
            f"  {r['monthly_charges_group']}: {int(r['customer_count']):,} customers, "
            f"{int(r['churned']):,} churned ({r['churn_rate_pct']:.2f}%), "
            f"mean monthly charges ${r['monthly_charges_mean']:.2f}"
        )
    logger.info("\n-- By Subscribed Services --")
    for _, r in by_services.iterrows():
        logger.info(
            f"  {int(r['num_subscribed_services'])} service(s): "
            f"{int(r['customer_count']):,} customers, {int(r['churned']):,} churned "
            f"({r['churn_rate_pct']:.2f}%), mean monthly charges ${r['monthly_charges_mean']:.2f}"
        )
    logger.info("\n-- By Risk Segment --")
    for _, r in by_risk.iterrows():
        logger.info(
            f"  {r['risk_segment']}: {int(r['customer_count']):,} customers, "
            f"{int(r['churned']):,} churned ({r['churn_rate_pct']:.2f}%), "
            f"monthly exposure ${r['monthly_charges_sum']:,.2f}"
        )
    logger.info(f"\nHigh-value retained customers (>=80th pct MonthlyCharges): {len(high_value):,}")
    logger.info("\n-- Retention Recommendations --")
    for i, rec in enumerate(recommendations, 1):
        logger.info(f"  {i}. {rec}")

    # Write report.
    write_report(
        df,
        by_tenure,
        by_charges,
        by_contract,
        by_services,
        by_risk,
        high_value,
        vulnerable,
        recommendations,
        REPORT_PATH,
    )

    # Save figures.
    plot_tenure_churn(by_tenure)
    plot_contract_churn(by_contract)
    plot_charges_churn(by_charges)
    plot_services_churn(by_services)
    plot_risk_segment_churn(by_risk)
    plot_customer_counts(by_risk)
    plot_monthly_exposure(by_risk)

    logger.info("=== Customer Segmentation Complete ===")


if __name__ == "__main__":
    main()
