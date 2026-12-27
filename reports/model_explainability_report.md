# Phase 8: Model Explainability Report

This report explains the primary drivers of customer churn according to the final Logistic Regression model and analyzes performance across different customer risk segments.

## 1. Strongest Churn Indicators

The following features have the strongest positive association with churn (i.e., higher values are correlated with a higher predicted probability of churn):

- **risk_fiber_optic**: High association with churn risk, likely reflecting service-related issues or higher competition.
- **num_subscribed_services**: More subscribed services paradoxically correlates with higher risk in this dataset, possibly indicating complex setups or higher billing.
- **tenure_group_49-72 months**: Reflects the long-term nature of certain churn events.
- **Contract_One year**: Customers on one-year contracts show higher risk than those on two-year contracts.
- **customer_risk_score**: Validation of our engineered risk score, which successfully captures churn-prone characteristics.

## 2. Strongest Retention Indicators

The following features have the strongest negative association with churn (i.e., higher values are correlated with a lower predicted probability of churn):

- **tenure**: The strongest negative coefficient. As tenure increases, churn probability significantly decreases (Loyalty effect).
- **MonthlyCharges**: Interestingly, higher monthly charges are negatively associated with churn, potentially reflecting high-value, committed customers or service satisfaction.
- **Contract_Two year**: Two-year contracts are the most powerful contractual retention tool.

## 3. Segment-wise Performance

Performance was validated across three risk segments derived from our rule-based `customer_risk_score`:

| Segment | Count | Churn Rate | F1-Score | Recall | Precision |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **High** | 508 | 53.3% | 0.703 | 0.923 | 0.568 |
| **Medium** | 437 | 19.9% | 0.279 | 0.195 | 0.486 |
| **Low** | 464 | 3.4% | 0.000 | 0.000 | 0.000 |

### Insights:
- The model is highly effective at identifying churners in the **High** risk segment (Recall = 92.3%).
- Performance in the **Medium** and **Low** segments is lower, which is expected as churn events are rare in the Low segment.
- Retention efforts should be prioritized for the **High** risk segment.

## 4. Limitations

- **Correlation, not causation**: All findings are associative. Changing a feature (e.g., forcing a two-year contract) might not have the same effect as observed in historical data.
- **Correlated features**: Some coefficients may be unstable due to multi-collinearity (e.g., tenure and tenure_groups).
