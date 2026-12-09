CREATE TABLE IF NOT EXISTS `{{PROJECT}}.saas_churn_ml.customer_churn_predictions` (
 company_id STRING NOT NULL, billing_month DATE NOT NULL, prediction_month DATE NOT NULL,
 churn_probability FLOAT64 NOT NULL, predicted_churn INT64 NOT NULL,
 model_risk_category STRING NOT NULL, model_version STRING NOT NULL
);
