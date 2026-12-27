import pytest
import pandas as pd
import numpy as np
from src.preprocessing import build_preprocessor


def test_build_preprocessor():
    numeric_features = ["tenure", "MonthlyCharges"]
    categorical_features = ["Contract", "InternetService"]
    preprocessor = build_preprocessor(numeric_features, categorical_features)

    assert preprocessor is not None

    # Test fit_transform
    df = pd.DataFrame({
        "tenure": [1, 2, 3, 4],
        "MonthlyCharges": [10, 20, 30, 40],
        "Contract": ["Month-to-month", "One year", "Two year", "Month-to-month"],
        "InternetService": ["DSL", "Fiber optic", "No", "DSL"]
    })

    X_transformed = preprocessor.fit_transform(df)
    assert X_transformed.shape[0] == 4
    assert X_transformed.shape[1] > 0

    # Test unseen category handling
    df_unseen = pd.DataFrame({
        "tenure": [5],
        "MonthlyCharges": [50],
        "Contract": ["Unknown Contract"],
        "InternetService": ["Unknown Service"]
    })
    X_unseen = preprocessor.transform(df_unseen)
    assert X_unseen.shape[0] == 1
