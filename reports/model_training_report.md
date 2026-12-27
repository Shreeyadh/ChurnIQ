# Model Training Report – ChurnIQ Phase 7

## Cross-Validation Results (5-Fold Stratified)

All results below come from 5-fold stratified cross-validation on the **training set only**. The test set was held out and not used for any selection or tuning decision.

| Model              |   Accuracy |   Precision |   Recall |       F1 |   ROC-AUC |   Avg Precision |
|:-------------------|-----------:|------------:|---------:|---------:|----------:|----------------:|
| Dummy              |   0.734647 |    0        | 0        | 0        |  0.5      |        0.265353 |
| LogisticRegression |   0.750801 |    0.520057 | 0.789298 | 0.626868 |  0.846015 |        0.664166 |
| DecisionTree       |   0.734471 |    0.499177 | 0.487625 | 0.493074 |  0.655622 |        0.37983  |
| RandomForest       |   0.772633 |    0.562735 | 0.644147 | 0.600538 |  0.822714 |        0.60821  |
| XGBoost            |   0.770147 |    0.556852 | 0.655518 | 0.602157 |  0.826396 |        0.628085 |

**Best Model:** LogisticRegression — selected by highest cross-validated **Average Precision** (0.664166). No test-set evaluation was used in this selection.

### Preprocessing Leakage Control

- All learned transformations (median imputation, standard scaling, one-hot encoding) are fitted **inside** each cross-validation fold via scikit-learn `Pipeline`.
- The `ColumnTransformer` is refit per fold, so no statistics from validation folds or the test set influence training.
- `customerID` is excluded from the feature matrix; `Churn` is the target.
- The test set is stratified (80/20) and untouched during training, selection, and tuning.

### Model Configuration and Class Weighting

| Model | Configuration |
|---|---|
| Dummy | `DummyClassifier(strategy="prior")` |
| LogisticRegression | `LogisticRegression(max_iter=1000, class_weight="balanced")` |
| DecisionTree | `DecisionTreeClassifier(class_weight="balanced")` |
| RandomForest | `RandomForestClassifier(n_estimators=100, class_weight="balanced")` |
| XGBoost | `XGBClassifier(n_estimators=100, scale_pos_weight=2.76)` |

**Hyperparameter tuning**: not performed. Hyperparameters were fixed a priori (a single sensible configuration per model family). The 5-fold CV results above are a comparison of fixed configurations, not a search over a grid.

**Class weighting**: performed for Logistic Regression, Decision Tree, and Random Forest (`class_weight="balanced"`); XGBoost used `scale_pos_weight=2.76` (the observed negative-to-positive ratio). The Dummy baseline has no weighting.

### Model Limitations and Business Relevance
- The model is trained on a dataset with class imbalance (~26.5% churn). Average Precision is used as the primary metric.
- Risk scores and segments are rule-based and do not use the ML model's probabilities directly.
- Test set evaluation is deferred to Phase 8.
- No hyperparameter tuning was performed, so reported CV scores may not be the best achievable for each model family.
- Model artifacts and split identifiers are excluded from version control (`.gitignore`).
