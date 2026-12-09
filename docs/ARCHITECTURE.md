# Architecture and design choices

1. The NumPy seeded simulator creates monthly account histories; pandas validates and transforms them. A CSV makes the case study portable without cloud access.
2. `prepare_features.py` builds the next-month target, `engineer_features.py` builds the allowlisted features, and `split_data.py` creates chronological partitions. Missing future outcomes are excluded, not labeled zero.
3. `model_pipelines.py` combines imputation, categorical encoding and model-specific scaling with scikit-learn estimators. Logistic Regression supplies an interpretable linear benchmark, XGBoost a nonlinear candidate and DummyClassifier a baseline. Training-only fit avoids preprocessing leakage. Random splits are inappropriate for this future-event evaluation.
4. `train_churn_xgboost.py` selects the candidate using validation Average Precision, assesses candidate calibration, selects a benchmark threshold and evaluates the frozen test. `predict_churn.py` loads the fitted bundle and scores the latest active accounts. `explain_churn.py` provides SHAP base-model log-odds contributions, not causal explanations.
5. BigQuery separates raw data, analytics and ML prediction snapshots. SQL window functions compute consecutive-month migration and revenue changes; the integrated view left joins predictions by company and observation month. Null predictions remain null. The runner substitutes project configuration. ADC avoids committed credentials.
6. Power BI connects existing Churn Risk Scores and Risk Migration queries; Risk Migration navigates to `customer_intelligence_monthly`. Date Table filters both facts; Customer Selector filters Risk Migration by company ID. Keep single-direction one-to-many relationships and no direct fact-to-fact join. Latest snapshot measures and customer historical measures have different date semantics.

BigQuery demonstrates cloud SQL and Power BI integration; local CSV execution is sufficient for ML experiments. Power BI provides interactive business reporting without implementing a custom web frontend. Joblib persists the combined preprocessing and model bundle; metadata records dependency versions and data fingerprint. This architecture is batch-oriented, not a streaming production system.

## Execution dependencies

Generate or use V2 CSV → train → predict → explain → test → local warehouse checks → cloud stages → Power BI refresh → acceptance tests and exports. Keep V1 separate. Cloud stages are not atomic; stop on error and avoid concurrent snapshot loads.
