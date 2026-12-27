import pytest
import joblib
import numpy as np
from pathlib import Path

def test_model_training_artifacts():
    project_root = Path(__file__).resolve().parent.parent
    model_path = project_root / "models" / "best_model.joblib"
    assert model_path.exists()

    model = joblib.load(model_path)
    assert model is not None

    # Test prediction on training sample
    import pandas as pd
    df = pd.read_csv(project_root / "data" / "processed" / "customer_segments.csv")
    X = df.drop(columns=["customerID", "Churn"]).head(5)
    preds = model.predict(X)
    assert len(preds) == 5
    assert all(p in [0, 1] for p in preds)

    # Test probabilities
    probs = model.predict_proba(X)
    assert probs.shape == (5, 2)
    assert np.all((probs >= 0) & (probs <= 1))
