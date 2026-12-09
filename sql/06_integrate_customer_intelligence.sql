CREATE OR REPLACE VIEW `{{PROJECT}}.saas_churn_analytics.customer_intelligence_monthly` AS
SELECT m.*, p.prediction_month, p.churn_probability, p.predicted_churn,
 p.model_risk_category, p.model_version,
 IF(m.is_active_account AND m.current_risk_band IN ('High Risk','Critical Risk'),m.current_mrr,0) AS rule_mrr_exposure,
 IF(m.is_active_account AND p.predicted_churn = 1,m.current_mrr,0) AS model_flagged_mrr,
 IF(m.is_active_account AND p.churn_probability IS NOT NULL,CAST(m.current_mrr AS FLOAT64)*p.churn_probability,NULL) AS estimated_mrr_loss
FROM `{{PROJECT}}.saas_churn_analytics.customer_risk_migration` m
LEFT JOIN `{{PROJECT}}.saas_churn_ml.customer_churn_predictions` p
ON m.company_id=p.company_id AND m.billing_month=p.billing_month AND m.is_active_account;
