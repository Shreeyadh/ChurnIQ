# Explainability Limitations

## Coefficient interpretation

- Logistic regression coefficients reflect associations in this dataset, not causal effects. A positive coefficient means the feature is associated with higher predicted churn probability, not that changing the feature would cause churn.

- Features are transformed by the preprocessing pipeline (standard scaling for numeric, one-hot encoding for categorical). Coefficients are on the transformed scale and are not directly comparable across raw feature units.

- Coefficients from a regularised model (LogisticRegression with class_weight='balanced') are shrunk toward zero; the magnitude reflects the model's weighting, not a pure effect size.

## Correlated features

- Many telco features are correlated (e.g., Contract type with PaymentMethod, InternetService with OnlineSecurity/TechSupport/DeviceProtection). When features are correlated, the model may split credit between them, making individual coefficients unstable and hard to interpret. The sign and magnitude of a coefficient can change if a correlated feature is added or removed.

- Do not infer that one feature is 'more important' than another solely from coefficient magnitude when features are correlated.

## No causal claims

- This is an observational, associative model. No causal claims are made about any feature. Retention actions based on these associations should be treated as hypotheses to test, not guarantees.

## Segment-wise results

- Segment-wise metrics are computed on the held-out test set. Small segments have wide confidence intervals; interpret segment differences with caution, especially for the 'Low' risk segment which contains few churners.
