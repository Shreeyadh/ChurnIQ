# src/preprocessing.py
"""
Reusable preprocessing pipelines for ChurnIQ Phase 7.

This module provides leakage-safe scikit-learn preprocessing pipelines
that handle categorical encoding, numerical scaling, and unseen categories.
All transformations are fit exclusively within training and cross-validation folds.
"""

from __future__ import annotations

import logging
from typing import List

import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

logger = logging.getLogger(__name__)


def build_preprocessor(
    numeric_features: List[str],
    categorical_features: List[str],
) -> ColumnTransformer:
    """
    Build a ColumnTransformer for preprocessing numerical and categorical features.

    Args:
        numeric_features: List of numeric column names.
        categorical_features: List of categorical column names.

    Returns:
        A configured ColumnTransformer.
    """
    numeric_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )

    categorical_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="constant", fill_value="missing")),
            ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", numeric_transformer, numeric_features),
            ("cat", categorical_transformer, categorical_features),
        ],
        remainder="drop",
    )

    return preprocessor


def get_feature_names(preprocessor: ColumnTransformer) -> List[str]:
    """
    Retrieve feature names after preprocessing (for model interpretability).

    Args:
        preprocessor: Fitted ColumnTransformer.

    Returns:
        List of transformed feature names.
    """
    feature_names = []
    for name, transformer, columns in preprocessor.transformers_:
        if name == "remainder":
            continue
        if hasattr(transformer, "get_feature_names_out"):
            feature_names.extend(transformer.get_feature_names_out(columns).tolist())
        else:
            feature_names.extend(columns)
    return feature_names
