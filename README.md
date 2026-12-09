# SaaS Customer Churn Intelligence

A portfolio demonstration of next-month churn prediction, SQL-based customer risk analytics, revenue exposure and retention operations using Python, scikit-learn, XGBoost, BigQuery and Power BI.

## Dataset versions

V2 is the active synthetic simulation: 50,276 customer-month observations, 4,360 companies, 1,767 churn events and 2,593 active companies at June 2025 month-end. The customer-month event rate is 3.51%; cumulative company churn is 40.53%. V1 is retained separately at `data/saas_customer_churn.csv`. IDs across versions do not identify the same businesses. These are fictional data and assumptions, not industry estimates.

## Reproduce locally

From the project root with the project's Python virtual environment active and dependencies installed:

```powershell
python scripts/generate_saas_churn_v2.py
python scripts/train_churn_xgboost.py
python scripts/predict_churn.py
python scripts/explain_churn.py
python -m pytest tests -q
python scripts/run_sql.py --stage local
```

The legacy training filename is retained for compatibility. Dummy, Logistic Regression and XGBoost are compared; the model is selected by validation Average Precision, not by the final test. The authoritative metrics are `outputs/model_metrics.csv`, `outputs/model_comparison.csv` and `models/model_metadata.json`. The metadata records the dataset SHA-256. The pipeline predicts July 2025 from June 2025 data as a historical synthetic demonstration. No real-world deployment performance is established.

## Warehouse and reports

See [BigQuery setup](docs/BIGQUERY_SETUP.md), [ML workflow](docs/ML_WORKFLOW.md), and [V2 simulation](docs/SYNTHETIC_V2.md). The existing three-page Power BI report must be refreshed against the V2 warehouse and its KPIs, customer selection and historical trends revalidated. Existing PDF and screenshots are V1 until re-exported. Final portfolio documentation and dependency locking are pending.
