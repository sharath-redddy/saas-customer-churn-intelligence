# Data dictionary

Grain: one row per synthetic company per observation month. Key: `(company_id, billing_month)`. Churn is terminal in the simulation. Currency is simulated USD.

| Raw field | Meaning |
|---|---|
| company_id | Synthetic account identifier |
| billing_month | First-day date representing observation month |
| industry | Business sector |
| region | Geographic market |
| company_size | Small Business, Mid Market or Enterprise |
| subscription_tier | Bronze, Silver or Gold |
| contract_type | Monthly or Annual |
| seats_purchased | Licensed seats |
| active_users | Active users during month |
| support_tickets | Monthly support requests |
| feature_usage_score | Simulated product engagement score, 5–100 in V2 |
| account_health_score | Composite simulated health, 1–100 |
| tenure_months | Subscription tenure in months |
| mrr | Base subscription fee plus purchased seats times tier-specific seat price |
| churn | 1 if cancellation occurs during observation month; otherwise 0 |
| customer_status | Active or Churned for the observation |

## ML fields

Five categorical inputs: industry, region, company_size, subscription_tier, contract_type. Seven current numeric inputs: seats_purchased, active_users, support_tickets, feature_usage_score, tenure_months, mrr, user_adoption_rate (active users / purchased seats). Nine historical inputs: has_previous_month and previous value/change pairs for feature_usage_score, support_tickets, user_adoption_rate and mrr. Changes are current minus previous; gaps are not treated as consecutive months. Missing history is handled in the preprocessing pipeline. `churn_next_month` is the target, not an input.

## Reporting and prediction fields

| Field | Meaning |
|---|---|
| current_mrr / previous_mrr | Observed MRR and consecutive preceding observation MRR |
| mrr_change | Current minus previous MRR; null without consecutive history |
| current_risk_score / current_risk_band | SQL rule-based risk, separate from ML |
| previous_risk_band / previous_risk_rank | Consecutive preceding risk, null if missing |
| risk_movement | Worsened, Improved, Stable, New / No Previous Month or Unknown |
| is_active_account | Current month churn = 0 |
| is_latest_month | Global latest observation month |
| prediction_month | Month after observation |
| churn_probability | Estimated next-month probability (0–1), null if unscored |
| predicted_churn | Saved benchmark flag at 9% |
| model_risk_category | High >=9%; Medium >=4.5% and <9%; Low otherwise |
| model_version | Fitted model identifier |
| rule_mrr_exposure | Active High/Critical rule-risk MRR |
| model_flagged_mrr | MRR of active accounts flagged at benchmark threshold |
| estimated_mrr_loss | Active scored MRR multiplied by estimated probability; null otherwise |
| BI Operational ML Flag | Power BI only: active, scored, probability >=4% |
| BI Retention Eligible | Power BI only: active AND (operational flag OR High/Critical rule risk) |

V1 and V2 are independent datasets. Do not join them on company IDs.
