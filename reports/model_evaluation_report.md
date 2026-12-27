# Phase 8: Model Evaluation Report

This report summarizes the final evaluation of the frozen Logistic Regression model on the held-out test set for the ChurnIQ project.

## 1. Final Model Performance (Threshold=0.600)

The model configuration and classification threshold (0.600) were selected using out-of-fold predictions from the training set and frozen before accessing the test set.

| Metric | Value |
| :--- | :--- |
| Accuracy | 77.64% |
| Precision | 56.21% |
| Recall | 71.39% |
| F1-Score | 62.90% |
| ROC-AUC | 0.8420 |
| Average Precision | 0.6356 |

The model achieves a balanced performance with a high recall (71.39%), effectively capturing a significant portion of churners at the cost of a moderate precision.

## 2. Confusion Matrix

The confusion matrix at the selected threshold (0.600) illustrates the prediction outcomes:

- True Negatives (TN): 827
- False Positives (FP): 208
- False Negatives (FN): 107
- True Positives (TP): 267

## 3. Threshold Analysis

The classification threshold of 0.600 was selected because it maximizes the F1-score on the training data, providing a robust balance between capturing churners (recall) and minimizing false alarms (precision). Evaluation at 0.5 yielded an F1-score of 60.99%, while 0.600 improved it to 62.90%.

## 4. Calibration

The model shows good calibration, indicating that the predicted probabilities align well with actual observed churn rates.
