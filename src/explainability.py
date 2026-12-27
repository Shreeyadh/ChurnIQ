"""
Model Explainability for ChurnIQ Project - Phase 8.

Extracts LogisticRegression coefficients mapped back to transformed feature
names, identifies the strongest positive/negative associations with churn,
generates coefficient visualisations, and performs segment-wise performance
evaluation.

All explainability is computed on the held-out test set only; coefficients
come from the frozen final pipeline saved by evaluate.py.
"""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path

# Ensure the project root is importable when run as a script.
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline

from src.preprocessing import get_feature_names

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
FEATURED_DATA_PATH = PROJECT_ROOT / "data" / "processed" / "customer_segments.csv"
SPLIT_IDS_PATH = PROJECT_ROOT / "data" / "processed" / "train_test_split_ids.npy"
MODELS_DIR = PROJECT_ROOT / "models"
REPORTS_DIR = PROJECT_ROOT / "reports"
FIGURES_DIR = REPORTS_DIR / "figures" / "explainability"

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)

TARGET_COL = "Churn"
RANDOM_STATE = 42
TEST_SIZE = 0.2
TOP_N = 15  # number of strongest coefficients to visualise each way


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def load_split_ids(path: Path) -> dict:
    """Load train/test index split identifiers saved by Phase 7."""
    return np.load(path, allow_pickle=True).item()


def prepare_features(df: pd.DataFrame):
    """Prepare feature matrix, target vector, and feature-type lists."""
    X = df.drop(columns=["customerID", TARGET_COL], errors="ignore")
    y = df[TARGET_COL].map({"Yes": 1, "No": 0})
    return X, y


def extract_coefficients(pipeline: Pipeline, preprocessor) -> pd.DataFrame:
    """Extract LR coefficients mapped to transformed feature names.

    Returns a DataFrame with columns: feature, coefficient, abs_coefficient,
    direction (Positive/Negative).
    """
    from sklearn.pipeline import Pipeline

    classifier = pipeline.named_steps["classifier"]
    feature_names = get_feature_names(preprocessor)
    coefficients = classifier.coef_.ravel()
    coef_df = pd.DataFrame(
        {
            "feature": feature_names,
            "coefficient": coefficients,
        }
    )
    coef_df["abs_coefficient"] = coef_df["coefficient"].abs()
    coef_df["direction"] = np.where(
        coef_df["coefficient"] > 0, "Positive (increases churn risk)",
        "Negative (decreases churn risk)",
    )
    coef_df = coef_df.sort_values("abs_coefficient", ascending=False).reset_index(drop=True)
    return coef_df


def segment_wise_performance(X_test: pd.DataFrame, y_test, y_proba: np.ndarray,
                             threshold: float) -> pd.DataFrame:
    """Compute performance metrics within each risk_segment.

    Uses the customer_risk_score-derived risk_segment column from X_test.
    Includes sample size per segment.
    """
    if "risk_segment" not in X_test.columns:
        logger.warning("risk_segment not found in X_test; skipping segment-wise evaluation.")
        return pd.DataFrame()

    y_pred = (y_proba >= threshold).astype(int)
    rows = []
    for segment in sorted(X_test["risk_segment"].unique()):
        mask = X_test["risk_segment"] == segment
        y_seg_true = y_test[mask]
        y_seg_pred = y_pred[mask]
        y_seg_proba = y_proba[mask]
        n = int(mask.sum())
        n_churn = int(y_seg_true.sum())
        tn, fp, fn, tp = confusion_matrix(y_seg_true, y_seg_pred).ravel()
        specificity = tn / (tn + fp) if (tn + fp) > 0 else 0.0
        rows.append({
            "risk_segment": segment,
            "n_customers": n,
            "n_churners": n_churn,
            "churn_rate": n_churn / n if n > 0 else 0.0,
            "accuracy": accuracy_score(y_seg_true, y_seg_pred),
            "precision": precision_score(y_seg_true, y_seg_pred, zero_division=0),
            "recall": recall_score(y_seg_true, y_seg_pred, zero_division=0),
            "specificity": specificity,
            "f1": f1_score(y_seg_true, y_seg_pred, zero_division=0),
            "roc_auc": roc_auc_score(y_seg_true, y_seg_proba) if len(np.unique(y_seg_true)) > 1 else float("nan"),
            "avg_precision": average_precision_score(y_seg_true, y_seg_proba) if len(np.unique(y_seg_true)) > 1 else float("nan"),
            "brier_score": brier_score_loss(y_seg_true, y_seg_proba),
            "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
        })
    return pd.DataFrame(rows)


def plot_coefficients(coef_df: pd.DataFrame, path: Path, title: str):
    """Bar chart of top-N positive and top-N negative coefficients."""
    top_pos = coef_df[coef_df["coefficient"] > 0].head(TOP_N)
    top_neg = coef_df[coef_df["coefficient"] < 0].head(TOP_N)
    plot_df = pd.concat([top_neg, top_pos]).sort_values("coefficient")

    colors = ["#e45756" if c < 0 else "#4c78a8" for c in plot_df["coefficient"]]
    fig, ax = plt.subplots(figsize=(10, max(6, len(plot_df) * 0.35)))
    ax.barh(plot_df["feature"], plot_df["coefficient"], color=colors)
    ax.axvline(0, color="black", linewidth=0.8)
    ax.set_xlabel("Logistic regression coefficient")
    ax.set_title(title)
    ax.grid(axis="x", alpha=0.3)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def plot_segment_metrics(seg_df: pd.DataFrame, path: Path):
    """Bar chart of F1 and recall per risk segment, annotated with sample size."""
    if seg_df.empty:
        return
    fig, ax = plt.subplots(figsize=(8, 5))
    x = np.arange(len(seg_df))
    width = 0.35
    ax.bar(x - width / 2, seg_df["f1"], width, label="F1", color="#4c78a8")
    ax.bar(x + width / 2, seg_df["recall"], width, label="Recall", color="#f58518")
    for i, row in seg_df.iterrows():
        ax.text(i - width / 2, row["f1"] + 0.01, f"n={row['n_customers']}",
                ha="center", va="bottom", fontsize=8, rotation=0)
        ax.text(i + width / 2, row["recall"] + 0.01, f"n={row['n_customers']}",
                ha="center", va="bottom", fontsize=8, rotation=0)
    ax.set_xticks(x)
    ax.set_xticklabels(seg_df["risk_segment"])
    ax.set_xlabel("Risk segment")
    ax.set_ylabel("Score")
    ax.set_title("Segment-wise Performance (F1 and Recall) with Sample Sizes")
    ax.legend()
    ax.set_ylim(0, 1.05)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main():
    """Run the Phase 8 explainability pipeline."""
    logger.info("=== ChurnIQ Phase 8: Model Explainability ===")

    for d in [MODELS_DIR, REPORTS_DIR, FIGURES_DIR]:
        d.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    # 1. Load data and reproduce the Phase 7 split (test set only)
    # ------------------------------------------------------------------
    df = pd.read_csv(FEATURED_DATA_PATH)
    X, y = prepare_features(df)

    split_ids = load_split_ids(SPLIT_IDS_PATH)
    test_idx = split_ids["test"]
    X_test = X.loc[test_idx]
    y_test = y.loc[test_idx]
    logger.info("Test samples: %d, churn rate: %.4f", len(test_idx), y_test.mean())

    # ------------------------------------------------------------------
    # 2. Load frozen final pipeline
    # ------------------------------------------------------------------
    final_model_path = MODELS_DIR / "final_model.joblib"
    if not final_model_path.exists():
        raise FileNotFoundError(
            f"{final_model_path} not found. Run src/evaluate.py first to produce the frozen model."
        )
    pipeline = joblib.load(final_model_path)
    preprocessor = pipeline.named_steps["preprocessor"]

    # ------------------------------------------------------------------
    # 3. Coefficients with transformed feature names
    # ------------------------------------------------------------------
    coef_df = extract_coefficients(pipeline, preprocessor)
    coef_path = REPORTS_DIR / "feature_importance.csv"
    coef_df.to_csv(coef_path, index=False)
    logger.info("Feature importance saved to %s", coef_path)

    logger.info("Top 10 positive coefficients (increase churn risk):")
    for _, row in coef_df.head(10).iterrows():
        logger.info("  %s: %+.4f (%s)", row["feature"], row["coefficient"], row["direction"])

    # ------------------------------------------------------------------
    # 4. Coefficient visualisation
    # ------------------------------------------------------------------
    plot_coefficients(
        coef_df,
        FIGURES_DIR / "coefficient_plot.png",
        title="Logistic Regression Coefficients: Top Positive and Negative Associations with Churn",
    )
    logger.info("Coefficient plot saved to %s", FIGURES_DIR / "coefficient_plot.png")

    # ------------------------------------------------------------------
    # 5. Test-set predictions at selected threshold
    # ------------------------------------------------------------------
    metadata_path = MODELS_DIR / "model_metadata.json"
    with open(metadata_path) as f:
        metadata = json.load(f)
    threshold = metadata["threshold"]
    logger.info("Selected threshold from metadata: %.4f", threshold)

    test_proba = pipeline.predict_proba(X_test)[:, 1]
    y_pred = (test_proba >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_test.values, y_pred).ravel()
    specificity = tn / (tn + fp) if (tn + fp) > 0 else 0.0

    test_metrics = {
        "threshold": threshold,
        "accuracy": accuracy_score(y_test.values, y_pred),
        "precision": precision_score(y_test.values, y_pred, zero_division=0),
        "recall": recall_score(y_test.values, y_pred, zero_division=0),
        "specificity": specificity,
        "f1": f1_score(y_test.values, y_pred, zero_division=0),
        "roc_auc": roc_auc_score(y_test.values, test_proba),
        "avg_precision": average_precision_score(y_test.values, test_proba),
        "brier_score": brier_score_loss(y_test.values, test_proba),
        "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
    }
    logger.info("Test-set metrics at threshold %.3f:", threshold)
    for k, v in test_metrics.items():
        logger.info("  %s: %s", k, v)

    # ------------------------------------------------------------------
    # 6. Segment-wise performance with sample sizes
    # ------------------------------------------------------------------
    seg_df = segment_wise_performance(X_test, y_test.values, test_proba, threshold)
    if not seg_df.empty:
        seg_path = REPORTS_DIR / "segment_performance.csv"
        seg_df.to_csv(seg_path, index=False)
        logger.info("Segment-wise performance saved to %s", seg_path)
        logger.info("Segment-wise table:")
        for _, row in seg_df.iterrows():
            logger.info(
                "  segment=%s n=%d churn_rate=%.3f f1=%.3f recall=%.3f precision=%.3f roc_auc=%s",
                row["risk_segment"], row["n_customers"], row["churn_rate"],
                row["f1"], row["recall"], row["precision"],
                "nan" if pd.isna(row["roc_auc"]) else f"{row['roc_auc']:.3f}",
            )
        plot_segment_metrics(seg_df, FIGURES_DIR / "segment_performance.png")
        logger.info("Segment performance plot saved to %s", FIGURES_DIR / "segment_performance.png")

    # ------------------------------------------------------------------
    # 7. Save limitations summary (text)
    # ------------------------------------------------------------------
    limitations_path = REPORTS_DIR / "explainability_limitations.md"
    with open(limitations_path, "w") as f:
        f.write("# Explainability Limitations\n\n")
        f.write("## Coefficient interpretation\n\n")
        f.write("- Logistic regression coefficients reflect associations in this dataset, not causal effects. "
                "A positive coefficient means the feature is associated with higher predicted churn probability, "
                "not that changing the feature would cause churn.\n\n")
        f.write("- Features are transformed by the preprocessing pipeline (standard scaling for numeric, "
                "one-hot encoding for categorical). Coefficients are on the transformed scale and are not directly "
                "comparable across raw feature units.\n\n")
        f.write("- Coefficients from a regularised model (LogisticRegression with class_weight='balanced') "
                "are shrunk toward zero; the magnitude reflects the model's weighting, not a pure effect size.\n\n")
        f.write("## Correlated features\n\n")
        f.write("- Many telco features are correlated (e.g., Contract type with PaymentMethod, InternetService "
                "with OnlineSecurity/TechSupport/DeviceProtection). When features are correlated, the model may "
                "split credit between them, making individual coefficients unstable and hard to interpret. "
                "The sign and magnitude of a coefficient can change if a correlated feature is added or removed.\n\n")
        f.write("- Do not infer that one feature is 'more important' than another solely from coefficient magnitude "
                "when features are correlated.\n\n")
        f.write("## No causal claims\n\n")
        f.write("- This is an observational, associative model. No causal claims are made about any feature. "
                "Retention actions based on these associations should be treated as hypotheses to test, not guarantees.\n\n")
        f.write("## Segment-wise results\n\n")
        f.write("- Segment-wise metrics are computed on the held-out test set. Small segments have wide confidence "
                "intervals; interpret segment differences with caution, especially for the 'Low' risk segment "
                "which contains few churners.\n")
    logger.info("Limitations note saved to %s", limitations_path)

    logger.info("=== Phase 8 Explainability Complete ===")


if __name__ == "__main__":
    main()
