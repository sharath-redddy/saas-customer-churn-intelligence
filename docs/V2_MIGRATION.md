# V2 migration checkpoint

- Preserve the V1 CSV and commit/tag the working V1 report and metrics. Back up the local model and outputs outside the repository before retraining.
- The feature preparation and warehouse default input paths now point to V2. All other ML stages inherit that path. Original V1 target and feature regression tests remain intact. New tests verify the V2 CSV matches the reproducible generator and metadata identifies the data bytes used for training.
- Run generation, training, prediction, explanations, full tests and local warehouse validation before replacing cloud snapshots. Keep the warehouse unchanged if any step fails.
- V2 is an independent simulation. Raw and prediction upload commands replace existing snapshot tables. Refresh the PBIX only after all warehouse stages succeed.
- Compare V2 and V1 only as different synthetic experiments, not as an apples-to-apples benchmark. Select models and thresholds using validation, never the test data.
- Authoring run: Python 3.13.5, pandas 2.2.3, scikit-learn 1.8.0, XGBoost 3.1.3, SHAP 0.50.0; 50 tests passed. The selected model was Logistic Regression. Local prediction coverage: 2,593. User environment: 50 tests passed and live V2 BigQuery counts reconciled. Power BI refreshed and operational policy displayed; final individual-account acceptance remains manual.


See [Power BI policy](POWER_BI.md) for the separate 4% intervention policy; the stored model benchmark remains at 9%.
