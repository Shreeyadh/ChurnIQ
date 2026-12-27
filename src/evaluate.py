"""
Model Evaluation for ChurnIQ Project - Phase 8.

This script performs limited Logistic Regression hyperparameter tuning on the
training data only, selects a classification threshold from out-of-fold
training predictions, freezes the final configuration, and evaluates the
selected model on the original held-out test set.

All tuning and threshold decisions are made exclusively using training data.
The held-out test set is accessed exactly once, after the model and threshold
are frozen, and the model/threshold are never modified based on test results.

Outputs:
- reports/test_metrics.csv — test-set metrics at 0.5 and selected threshold
- reports/threshold_analysis.csv — precision/recall/F1 across thresholds
- reports/figures/evaluation/ — evaluation charts
- models/final_model.joblib — refitted final pipeline on full training data
- models/model_metadata.json — final configuration and threshold metadata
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
from sklearn.calibration import CalibrationDisplay
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    classification_report,
    confusion_matrix,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
    f1_score,
)
from sklearn.model_selection import (
    StratifiedKFold,
    cross_val_predict,
    cross_validate,
    train_test_split,
)
from sklearn.pipeline import Pipeline

from src.preprocessing import build_preprocessor, get_feature_names

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
FEATURED_DATA_PATH = PROJECT_ROOT / "data" / "processed" / "customer_segments.csv"
SPLIT_IDS_PATH = PROJECT_ROOT / "data" / "processed" / "train_test_split_ids.npy"
MODELS_DIR = PROJECT_ROOT / "models"
REPORTS_DIR = PROJECT_ROOT / "reports"
FIGURES_DIR = REPORTS_DIR / "figures" / "evaluation"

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
CV_SPLITS = 5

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
    numeric_features = X.select_dtypes(include=["int64", "float64"]).columns.tolist()
    categorical_features = X.select_dtypes(include=["object", "category"]).columns.tolist()
    return X, y, numeric_features, categorical_features


def tune_logistic_regression(X_train, y_train, numeric_features, categorical_features):
    """Tune LogisticRegression C and solver using training data only.

    Uses 5-fold stratified cross-validation with Average Precision as the
    primary metric. Returns the best configuration and a results DataFrame.
    """
    preprocessor = build_preprocessor(numeric_features, categorical_features)
    cv = StratifiedKFold(n_splits=CV_SPLITS, shuffle=True, random_state=RANDOM_STATE)
    scoring = ["average_precision", "roc_auc", "f1", "precision", "recall"]

    param_grid = [
        {"C": 0.01, "solver": "liblinear"},
        {"C": 0.1, "solver": "liblinear"},
        {"C": 1.0, "solver": "liblinear"},
        {"C": 10.0, "solver": "liblinear"},
        {"C": 0.01, "solver": "lbfgs"},
        {"C": 0.1, "solver": "lbfgs"},
        {"C": 1.0, "solver": "lbfgs"},
        {"C": 10.0, "solver": "lbfgs"},
    ]

    results = []
    best = None
    best_score = -np.inf

    for params in param_grid:
        model = LogisticRegression(
            max_iter=1000,
            random_state=RANDOM_STATE,
            class_weight="balanced",
            **params,
        )
        pipeline = Pipeline(
            steps=[("preprocessor", preprocessor), ("classifier", model)]
        )
        cv_results = cross_validate(
            pipeline,
            X_train,
            y_train,
            cv=cv,
            scoring=scoring,
            return_train_score=False,
            n_jobs=-1,
        )
        mean_ap = np.mean(cv_results["test_average_precision"])
        row = {
            "C": params["C"],
            "solver": params["solver"],
            "class_weight": "balanced",
            "max_iter": 1000,
            "mean_avg_precision": mean_ap,
            "std_avg_precision": np.std(cv_results["test_average_precision"]),
            "mean_roc_auc": np.mean(cv_results["test_roc_auc"]),
            "mean_f1": np.mean(cv_results["test_f1"]),
            "mean_precision": np.mean(cv_results["test_precision"]),
            "mean_recall": np.mean(cv_results["test_recall"]),
        }
        results.append(row)
        logger.info(
            "C=%s solver=%s -> Avg Precision: %.4f (+/- %.4f)"
            % (params["C"], params["solver"], mean_ap, np.std(cv_results["test_average_precision"]))
        )
        if mean_ap > best_score:
            best_score = mean_ap
            best = params

    results_df = pd.DataFrame(results)
    logger.info(
        "Best LogisticRegression config: C=%s solver=%s (CV Avg Precision=%.4f)"
        % (best["C"], best["solver"], best_score)
    )
    return best, best_score, results_df


def threshold_analysis(y_true, y_proba):
    """Compare precision/recall/F1 across classification thresholds.

    Returns a DataFrame with metrics per threshold and the selected threshold
    (chosen to maximise F1 on training out-of-fold predictions).
    """
    thresholds = np.linspace(0.05, 0.95, 91)
    rows = []
    for t in thresholds:
        y_pred = (y_proba >= t).astype(int)
        rows.append(
            {
                "threshold": round(float(t), 3),
                "precision": precision_score(y_true, y_pred, zero_division=0),
                "recall": recall_score(y_true, y_pred, zero_division=0),
                "f1": f1_score(y_true, y_pred, zero_division=0),
                "accuracy": accuracy_score(y_true, y_pred),
            }
        )
    df = pd.DataFrame(rows)
    # Select threshold maximising F1 (balances missed churners vs retention offers)
    best_row = df.loc[df["f1"].idxmax()]
    selected_threshold = float(best_row["threshold"])
    logger.info(
        "Selected threshold=%.3f (F1=%.4f, precision=%.4f, recall=%.4f)"
        % (
            selected_threshold,
            best_row["f1"],
            best_row["precision"],
            best_row["recall"],
        )
    )
    return df, selected_threshold


def evaluate_at_threshold(y_true, y_proba, threshold: float):
    """Compute standard metrics at a given threshold."""
    y_pred = (y_proba >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()
    specificity = tn / (tn + fp) if (tn + fp) > 0 else 0.0
    return {
        "threshold": threshold,
        "accuracy": accuracy_score(y_true, y_pred),
        "precision": precision_score(y_true, y_pred, zero_division=0),
        "recall": recall_score(y_true, y_pred, zero_division=0),
        "specificity": specificity,
        "f1": f1_score(y_true, y_pred, zero_division=0),
        "roc_auc": roc_auc_score(y_true, y_proba),
        "avg_precision": average_precision_score(y_true, y_proba),
        "brier_score": brier_score_loss(y_true, y_proba),
        "tn": int(tn),
        "fp": int(fp),
        "fn": int(fn),
        "tp": int(tp),
    }


def plot_threshold_analysis(df: pd.DataFrame, path: Path):
    """Threshold comparison chart (precision/recall/F1 vs threshold)."""
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(df["threshold"], df["precision"], label="Precision", color="#4c78a8")
    ax.plot(df["threshold"], df["recall"], label="Recall", color="#f58518")
    ax.plot(df["threshold"], df["f1"], label="F1-score", color="#e45756")
    ax.axvline(df.loc[df["f1"].idxmax(), "threshold"], color="#54a24b",
               linestyle="--", label="Best F1 threshold")
    ax.set_xlabel("Classification threshold")
    ax.set_ylabel("Score")
    ax.set_title("Threshold Analysis: Precision / Recall / F1 vs Threshold")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def plot_confusion_matrix(tn, fp, fn, tp, path: Path, title: str):
    """Confusion matrix heatmap-style chart."""
    fig, ax = plt.subplots(figsize=(6, 5))
    cm = np.array([[tn, fp], [fn, tp]])
    im = ax.imshow(cm, interpolation="nearest", cmap=plt.cm.Blues)
    ax.figure.colorbar(im, ax=ax)
    ax.set(
        xticks=np.arange(2),
        yticks=np.arange(2),
        xticklabels=["Predicted No", "Predicted Yes"],
        yticklabels=["Actual No", "Actual Yes"],
        ylabel="Actual",
        xlabel="Predicted",
        title=title,
    )
    for i in range(2):
        for j in range(2):
            ax.text(j, i, format(cm[i, j], "d"),
                    ha="center", va="center",
                    color="white" if cm[i, j] > cm.max() / 2 else "black")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def plot_roc_curve(y_true, y_proba, path: Path):
    """ROC curve chart."""
    fpr, tpr, _ = roc_curve(y_true, y_proba)
    auc = roc_auc_score(y_true, y_proba)
    fig, ax = plt.subplots(figsize=(6, 5))
    ax.plot(fpr, tpr, label="ROC curve (AUC = %.3f)" % auc, color="#4c78a8")
    ax.plot([0, 1], [0, 1], linestyle="--", color="gray", label="Chance")
    ax.set_xlabel("False Positive Rate")
    ax.set_ylabel("True Positive Rate")
    ax.set_title("Receiver Operating Characteristic (ROC) Curve")
    ax.legend(loc="lower right")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def plot_precision_recall_curve(y_true, y_proba, path: Path):
    """Precision-recall curve chart."""
    precision, recall, _ = precision_recall_curve(y_true, y_proba)
    ap = average_precision_score(y_true, y_proba)
    fig, ax = plt.subplots(figsize=(6, 5))
    ax.plot(recall, precision, label="PR curve (AP = %.3f)" % ap, color="#e45756")
    ax.set_xlabel("Recall")
    ax.set_ylabel("Precision")
    ax.set_title("Precision-Recall Curve")
    ax.legend(loc="lower left")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def plot_calibration_curve(y_true, y_proba, path: Path):
    """Calibration curve chart."""
    fig, ax = plt.subplots(figsize=(6, 5))
    CalibrationDisplay.from_predictions(y_true, y_proba, ax=ax, n_bins=10)
    ax.set_title("Calibration Curve")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main():
    """Run the Phase 8 model evaluation pipeline."""
    logger.info("=== ChurnIQ Phase 8: Model Evaluation ===")

    for d in [MODELS_DIR, REPORTS_DIR, FIGURES_DIR]:
        d.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------
    # 1. Load data and reproduce the exact Phase 7 train/test split
    # ------------------------------------------------------------------
    df = pd.read_csv(FEATURED_DATA_PATH)
    X, y, numeric_features, categorical_features = prepare_features(df)

    split_ids = load_split_ids(SPLIT_IDS_PATH)
    train_idx = split_ids["train"]
    test_idx = split_ids["test"]
    logger.info("Train samples: %d, Test samples: %d", len(train_idx), len(test_idx))
    assert len(set(train_idx) & set(test_idx)) == 0, "Train/test overlap detected!"

    X_train = X.loc[train_idx]
    y_train = y.loc[train_idx]
    X_test = X.loc[test_idx]
    y_test = y.loc[test_idx]

    # Confirm test set class balance matches training (stratified)
    logger.info("Train churn rate: %.4f", y_train.mean())
    logger.info("Test churn rate: %.4f", y_test.mean())

    # ------------------------------------------------------------------
    # 2. Hyperparameter tuning (training data only)
    # ------------------------------------------------------------------
    best_params, best_cv_score, tuning_results = tune_logistic_regression(
        X_train, y_train, numeric_features, categorical_features
    )
    tuning_results.to_csv(REPORTS_DIR / "threshold_analysis.csv", index=False)
    # NOTE: threshold_analysis.csv is overwritten below with threshold data.
    # Write tuning results to a separate file instead.
    tuning_results.to_csv(REPORTS_DIR / "hyperparameter_tuning.csv", index=False)
    logger.info("Hyperparameter tuning results saved to reports/hyperparameter_tuning.csv")

    # ------------------------------------------------------------------
    # 3. Out-of-fold predictions and threshold optimisation (training only)
    # ------------------------------------------------------------------
    preprocessor = build_preprocessor(numeric_features, categorical_features)
    final_model = LogisticRegression(
        max_iter=1000,
        random_state=RANDOM_STATE,
        class_weight="balanced",
        **best_params,
    )
    pipeline = Pipeline(
        steps=[("preprocessor", preprocessor), ("classifier", final_model)]
    )

    cv = StratifiedKFold(n_splits=CV_SPLITS, shuffle=True, random_state=RANDOM_STATE)
    oof_proba = cross_val_predict(
        pipeline, X_train, y_train, cv=cv, method="predict_proba", n_jobs=-1
    )[:, 1]

    threshold_df, selected_threshold = threshold_analysis(y_train.values, oof_proba)
    threshold_df.to_csv(REPORTS_DIR / "threshold_analysis.csv", index=False)
    logger.info("Threshold analysis saved to reports/threshold_analysis.csv")

    # Plot threshold analysis
    plot_threshold_analysis(
        threshold_df, FIGURES_DIR / "threshold_analysis.png"
    )

    # ------------------------------------------------------------------
    # 4. FREEZE model configuration and threshold BEFORE touching test set
    # ------------------------------------------------------------------
    logger.info("=" * 60)
    logger.info("FREEZING configuration before test-set access:")
    logger.info("  Model: LogisticRegression(%s)", best_params)
    logger.info("  class_weight: balanced")
    logger.info("  Threshold: %.4f", selected_threshold)
    logger.info("=" * 60)

    # Fit final pipeline on the full training set
    pipeline.fit(X_train, y_train)

    # Save final model + metadata
    final_model_path = MODELS_DIR / "final_model.joblib"
    joblib.dump(pipeline, final_model_path)
    logger.info("Final model saved to %s", final_model_path)

    metadata = {
        "model_type": "LogisticRegression",
        "model_params": best_params,
        "class_weight": "balanced",
        "max_iter": 1000,
        "threshold": selected_threshold,
        "cv_avg_precision": best_cv_score,
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "random_state": RANDOM_STATE,
        "feature_names": get_feature_names(
            pipeline.named_steps["preprocessor"]
        ),
        "tuning_results": tuning_results.to_dict("records"),
    }
    metadata_path = MODELS_DIR / "model_metadata.json"
    with open(metadata_path, "w") as f:
        json.dump(metadata, f, indent=2)
    logger.info("Model metadata saved to %s", metadata_path)

    # ------------------------------------------------------------------
    # 5. Final test-set evaluation (test set accessed exactly once)
    # ------------------------------------------------------------------
    test_proba = pipeline.predict_proba(X_test)[:, 1]

    metrics_05 = evaluate_at_threshold(y_test.values, test_proba, 0.5)
    metrics_sel = evaluate_at_threshold(y_test.values, test_proba, selected_threshold)

    metrics_df = pd.DataFrame([metrics_05, metrics_sel])
    metrics_df.to_csv(REPORTS_DIR / "test_metrics.csv", index=False)
    logger.info("Test metrics saved to reports/test_metrics.csv")

    logger.info("Test set @ threshold 0.50:")
    for k, v in metrics_05.items():
        logger.info("  %s: %s", k, v)
    logger.info("Test set @ threshold %.4f:", selected_threshold)
    for k, v in metrics_sel.items():
        logger.info("  %s: %s", k, v)

    # Classification report at selected threshold
    y_pred_sel = (test_proba >= selected_threshold).astype(int)
    report = classification_report(y_test.values, y_pred_sel, output_dict=True, zero_division=0)
    report_path = REPORTS_DIR / "classification_report.json"
    with open(report_path, "w") as f:
        json.dump(report, f, indent=2)
    logger.info("Classification report saved to %s", report_path)

    # ------------------------------------------------------------------
    # 6. Charts (test set, model/threshold NOT modified by results)
    # ------------------------------------------------------------------
    plot_confusion_matrix(
        metrics_sel["tn"], metrics_sel["fp"], metrics_sel["fn"], metrics_sel["tp"],
        FIGURES_DIR / "confusion_matrix.png",
        title="Confusion Matrix (threshold=%.3f)" % selected_threshold,
    )
    plot_roc_curve(y_test.values, test_proba, FIGURES_DIR / "roc_curve.png")
    plot_precision_recall_curve(y_test.values, test_proba, FIGURES_DIR / "precision_recall_curve.png")
    plot_calibration_curve(y_test.values, test_proba, FIGURES_DIR / "calibration_curve.png")
    logger.info("Evaluation charts saved to %s", FIGURES_DIR)

    logger.info("=== Phase 8 Complete ===")


if __name__ == "__main__":
    main()
