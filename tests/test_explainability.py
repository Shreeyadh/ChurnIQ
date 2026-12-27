"""
Tests for Phase 8 Model Explainability (src/explainability.py).

Verifies that explainability.py produces all expected artifacts and that
coefficients and segment-wise metrics are computed correctly.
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


class TestFeatureImportance:
    """Feature importance (coefficients) must exist and be well-formed."""

    def test_feature_importance_exists(self):
        assert (REPORTS_DIR / "feature_importance.csv").exists()

    def test_feature_importance_columns(self):
        df = pd.read_csv(REPORTS_DIR / "feature_importance.csv")
        expected = {"feature", "coefficient", "abs_coefficient", "direction"}
        assert expected.issubset(set(df.columns)), f"Missing columns: {expected - set(df.columns)}"
        metadata = json.loads((MODELS_DIR / "model_metadata.json").read_text())
        assert len(df) == len(metadata["feature_names"]), (
            f"Feature count {len(df)} does not match metadata {len(metadata['feature_names'])}"
        )

    def test_coefficients_match_model(self):
        """CSV coefficients must match the loaded pipeline's classifier."""
        coef_df = pd.read_csv(REPORTS_DIR / "feature_importance.csv")
        pipeline = joblib.load(MODELS_DIR / "final_model.joblib")
        classifier = pipeline.named_steps["classifier"]
        model_coef = classifier.coef_.ravel()
        assert len(coef_df) == len(model_coef)
        # Order is preserved (sorted by abs coefficient), so compare sets of values.
        assert np.allclose(
            np.sort(coef_df["coefficient"].values), np.sort(model_coef)
        ), "CSV coefficients do not match model coefficients"

    def test_direction_column_consistent(self):
        coef_df = pd.read_csv(REPORTS_DIR / "feature_importance.csv")
        pos = coef_df[coef_df["coefficient"] > 0]
        neg = coef_df[coef_df["coefficient"] < 0]
        assert all("Positive" in d for d in pos["direction"])
        assert all("Negative" in d for d in neg["direction"])

    def test_top_features_plausible(self):
        """Strongest positive features should be known churn-risk indicators."""
        coef_df = pd.read_csv(REPORTS_DIR / "feature_importance.csv")
        top_pos = coef_df[coef_df["coefficient"] > 0].head(5)["feature"].tolist()
        risk_features = {
            "risk_fiber_optic",
            "num_subscribed_services",
            "customer_risk_score",
            "risk_month_to_month",
            "InternetService_Fiber optic",
        }
        assert len(set(top_pos) & risk_features) > 0, (
            f"Expected known churn-risk features in top positives, got {top_pos}"
        )


class TestSegmentPerformance:
    """Segment-wise metrics must exist and be well-formed."""

    def test_segment_performance_exists(self):
        assert (REPORTS_DIR / "segment_performance.csv").exists()

    def test_segment_performance_columns(self):
        df = pd.read_csv(REPORTS_DIR / "segment_performance.csv")
        expected = {
            "risk_segment", "n_customers", "n_churners", "churn_rate",
            "f1", "precision", "recall", "roc_auc",
        }
        assert expected.issubset(set(df.columns)), f"Missing columns: {expected - set(df.columns)}"
        assert set(df["risk_segment"].tolist()) == {"High", "Low", "Medium"}
        assert df["n_customers"].sum() == 1409  # full test set

    def test_high_segment_has_highest_churn_rate(self):
        df = pd.read_csv(REPORTS_DIR / "segment_performance.csv")
        high = df[df["risk_segment"] == "High"].iloc[0]
        low = df[df["risk_segment"] == "Low"].iloc[0]
        assert high["churn_rate"] > low["churn_rate"]

    def test_segment_metrics_in_range(self):
        df = pd.read_csv(REPORTS_DIR / "segment_performance.csv")
        for _, row in df.iterrows():
            assert 0.0 <= row["f1"] <= 1.0
            assert 0.0 <= row["precision"] <= 1.0
            assert 0.0 <= row["recall"] <= 1.0
            assert 0.0 <= row["churn_rate"] <= 1.0


class TestExplainabilityFigures:
    """Explainability charts must be generated."""

    FIGURE_NAMES = ["coefficient_plot.png", "segment_performance.png"]

    @pytest.mark.parametrize("name", FIGURE_NAMES)
    def test_figure_exists(self, name):
        path = REPORTS_DIR / "figures" / "explainability" / name
        assert path.exists(), f"Missing figure: {name}"
        assert path.stat().st_size > 0, f"Empty figure: {name}"


class TestLimitationsNote:
    """Explainability limitations document must exist."""

    def test_limitations_exist(self):
        assert (REPORTS_DIR / "explainability_limitations.md").exists()

    def test_limitations_no_causal_claims(self):
        text = (REPORTS_DIR / "explainability_limitations.md").read_text()
        assert "causal" in text.lower()
        assert "correlated" in text.lower()
