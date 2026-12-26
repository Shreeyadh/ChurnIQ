# ChurnIQ Data

This directory contains processed datasets for the ChurnIQ project.

## Dataset Attribution
The original dataset is the IBM Telco Customer Churn dataset, obtained from [Kaggle](https://www.kaggle.com/datasets/blastchar/telco-customer-churn).

## Reproduction Instructions
To reproduce the processed data, ensure the raw file `data/raw/telco_customer_churn.csv` is present, then run the following scripts in order:

1. `python -m src.preprocess` (Cleans and validates the raw data)
2. `python -m src.feature_engineering` (Performs feature engineering and segmentation)

The resulting files are saved to `data/processed/`.
