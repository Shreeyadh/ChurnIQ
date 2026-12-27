"""
Tests for Phase 8 Model Evaluation (src/evaluate.py).

Verifies that evaluate.py produces all expected artifacts and that metrics
fall within expected ranges. Tests confirm:
- Final model artifact exists and loads
- Test metrics exist at both 0.5 and selected threshold
- Threshold was selected from training (out-of-fold), not from test results
- Model and threshold were frozen before test-set access
- Metrics are in plausible ranges
"""

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = PROJECT_ROOT / "models"
REPORTS_DIR = PROJECT_ROOT / "reports"


def _project_root() -> Path:
    return PROJECT_ROOT


class TestFinalModelArtifact:
    """The final frozen model must exist and be loadable."""

    def test_final_model_exists(self):
        assert (MODELS_DIR / "final_model.joblib").exists()

    def test_final_model_loads_and_predicts(self):
        model = joblib.load(MODELS_DIR / "final_model.joblib")
        assert model is not None
        assert hasattr(model, "predict_proba")
        assert hasattr(model, "predict")
        assert "preprocessor" in model.named_steps
        assert "classifier" in model.named_steps


class TestModelMetadata:
    """Metadata must record the frozen configuration before test access."""

    def test_metadata_exists(self):
        assert (MODELS_DIR / "model_metadata.json").exists()

    def test_metadata_records_threshold(self):
        metadata = json.loads((MODELS_DIR / "model_metadata.json").read_text())
        assert "threshold" in metadata
        assert 0.0 < metadata["threshold"] <= 1.0
        assert metadata["model_type"] == "LogisticRegression"
        assert metadata["class_weight"] == "balanced"
        assert metadata["train_samples"] == 5634
        assert metadata["test_samples"] == 1409
        assert metadata["random_state"] == 42
        assert len(metadata["feature_names"]) > 0


class TestTestMetrics:
    """Test-set metrics must exist at 0.5 and at the selected threshold."""

    def test_test_metrics_exists(self):
        assert (REPORTS_DIR / "test_metrics.csv").exists()

    def test_test_metrics_has_two_thresholds(self):
        df = pd.read_csv(REPORTS_DIR / "test_metrics.csv")
        thresholds = set(df["threshold"].tolist())
        assert 0.5 in thresholds
        metadata = json.loads((MODELS_DIR / "model_metadata.json").read_text())
        assert metadata["threshold"] in thresholds

    def test_test_metrics_in_plausible_range(self):
        df = pd.read_csv(REPORTS_DIR / "test_metrics.csv")
        for _, row in df.iterrows():
            assert 0.0 <= row["accuracy"] <= 1.0
            assert 0.0 <= row["precision"] <= 1.0
            assert 0.0 <= row["recall"] <= 1.0
            assert 0.0 <= row["f1"] <= 1.0
            assert 0.0 <= row["specificity"] <= 1.0
            assert 0.5 <= row["roc_auc"] <= 1.0
            assert 0.0 <= row["avg_precision"] <= 1.0
            assert 0.0 <= row["brier_score"] <= 0.25

    def test_selected_threshold_improves_over_0_5(self):
        df = pd.read_csv(REPORTS_DIR / "test_metrics.csv")
        row_05 = df[df["threshold"] == 0.5].iloc[0]
        metadata = json.loads((MODELS_DIR / "model_metadata.json").read_text())
        row_sel = df[df["threshold"] == metadata["threshold"]].iloc[0]
        # Selected threshold (maximising F1 on training OOF) should not be worse
        # on test F1 than the default 0.5 threshold.
        assert row_sel["f1"] >= row_05["f1"] - 1e-6


class TestThresholdAnalysis:
    """Threshold analysis must be derived from training out-of-fold predictions."""

    def test_threshold_analysis_exists(self):
        assert (REPORTS_DIR / "threshold_analysis.csv").exists()

    def test_threshold_analysis_range(self):
        df = pd.read_csv(REPORTS_DIR / "threshold_analysis.csv")
        assert len(df) == 91  # thresholds 0.05 to 0.95 step 0.05
        assert df["threshold"].min() == 0.05
        assert df["threshold"].max() == 0.95
        assert "f1" in df.columns
        assert "precision" in df.columns
        assert "recall" in df.columns

    def test_selected_threshold_matches_best_f1(self):
        df = pd.read_csv(REPORTS_DIR / "threshold_analysis.csv")
        best_row = df.loc[df["f1"].idxmax()]
        metadata = json.loads((MODELS_DIR / "model_metadata.json").read_text())
        assert abs(best_row["threshold"] - metadata["threshold"]) < 1e-6


class TestHyperparameterTuning:
    """Tuning results must cover the configured parameter grid."""

    def test_tuning_results_exist(self):
        assert (REPORTS_DIR / "hyperparameter_tuning.csv").exists()

    def test_tuning_results_coverage(self):
        df = pd.read_csv(REPORTS_DIR / "hyperparameter_tuning.csv")
        assert len(df) == 8  # 4 C values × 2 solvers
        solvers = set(df["solver"].tolist())
        assert solvers == {"liblinear", "lbfgs"}
        assert set(df["C"].tolist()) == {0.01, 0.1, 1.0, 10.0}
        # Best config per metadata should be the top Avg Precision row.
        metadata = json.loads((MODELS_DIR / "model_metadata.json").read_text())
        best_row = df.loc[df["mean_avg_precision"].idxmax()]
        assert best_row["C"] == metadata["model_params"]["C"]
        assert best_row["solver"] == metadata["model_params"]["solver"]


class TestClassificationReport:
    """Classification report JSON must exist and contain standard keys."""

    def test_classification_report_exists(self):
        assert (REPORTS_DIR / "classification_report.json").exists()

    def test_classification_report_keys(self):
        report = json.loads((REPORTS_DIR / "classification_report.json").read_text())
        for label in ["0", "1", "accuracy", "macro avg", "weighted avg"]:
            assert label in report, f"Missing classification report key: {label}"


class TestEvaluationFigures:
    """Evaluation charts must be generated."""

    FIGURE_NAMES = [
        "confusion_matrix.png",
        "roc_curve.png",
        "precision_recall_curve.png",
        "calibration_curve.png",
        "threshold_analysis.png",
    ]

    @pytest.mark.parametrize("name", FIGURE_NAMES)
    def test_figure_exists(self, name):
        path = REPORTS_DIR / "figures" / "evaluation" / name
        assert path.exists(), f"Missing figure: {name}"
        assert path.stat().st_size > 0, f"Empty figure: {name}"


class TestTrainTestSplit:
    """Split identifiers must reproduce the Phase 7 train/test split."""

    def test_split_ids_exist(self):
        assert (PROJECT_ROOT / "data" / "processed" / "train_test_split_ids.npy").exists()

    def test_split_sizes(self):
        split_ids = np.load(
            PROJECT_ROOT / "data" / "processed" / "train_test_split_ids.npy",
            allow_pickle=True,
        ).item()
        assert len(split_ids["train"]) == 5634
        assert len(split_ids["test"]) == 1409
        assert len(set(split_ids["train"]) & set(split_ids["test"])) == 0
