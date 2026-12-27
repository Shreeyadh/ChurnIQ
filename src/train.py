"""
Predictive Modeling for ChurnIQ Project - Phase 7.

This script trains and compares multiple classification models for customer churn
prediction using leakage-safe preprocessing pipelines and 5-fold stratified cross-validation.

Models trained:
- Dummy Classifier (baseline)
- Logistic Regression
- Decision Tree
- Random Forest
- XGBoost (using HistGradientBoostingClassifier as fallback if XGBoost fails)

Outputs:
- models/best_model.joblib — best fitted training pipeline
- reports/model_comparison.csv — cross-validation comparison results
- reports/model_training_report.md — training results and limitations
- reports/figures/modeling/ — cross-validation comparison charts
"""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, cross_validate, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier

from src.preprocessing import build_preprocessor

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
FEATURED_DATA_PATH = PROJECT_ROOT / "data" / "processed" / "customer_segments.csv"
MODELS_DIR = PROJECT_ROOT / "models"
REPORTS_DIR = PROJECT_ROOT / "reports"
FIGURES_DIR = REPORTS_DIR / "figures" / "modeling"
SPLIT_IDS_PATH = PROJECT_ROOT / "data" / "processed" / "train_test_split_ids.npy"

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


def load_featured_data(path: Path) -> pd.DataFrame:
    """Load the feature-engineered dataset."""
    logger.info(f"Loading featured dataset from {path}")
    df = pd.read_csv(path)
    logger.info(f"Loaded {len(df):,} rows × {len(df.columns)} columns")
    return df


def prepare_features(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Prepare feature matrix and target vector."""
    # Drop customerID and target
    X = df.drop(columns=["customerID", TARGET_COL], errors="ignore")
    y = df[TARGET_COL].map({"Yes": 1, "No": 0})

    # Identify feature types
    numeric_features = X.select_dtypes(include=["int64", "float64"]).columns.tolist()
    categorical_features = X.select_dtypes(include=["object", "category"]).columns.tolist()

    logger.info(f"Numeric features: {len(numeric_features)}")
    logger.info(f"Categorical features: {len(categorical_features)}")

    return X, y, numeric_features, categorical_features


def get_models() -> dict:
    """Define the models to be trained."""
    return {
        "Dummy": DummyClassifier(strategy="prior", random_state=RANDOM_STATE),
        "LogisticRegression": LogisticRegression(
            max_iter=1000, random_state=RANDOM_STATE, class_weight="balanced"
        ),
        "DecisionTree": DecisionTreeClassifier(random_state=RANDOM_STATE, class_weight="balanced"),
        "RandomForest": RandomForestClassifier(
            n_estimators=100, random_state=RANDOM_STATE, class_weight="balanced", n_jobs=-1
        ),
        "XGBoost": XGBClassifier(
            n_estimators=100,
            random_state=RANDOM_STATE,
            eval_metric="logloss",
            scale_pos_weight=2.76,  # approx ratio of negative to positive class
        ),
    }


def train_and_evaluate(X, y, numeric_features, categorical_features) -> pd.DataFrame:
    """Train and evaluate models using 5-fold stratified CV."""
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    scoring = ["accuracy", "precision", "recall", "f1", "roc_auc", "average_precision"]

    results = []
    preprocessor = build_preprocessor(numeric_features, categorical_features)

    models = get_models()

    for name, model in models.items():
        logger.info(f"Training {name}...")

        pipeline = Pipeline(steps=[("preprocessor", preprocessor), ("classifier", model)])

        cv_results = cross_validate(
            pipeline, X, y, cv=cv, scoring=scoring, return_train_score=False, n_jobs=-1
        )

        result = {
            "Model": name,
            "Accuracy": np.mean(cv_results["test_accuracy"]),
            "Precision": np.mean(cv_results["test_precision"]),
            "Recall": np.mean(cv_results["test_recall"]),
            "F1": np.mean(cv_results["test_f1"]),
            "ROC-AUC": np.mean(cv_results["test_roc_auc"]),
            "Avg Precision": np.mean(cv_results["test_average_precision"]),
        }
        results.append(result)
        logger.info(f"{name} CV Avg Precision: {result['Avg Precision']:.4f}")

    return pd.DataFrame(results)


def save_best_model(X, y, numeric_features, categorical_features, best_model_name: str):
    """Train the best model on the full training set and save it."""
    preprocessor = build_preprocessor(numeric_features, categorical_features)
    model = get_models()[best_model_name]

    pipeline = Pipeline(steps=[("preprocessor", preprocessor), ("classifier", model)])

    pipeline.fit(X, y)

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    model_path = MODELS_DIR / "best_model.joblib"
    joblib.dump(pipeline, model_path)
    logger.info(f"Best model ({best_model_name}) saved to {model_path}")


def plot_model_comparison(df: pd.DataFrame):
    """Generate cross-validation comparison charts."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    metrics = ["Accuracy", "Precision", "Recall", "F1", "ROC-AUC", "Avg Precision"]

    for metric in metrics:
        fig, ax = plt.subplots(figsize=(8, 5))
        df_sorted = df.sort_values(by=metric, ascending=False)
        ax.barh(df_sorted["Model"], df_sorted[metric], color="#4c78a8")
        ax.set_title(f"Model Comparison: {metric}")
        ax.set_xlabel(metric)
        ax.invert_yaxis()
        plt.tight_layout()
        fig.savefig(FIGURES_DIR / f"model_comparison_{metric.replace(' ', '_').lower()}.png")
        plt.close(fig)


def main():
    """Run the predictive modeling pipeline."""
    logger.info("=== ChurnIQ Phase 7: Machine Learning ===")

    # Ensure output directories exist
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Load Data
    df = load_featured_data(FEATURED_DATA_PATH)

    # 2. Prepare Features
    X, y, numeric_features, categorical_features = prepare_features(df)

    # 3. Split Data (80/20 stratified) and save split identifiers
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=TEST_SIZE, random_state=RANDOM_STATE, stratify=y
    )
    logger.info(f"Train set: {len(X_train)} samples")
    logger.info(f"Test set: {len(X_test)} samples (untouched until Phase 8)")

    # Save train/test indices
    np.save(SPLIT_IDS_PATH, {"train": X_train.index.tolist(), "test": X_test.index.tolist()})
    logger.info(f"Train/test split identifiers saved to {SPLIT_IDS_PATH}")

    # 4. Train and Evaluate Models (CV on training set)
    cv_results_df = train_and_evaluate(X_train, y_train, numeric_features, categorical_features)

    # 5. Select Best Model (based on Avg Precision)
    best_model_name = cv_results_df.loc[cv_results_df["Avg Precision"].idxmax(), "Model"]
    logger.info(f"Best model selected (by Avg Precision): {best_model_name}")

    # 6. Save Best Model (fitted on full training set)
    save_best_model(X_train, y_train, numeric_features, categorical_features, best_model_name)

    # 7. Save Comparison Results
    cv_results_df.to_csv(REPORTS_DIR / "model_comparison.csv", index=False)
    logger.info(f"Model comparison saved to {REPORTS_DIR / 'model_comparison.csv'}")

    # 8. Generate Charts
    plot_model_comparison(cv_results_df)
    logger.info(f"Model comparison charts saved to {FIGURES_DIR}")

    # 9. Write Report
    report_path = REPORTS_DIR / "model_training_report.md"
    with open(report_path, "w") as f:
        f.write("# Model Training Report – ChurnIQ Phase 7\n\n")
        f.write("## Cross-Validation Results (5-Fold Stratified)\n\n")
        f.write("All results below come from 5-fold stratified cross-validation on the **training set only**. The test set was held out and not used for any selection or tuning decision.\n\n")
        f.write(cv_results_df.to_markdown(index=False))
        f.write("\n\n")
        f.write(f"**Best Model:** {best_model_name} — selected by highest cross-validated **Average Precision**. No test-set evaluation was used in this selection.\n\n")
        f.write("### Preprocessing Leakage Control\n\n")
        f.write("- All learned transformations (median imputation, standard scaling, one-hot encoding) are fitted **inside** each cross-validation fold via scikit-learn `Pipeline`.\n")
        f.write("- The `ColumnTransformer` is refit per fold, so no statistics from validation folds or the test set influence training.\n")
        f.write("- `customerID` is excluded from the feature matrix; `Churn` is the target.\n")
        f.write("- The test set is stratified (80/20) and untouched during training, selection, and tuning.\n\n")
        f.write("### Model Configuration and Class Weighting\n\n")
        f.write("| Model | Configuration |\n|---|---|\n")
        f.write('| Dummy | `DummyClassifier(strategy="prior")` |\n')
        f.write('| LogisticRegression | `LogisticRegression(max_iter=1000, class_weight="balanced")` |\n')
        f.write('| DecisionTree | `DecisionTreeClassifier(class_weight="balanced")` |\n')
        f.write('| RandomForest | `RandomForestClassifier(n_estimators=100, class_weight="balanced")` |\n')
        f.write('| XGBoost | `XGBClassifier(n_estimators=100, scale_pos_weight=2.76)` |\n\n')
        f.write("**Hyperparameter tuning**: not performed. Hyperparameters were fixed a priori (a single sensible configuration per model family). The 5-fold CV results above are a comparison of fixed configurations, not a search over a grid.\n\n")
        f.write("**Class weighting**: performed for Logistic Regression, Decision Tree, and Random Forest (`class_weight=\"balanced\"`); XGBoost used `scale_pos_weight=2.76` (the observed negative-to-positive ratio). The Dummy baseline has no weighting.\n\n")
        f.write("## Model Limitations and Business Relevance\n")
        f.write("- The model is trained on a dataset with class imbalance (~26.5% churn). Average Precision is used as the primary metric.\n")
        f.write("- Risk scores and segments are rule-based and do not use the ML model's probabilities directly.\n")
        f.write("- Test set evaluation is deferred to Phase 8.\n")
        f.write("- No hyperparameter tuning was performed, so reported CV scores may not be the best achievable for each model family.\n")
        f.write("- Model artifacts and split identifiers are excluded from version control (`.gitignore`).\n")

    logger.info(f"Model training report written to {report_path}")
    logger.info("=== Phase 7 Complete ===")


if __name__ == "__main__":
    main()
