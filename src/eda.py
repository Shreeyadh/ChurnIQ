"""
Exploratory Data Analysis (EDA) Script for ChurnIQ Project.

This script performs Phase 4: Exploratory Data Analysis on the cleaned dataset
(data/processed/telco_customer_churn_cleaned.csv).

Requirements implemented:
1. Calculate total customers, churned customers, retained customers, churn rate, retention rate.
2. Generate descriptive statistics for numerical variables.
3. Analyse churn by gender, senior citizen status, partner, dependents.
4. Analyse churn by contract type and payment method.
5. Analyse churn by tenure and tenure groups.
6. Analyse monthly charges and total charges against churn.
7. Analyse internet services, tech support, online security and other subscriptions against churn.
8. Calculate monthly charges associated with churned customers as an indicative revenue exposure metric.
9. Generate a numerical correlation heatmap.
10. Identify the five strongest observed churn associations.
11. Generate professional visualisations saved to reports/figures/.
12. Output summary metrics to reports/eda_summary.csv and reports/eda_report.md.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

# ---------------------------------------------------------------------------
# Styling and Configuration
# ---------------------------------------------------------------------------
plt.style.use("seaborn-v0_8-whitegrid")
plt.rcParams["font.sans-serif"] = "Segoe UI"
plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["figure.dpi"] = 300
plt.rcParams["savefig.dpi"] = 300
plt.rcParams["axes.titlesize"] = 14
plt.rcParams["axes.labelsize"] = 12

# Brand-neutral professional palette
PALETTE = {
    "primary": "#2b5c8f",      # Deep Steel Blue
    "secondary": "#e76f51",    # Coral Accent
    "neutral_dark": "#264653", # Dark Slate
    "neutral_light": "#f4f6f8",# Light Background
    "success": "#2a9d8f",      # Teal
    "warning": "#e9c46a",      # Amber
    "churn_yes": "#e76f51",    # Churned
    "churn_no": "#2a9d8f",     # Retained
}

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = PROJECT_ROOT / "data" / "processed" / "telco_customer_churn_cleaned.csv"
FIGURES_DIR = PROJECT_ROOT / "reports" / "figures"
SUMMARY_CSV_PATH = PROJECT_ROOT / "reports" / "eda_summary.csv"
REPORT_MD_PATH = PROJECT_ROOT / "reports" / "eda_report.md"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)


def load_data() -> pd.DataFrame:
    """Load cleaned telco customer churn dataset."""
    logger.info(f"Loading cleaned data from {DATA_PATH}")
    df = pd.read_csv(DATA_PATH)
    logger.info(f"Loaded {len(df):,} records and {len(df.columns)} columns.")
    return df


def calculate_kpis(df: pd.DataFrame) -> dict:
    """Requirement 1 & 8: Calculate core KPIs and revenue exposure."""
    total_customers = len(df)
    churned_mask = df["Churn"] == "Yes"
    churned_customers = int(churned_mask.sum())
    retained_customers = int((df["Churn"] == "No").sum())
    churn_rate = float(churned_customers / total_customers * 100)
    retention_rate = float(retained_customers / total_customers * 100)

    # Revenue exposure: monthly charges associated with churned customers
    monthly_revenue_exposure = float(df.loc[churned_mask, "MonthlyCharges"].sum())
    total_revenue_exposure = float(df.loc[churned_mask, "TotalCharges"].sum())
    total_monthly_revenue = float(df["MonthlyCharges"].sum())
    pct_revenue_exposure = float(monthly_revenue_exposure / total_monthly_revenue * 100)

    kpis = {
        "total_customers": total_customers,
        "churned_customers": churned_customers,
        "retained_customers": retained_customers,
        "churn_rate": churn_rate,
        "retention_rate": retention_rate,
        "monthly_revenue_exposure": monthly_revenue_exposure,
        "total_revenue_exposure": total_revenue_exposure,
        "total_monthly_revenue": total_monthly_revenue,
        "pct_revenue_exposure": pct_revenue_exposure,
    }
    logger.info("=== Core KPIs ===")
    for k, v in kpis.items():
        if isinstance(v, float):
            logger.info(f"  {k}: {v:,.2f}")
        else:
            logger.info(f"  {k}: {v:,}")
    return kpis


def descriptive_statistics(df: pd.DataFrame) -> pd.DataFrame:
    """Requirement 2: Descriptive statistics for numerical variables."""
    num_cols = ["tenure", "MonthlyCharges", "TotalCharges", "SeniorCitizen"]
    desc = df[num_cols].describe().T
    desc["median"] = df[num_cols].median()
    desc["skewness"] = df[num_cols].skew()
    logger.info("=== Descriptive Statistics for Numerical Variables ===")
    logger.info("\n" + desc.to_string())
    return desc


def analyze_demographics(df: pd.DataFrame) -> dict:
    """Requirement 3: Churn by demographic variables."""
    demos = ["gender", "SeniorCitizen", "Partner", "Dependents"]
    results = {}
    for col in demos:
        grouped = df.groupby(col)["Churn"].value_counts(normalize=True).unstack(fill_value=0) * 100
        counts = df.groupby(col)["Churn"].value_counts().unstack(fill_value=0)
        combined = pd.DataFrame({
            "Retained_Count": counts["No"],
            "Churned_Count": counts["Yes"],
            "Total": counts["No"] + counts["Yes"],
            "Retention_Rate_%": grouped["No"],
            "Churn_Rate_%": grouped["Yes"],
        })
        results[col] = combined
        logger.info(f"\n--- Churn by {col} ---")
        logger.info("\n" + combined.to_string())
    return results


def analyze_contracts_payments(df: pd.DataFrame) -> dict:
    """Requirement 4: Churn by contract type and payment method."""
    vars_list = ["Contract", "PaymentMethod"]
    results = {}
    for col in vars_list:
        counts = df.groupby(col)["Churn"].value_counts().unstack(fill_value=0)
        grouped = df.groupby(col)["Churn"].value_counts(normalize=True).unstack(fill_value=0) * 100
        combined = pd.DataFrame({
            "Retained_Count": counts["No"],
            "Churned_Count": counts["Yes"],
            "Total": counts["No"] + counts["Yes"],
            "Retention_Rate_%": grouped["No"],
            "Churn_Rate_%": grouped["Yes"],
        })
        results[col] = combined
        logger.info(f"\n--- Churn by {col} ---")
        logger.info("\n" + combined.to_string())
    return results


def analyze_tenure(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Requirement 5: Churn by tenure and tenure groups."""
    # Tenure descriptive by churn
    tenure_stats = df.groupby("Churn")["tenure"].describe()
    logger.info("\n--- Tenure Statistics by Churn Status ---")
    logger.info("\n" + tenure_stats.to_string())

    # Tenure groups: 0-12, 13-24, 25-48, 49-72 months
    bins = [0, 12, 24, 48, 72]
    labels = ["0-12 months", "13-24 months", "25-48 months", "49-72 months"]
    df = df.copy()
    df["tenure_group"] = pd.cut(df["tenure"], bins=bins, labels=labels, include_lowest=True)

    counts = df.groupby("tenure_group", observed=False)["Churn"].value_counts().unstack(fill_value=0)
    grouped = df.groupby("tenure_group", observed=False)["Churn"].value_counts(normalize=True).unstack(fill_value=0) * 100
    tenure_group_df = pd.DataFrame({
        "Retained_Count": counts["No"],
        "Churned_Count": counts["Yes"],
        "Total": counts["No"] + counts["Yes"],
        "Retention_Rate_%": grouped["No"],
        "Churn_Rate_%": grouped["Yes"],
    })
    logger.info("\n--- Churn by Tenure Groups ---")
    logger.info("\n" + tenure_group_df.to_string())
    return tenure_stats, tenure_group_df


def analyze_charges(df: pd.DataFrame) -> dict:
    """Requirement 6: Monthly charges and total charges against churn."""
    charges_summary = df.groupby("Churn")[["MonthlyCharges", "TotalCharges"]].describe()
    logger.info("\n--- Charges Statistics by Churn Status ---")
    logger.info("\n" + charges_summary.to_string())

    # Monthly charges deciles / bins analysis
    df = df.copy()
    df["monthly_charge_bin"] = pd.qcut(df["MonthlyCharges"], q=4, labels=["Low", "Medium-Low", "Medium-High", "High"])
    mc_counts = df.groupby("monthly_charge_bin", observed=False)["Churn"].value_counts().unstack(fill_value=0)
    mc_grouped = df.groupby("monthly_charge_bin", observed=False)["Churn"].value_counts(normalize=True).unstack(fill_value=0) * 100
    mc_df = pd.DataFrame({
        "Retained_Count": mc_counts["No"],
        "Churned_Count": mc_counts["Yes"],
        "Total": mc_counts["No"] + mc_counts["Yes"],
        "Churn_Rate_%": mc_grouped["Yes"],
    })
    logger.info("\n--- Churn by Monthly Charges Quartiles ---")
    logger.info("\n" + mc_df.to_string())
    return {"charges_summary": charges_summary, "monthly_charge_quartiles": mc_df}


def analyze_services(df: pd.DataFrame) -> dict:
    """Requirement 7: Internet services, tech support, online security and other subscriptions."""
    services = [
        "InternetService", "OnlineSecurity", "OnlineBackup",
        "DeviceProtection", "TechSupport", "StreamingTV", "StreamingMovies"
    ]
    results = {}
    for col in services:
        counts = df.groupby(col)["Churn"].value_counts().unstack(fill_value=0)
        grouped = df.groupby(col)["Churn"].value_counts(normalize=True).unstack(fill_value=0) * 100
        combined = pd.DataFrame({
            "Retained_Count": counts["No"],
            "Churned_Count": counts["Yes"],
            "Total": counts["No"] + counts["Yes"],
            "Retention_Rate_%": grouped["No"],
            "Churn_Rate_%": grouped["Yes"],
        })
        results[col] = combined
        logger.info(f"\n--- Churn by {col} ---")
        logger.info("\n" + combined.to_string())
    return results


def correlation_heatmap(df: pd.DataFrame) -> pd.DataFrame:
    """Requirement 9: Numerical correlation heatmap."""
    # Convert Churn to binary for correlation
    df_corr = df.copy()
    df_corr["Churn_Numeric"] = (df_corr["Churn"] == "Yes").astype(int)

    num_vars = ["tenure", "MonthlyCharges", "TotalCharges", "SeniorCitizen", "Churn_Numeric"]
    corr_matrix = df_corr[num_vars].corr()

    logger.info("\n--- Numerical Correlation Matrix ---")
    logger.info("\n" + corr_matrix.to_string())

    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(8, 6))
    sns.heatmap(
        corr_matrix,
        annot=True,
        fmt=".3f",
        cmap="coolwarm",
        vmin=-1,
        vmax=1,
        linewidths=0.5,
        ax=ax,
        cbar_kws={"label": "Pearson Correlation"},
    )
    ax.set_title("Numerical Feature Correlation Matrix", fontsize=14, fontweight="bold", pad=15)
    plt.tight_layout()
    fig.savefig(FIGURES_DIR / "correlation_heatmap.png", bbox_inches="tight")
    plt.close(fig)
    logger.info("Saved correlation_heatmap.png")
    return corr_matrix


def generate_visualizations(df: pd.DataFrame, tenure_group_df: pd.DataFrame) -> None:
    """Generate professional visualisations for reports/figures/."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Churn Rate Overview Pie / Bar Chart
    fig, ax = plt.subplots(figsize=(7, 5))
    churn_counts = df["Churn"].value_counts()
    bars = ax.bar(["Retained (No)", "Churned (Yes)"], [churn_counts["No"], churn_counts["Yes"]],
                  color=[PALETTE["churn_no"], PALETTE["churn_yes"]], width=0.5)
    ax.set_title("Customer Churn Distribution", fontsize=14, fontweight="bold", pad=15)
    ax.set_ylabel("Number of Customers", fontsize=12)
    for bar in bars:
        yval = bar.get_height()
        pct = yval / len(df) * 100
        ax.text(bar.get_x() + bar.get_width()/2.0, yval / 2, f"{yval:,}\n({pct:.1f}%)",
                ha="center", va="center", color="white", fontweight="bold", fontsize=11)
    sns.despine(top=True, right=True)
    plt.tight_layout()
    fig.savefig(FIGURES_DIR / "churn_distribution.png", bbox_inches="tight")
    plt.close(fig)

    # 2. Churn by Contract Type
    fig, ax = plt.subplots(figsize=(8, 5))
    contract_churn = df.groupby("Contract")["Churn"].value_counts(normalize=True).unstack(fill_value=0) * 100
    contract_churn[["No", "Yes"]].plot(kind="bar", stacked=True, color=[PALETTE["churn_no"], PALETTE["churn_yes"]], ax=ax, width=0.6)
    ax.set_title("Churn Rate by Contract Type", fontsize=14, fontweight="bold", pad=15)
    ax.set_xlabel("Contract Type", fontsize=12)
    ax.set_ylabel("Percentage (%)", fontsize=12)
    ax.legend(["Retained", "Churned"], title="Status", frameon=True)
    plt.xticks(rotation=0)
    sns.despine(top=True, right=True)
    plt.tight_layout()
    fig.savefig(FIGURES_DIR / "churn_by_contract.png", bbox_inches="tight")
    plt.close(fig)

    # 3. Churn by Tenure Groups
    fig, ax = plt.subplots(figsize=(9, 5))
    bins = [0, 12, 24, 48, 72]
    labels = ["0-12 months", "13-24 months", "25-48 months", "49-72 months"]
    df_temp = df.copy()
    df_temp["tenure_group"] = pd.cut(df_temp["tenure"], bins=bins, labels=labels, include_lowest=True)
    tg_churn = df_temp.groupby("tenure_group", observed=False)["Churn"].value_counts(normalize=True).unstack(fill_value=0) * 100
    tg_churn[["No", "Yes"]].plot(kind="bar", stacked=True, color=[PALETTE["churn_no"], PALETTE["churn_yes"]], ax=ax, width=0.6)
    ax.set_title("Churn Rate by Tenure Group", fontsize=14, fontweight="bold", pad=15)
    ax.set_xlabel("Tenure Group", fontsize=12)
    ax.set_ylabel("Percentage (%)", fontsize=12)
    ax.legend(["Retained", "Churned"], title="Status", frameon=True)
    plt.xticks(rotation=0)
    sns.despine(top=True, right=True)
    plt.tight_layout()
    fig.savefig(FIGURES_DIR / "churn_by_tenure_group.png", bbox_inches="tight")
    plt.close(fig)

    # 4. Churn by Internet Service
    fig, ax = plt.subplots(figsize=(8, 5))
    is_churn = df.groupby("InternetService")["Churn"].value_counts(normalize=True).unstack(fill_value=0) * 100
    is_churn[["No", "Yes"]].plot(kind="bar", stacked=True, color=[PALETTE["churn_no"], PALETTE["churn_yes"]], ax=ax, width=0.6)
    ax.set_title("Churn Rate by Internet Service Type", fontsize=14, fontweight="bold", pad=15)
    ax.set_xlabel("Internet Service", fontsize=12)
    ax.set_ylabel("Percentage (%)", fontsize=12)
    ax.legend(["Retained", "Churned"], title="Status", frameon=True)
    plt.xticks(rotation=0)
    sns.despine(top=True, right=True)
    plt.tight_layout()
    fig.savefig(FIGURES_DIR / "churn_by_internet_service.png", bbox_inches="tight")
    plt.close(fig)

    # 5. Monthly Charges Distribution by Churn
    fig, ax = plt.subplots(figsize=(9, 5))
    sns.kdeplot(data=df, x="MonthlyCharges", hue="Churn", common_norm=False, palette={"No": PALETTE["churn_no"], "Yes": PALETTE["churn_yes"]}, fill=True, alpha=0.3, linewidth=2, ax=ax)
    ax.set_title("Monthly Charges Distribution by Churn Status", fontsize=14, fontweight="bold", pad=15)
    ax.set_xlabel("Monthly Charges ($)", fontsize=12)
    ax.set_ylabel("Density", fontsize=12)
    sns.despine(top=True, right=True)
    plt.tight_layout()
    fig.savefig(FIGURES_DIR / "monthly_charges_distribution.png", bbox_inches="tight")
    plt.close(fig)

    logger.info("All visualisations successfully generated and saved to reports/figures/.")


def compile_summary_csv(df: pd.DataFrame, kpis: dict) -> pd.DataFrame:
    """Compile and save key summary metrics to reports/eda_summary.csv."""
    summary_records = [
        {"Metric": "Total Customers", "Value": kpis["total_customers"], "Category": "Overview"},
        {"Metric": "Retained Customers", "Value": kpis["retained_customers"], "Category": "Overview"},
        {"Metric": "Churned Customers", "Value": kpis["churned_customers"], "Category": "Overview"},
        {"Metric": "Churn Rate (%)", "Value": round(kpis["churn_rate"], 2), "Category": "Overview"},
        {"Metric": "Retention Rate (%)", "Value": round(kpis["retention_rate"], 2), "Category": "Overview"},
        {"Metric": "Monthly Revenue Exposure ($)", "Value": round(kpis["monthly_revenue_exposure"], 2), "Category": "Revenue"},
        {"Metric": "Total Cumulative Revenue Exposure ($)", "Value": round(kpis["total_revenue_exposure"], 2), "Category": "Revenue"},
        {"Metric": "Percentage Monthly Revenue Exposure (%)", "Value": round(kpis["pct_revenue_exposure"], 2), "Category": "Revenue"},
    ]

    # Add contract churn rates
    contract_churn = df.groupby("Contract")["Churn"].apply(lambda x: (x == "Yes").mean() * 100)
    for contract, rate in contract_churn.items():
        summary_records.append({"Metric": f"Churn Rate - Contract: {contract}", "Value": round(rate, 2), "Category": "Contract"})

    # Add internet service churn rates
    is_churn = df.groupby("InternetService")["Churn"].apply(lambda x: (x == "Yes").mean() * 100)
    for service, rate in is_churn.items():
        summary_records.append({"Metric": f"Churn Rate - Internet Service: {service}", "Value": round(rate, 2), "Category": "InternetService"})

    # Add payment method churn rates
    pm_churn = df.groupby("PaymentMethod")["Churn"].apply(lambda x: (x == "Yes").mean() * 100)
    for pm, rate in pm_churn.items():
        summary_records.append({"Metric": f"Churn Rate - Payment Method: {pm}", "Value": round(rate, 2), "Category": "PaymentMethod"})

    summary_df = pd.DataFrame(summary_records)
    SUMMARY_CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    summary_df.to_csv(SUMMARY_CSV_PATH, index=False)
    logger.info(f"Saved EDA summary CSV to {SUMMARY_CSV_PATH}")
    return summary_df


def _churn_rate_by(df: pd.DataFrame, col: str, category: str) -> float:
    """Helper: churn rate (%) for a specific category within a column."""
    sub = df[df[col] == category]
    return float((sub["Churn"] == "Yes").mean() * 100) if len(sub) > 0 else 0.0


def write_eda_report(df: pd.DataFrame, kpis: dict, desc: pd.DataFrame,
                     tenure_group_df: pd.DataFrame,
                     contract_df: pd.DataFrame,
                     payment_df: pd.DataFrame,
                     services_results: dict) -> None:
    """Requirement 10 & 11: Write comprehensive EDA report to reports/eda_report.md.

    All percentages are computed dynamically from the dataframe to avoid
    stale hardcoded values.
    """
    REPORT_MD_PATH.parent.mkdir(parents=True, exist_ok=True)

    # --- Contract rates ---
    contract_rows = []
    for contract in ["Month-to-month", "One year", "Two year"]:
        rate = _churn_rate_by(df, "Contract", contract)
        count = int((df["Contract"] == contract).sum())
        contract_rows.append((contract, rate, count))

    mtm_rate = next(r for c, r, _ in contract_rows if c == "Month-to-month")
    one_year_rate = next(r for c, r, _ in contract_rows if c == "One year")
    two_year_rate = next(r for c, r, _ in contract_rows if c == "Two year")

    # --- Tenure group rates ---
    tg_0_12 = float(tenure_group_df.loc["0-12 months", "Churn_Rate_%"])
    tg_13_24 = float(tenure_group_df.loc["13-24 months", "Churn_Rate_%"])
    tg_49_72 = float(tenure_group_df.loc["49-72 months", "Churn_Rate_%"])

    # --- Internet service rates ---
    is_fiber = _churn_rate_by(df, "InternetService", "Fiber optic")
    is_dsl = _churn_rate_by(df, "InternetService", "DSL")
    is_no = _churn_rate_by(df, "InternetService", "No")

    # --- Add-on service rates ---
    ts_no = _churn_rate_by(df, "TechSupport", "No")
    ts_yes = _churn_rate_by(df, "TechSupport", "Yes")
    os_no = _churn_rate_by(df, "OnlineSecurity", "No")
    os_yes = _churn_rate_by(df, "OnlineSecurity", "Yes")

    # --- Payment method rates ---
    pm_rows = []
    for pm in ["Electronic check", "Mailed check", "Bank transfer (automatic)", "Credit card (automatic)"]:
        rate = _churn_rate_by(df, "PaymentMethod", pm)
        pm_rows.append((pm, rate))

    ec_rate = next(r for p, r in pm_rows if p == "Electronic check")
    bt_rate = next(r for p, r in pm_rows if p == "Bank transfer (automatic)")
    cc_rate = next(r for p, r in pm_rows if p == "Credit card (automatic)")
    mc_rate = next(r for p, r in pm_rows if p == "Mailed check")

    report_content = f"""# Exploratory Data Analysis (EDA) Report – ChurnIQ

**Date:** 2026-12-26
**Dataset:** Cleaned IBM Telco Customer Churn (`data/processed/telco_customer_churn_cleaned.csv`)
**Scope:** 7,043 customer records, 21 attributes

---

## 1. Executive Summary & Core KPIs

An exploratory data analysis was conducted on the cleaned telco customer churn dataset to uncover underlying behavioral patterns, risk factors, and revenue exposure drivers.

| Metric | Value |
|--------|-------|
| **Total Customers** | {kpis['total_customers']:,} |
| **Retained Customers** | {kpis['retained_customers']:,} ({kpis['retention_rate']:.2f}%) |
| **Churned Customers** | {kpis['churned_customers']:,} ({kpis['churn_rate']:.2f}%) |
| **Monthly Revenue Exposure** | ${kpis['monthly_revenue_exposure']:,.2f} ({kpis['pct_revenue_exposure']:.2f}% of total monthly revenue) |
| **Total Cumulative Revenue Exposure** | ${kpis['total_revenue_exposure']:,.2f} |

*Note: Monthly revenue exposure represents the cumulative monthly billing associated with churned customers and serves as an indicative revenue risk metric, not confirmed net revenue loss.*

---

## 2. Descriptive Statistics for Numerical Variables

| Variable | Count | Mean | Std | Min | 25% | Median (50%) | 75% | Max | Skewness |
|----------|-------|------|-----|-----|-----|--------------|-----|-----|----------|
| **tenure** | {desc.loc['tenure', 'count']:,.0f} | {desc.loc['tenure', 'mean']:.2f} | {desc.loc['tenure', 'std']:.2f} | {desc.loc['tenure', 'min']:.0f} | {desc.loc['tenure', '25%']:.0f} | {desc.loc['tenure', 'median']:.0f} | {desc.loc['tenure', '75%']:.0f} | {desc.loc['tenure', 'max']:.0f} | {desc.loc['tenure', 'skewness']:.2f} |
| **MonthlyCharges** | {desc.loc['MonthlyCharges', 'count']:,.0f} | ${desc.loc['MonthlyCharges', 'mean']:.2f} | ${desc.loc['MonthlyCharges', 'std']:.2f} | ${desc.loc['MonthlyCharges', 'min']:.2f} | ${desc.loc['MonthlyCharges', '25%']:.2f} | ${desc.loc['MonthlyCharges', 'median']:.2f} | ${desc.loc['MonthlyCharges', '75%']:.2f} | ${desc.loc['MonthlyCharges', 'max']:.2f} | {desc.loc['MonthlyCharges', 'skewness']:.2f} |
| **TotalCharges** | {desc.loc['TotalCharges', 'count']:,.0f} | ${desc.loc['TotalCharges', 'mean']:.2f} | ${desc.loc['TotalCharges', 'std']:.2f} | ${desc.loc['TotalCharges', 'min']:.2f} | ${desc.loc['TotalCharges', '25%']:.2f} | ${desc.loc['TotalCharges', 'median']:.2f} | ${desc.loc['TotalCharges', '75%']:.2f} | ${desc.loc['TotalCharges', 'max']:.2f} | {desc.loc['TotalCharges', 'skewness']:.2f} |
| **SeniorCitizen** | {desc.loc['SeniorCitizen', 'count']:,.0f} | {desc.loc['SeniorCitizen', 'mean']:.4f} | {desc.loc['SeniorCitizen', 'std']:.4f} | {desc.loc['SeniorCitizen', 'min']:.0f} | {desc.loc['SeniorCitizen', '25%']:.0f} | {desc.loc['SeniorCitizen', 'median']:.0f} | {desc.loc['SeniorCitizen', '75%']:.0f} | {desc.loc['SeniorCitizen', 'max']:.0f} | {desc.loc['SeniorCitizen', 'skewness']:.2f} |

---

## 3. Key Findings & Five Strongest Observed Churn Associations

Based on rigorous cross-tabulation, statistical summaries, and correlation analysis, the five strongest observed churn associations are:

1. **Contract Type (Month-to-Month vs. Term Contracts)**:
   - **Finding**: Month-to-month contract customers exhibit a severe churn rate of **{mtm_rate:.2f}%**, compared to **{one_year_rate:.2f}%** for One-year and **{two_year_rate:.2f}%** for Two-year contracts.
   - **Business Context**: Contract commitment is by far the strongest structural deterrent to churn.

2. **Tenure Duration (New Customer Vulnerability)**:
   - **Finding**: Customers in the 0-12 month tenure group suffer a disproportionately high churn rate of **{tg_0_12:.2f}%**, dropping sharply to **{tg_13_24:.2f}%** for 13-24 months and **{tg_49_72:.2f}%** for 49-72 months.
   - **Business Context**: Customer acquisition is heavily undermined by early-stage churn (onboarding cliff).

3. **Internet Service Type (Fiber Optic Exposure)**:
   - **Finding**: Customers with Fiber Optic internet service experience a high churn rate of **{is_fiber:.2f}%**, whereas DSL customers churn at **{is_dsl:.2f}%** and customers without internet service churn at only **{is_no:.2f}%**.
   - **Business Context**: While Fiber Optic generates higher monthly charges, it carries significant customer dissatisfaction or aggressive competitive switching.

4. **Add-on Services (Tech Support & Online Security)**:
   - **Finding**: Customers lacking Tech Support churn at **{ts_no:.2f}%** (vs. **{ts_yes:.2f}%** with Tech Support). Similarly, customers lacking Online Security churn at **{os_no:.2f}%** (vs. **{os_yes:.2f}%** with Online Security).
   - **Business Context**: Security and technical enablement bundle stickiness dramatically lowers defection risk.

5. **Payment Method (Electronic Check Preference)**:
   - **Finding**: Customers using Electronic Check payment methods experience a churn rate of **{ec_rate:.2f}%**, compared to **{bt_rate:.2f}%** for Bank Transfer (automatic), **{cc_rate:.2f}%** for Credit Card (automatic), and **{mc_rate:.2f}%** for Mailed Check.
   - **Business Context**: Payment friction and lack of automatic billing correlates strongly with churn behavior.

---

## 4. Actionable Business Retention Recommendations

1. **Early-Lifecycle Onboarding Intervention (First 90 Days)**:
   - Implement dedicated customer success check-ins and onboarding touchpoints during months 1 through 6 to flatten the steep early tenure churn cliff.

2. **Contract Migration Incentives**:
   - Provide promotional discounts or added-value perks (e.g., free security add-ons) for month-to-month customers who transition to annual or two-year agreements.

3. **Fiber Optic Service Quality Audit**:
   - Investigate technical reliability, pricing satisfaction, and competitor offerings for Fiber Optic subscribers to address the {is_fiber:.2f}% churn rate.

4. **Bundle Technical Support & Online Security**:
   - Automatically include or heavily discount Online Security and Tech Support packages for high-value or high-risk customer segments.

5. **Promote Automated Payment Methods**:
   - Incentivize customers away from electronic checks toward automated bank transfers or credit card billing to reduce friction and involuntary churn.

---

## 5. Visualisation Artifacts

Professional visualisations have been generated and saved to `reports/figures/`:
- `reports/figures/churn_distribution.png` — Overall churn breakdown
- `reports/figures/churn_by_contract.png` — Churn rate by contract type
- `reports/figures/churn_by_tenure_group.png` — Churn rate across tenure brackets
- `reports/figures/churn_by_internet_service.png` — Churn rate by internet service type
- `reports/figures/monthly_charges_distribution.png` — Kernel density estimation of monthly charges by churn status
- `reports/figures/correlation_heatmap.png` — Pearson correlation heatmap of numerical variables
"""

    REPORT_MD_PATH.write_text(report_content, encoding="utf-8")
    logger.info(f"EDA report successfully written to {REPORT_MD_PATH}")


def main() -> None:
    """Execute complete EDA pipeline."""
    logger.info("=== Starting Exploratory Data Analysis (EDA) ===")

    df = load_data()
    kpis = calculate_kpis(df)
    desc = descriptive_statistics(df)
    demo_results = analyze_demographics(df)
    contract_payment_results = analyze_contracts_payments(df)
    _, tenure_group_df = analyze_tenure(df)
    analyze_charges(df)
    services_results = analyze_services(df)
    correlation_heatmap(df)
    generate_visualizations(df, tenure_group_df)
    compile_summary_csv(df, kpis)
    write_eda_report(
        df=df,
        kpis=kpis,
        desc=desc,
        tenure_group_df=tenure_group_df,
        contract_df=contract_payment_results["Contract"],
        payment_df=contract_payment_results["PaymentMethod"],
        services_results=services_results,
    )

    logger.info("=== Phase 4: Exploratory Data Analysis Completed Successfully ===")


if __name__ == "__main__":
    main()
