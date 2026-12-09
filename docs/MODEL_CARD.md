# Model card — V2

Model version 295575d10a13; Logistic Regression; Python 3.13.14; dataset `saas_customer_churn_v2.csv`; SHA-256 `fd6b0d7d50fcc89d0456d350deb2b9c1385af5ed1e3cb0a9419acfbb0015b542` as reported by the local training run. Check generated metadata for future runs.

Intended use: rank synthetic active SaaS customers for next-month churn review. Not suitable as an autonomous cancellation, pricing or customer-treatment decision system. No real-world performance claims.

Training Jan–Oct 2024; calibration candidate fitting Nov 2024; selection Dec 2024–Jan 2025; final test Feb–May 2025. Month-end information availability assumed. Dummy, Logistic Regression and XGBoost compared. Validation Average Precision selects the eligible model; calibration is accepted only subject to the implemented Brier/ranking checks. Logistic Regression selected without calibration. Benchmark threshold 0.09 maximizes validation F1 on the evaluated grid (ties favor recall and lower threshold).

| Metric | Held-out result |
|---|---:|
| Accuracy | 0.9563347984 |
| Precision | 0.1823204420 |
| Recall | 0.0964912281 |
| F1 | 0.1261950287 |
| ROC-AUC | 0.6808868279 |
| Average Precision | 0.0854036964 |
| Brier | 0.0309914855 |

The held-out test has 342 churn events; 33 detected at benchmark threshold, 309 missed. A 96.73% always-negative accuracy benchmark illustrates class imbalance. Average Precision is approximately 2.61 times the test prevalence baseline, not proof of deployment utility.

## Operational review policy

| Threshold | Validation precision | Validation recall | Validation TP | Validation FP | Latest flagged |
|---|---:|---:|---:|---:|---:|
| 9% | 12.70% | 10.32% | 16 | 110 | 41 |
| 4% | 5.90% | 50.32% | 78 | 1,243 | 494 |

The 4% policy was selected from validation and current unlabeled scoring workload, under an illustrative capacity assumption. It is implemented separately in Power BI. No new test-set performance claim is made. Actual combined queue: 559, exceeding 500 if that were a total workload cap. Prioritize or adjust capacity with stakeholders before actual deployment. The benchmark flag and risk category in the CSV/warehouse remain at 9%.

## Explanation and limitations

SHAP explains base-model log-odds, not causality. Permutation importance measures predictive association, not treatment effects. Synthetic assumptions shape predictive signal; external validation, real cost estimates, intervention trials, drift and subgroup audits are needed before deployment. The selected probabilities are not proven calibrated. The probability-weighted MRR is an indicative exposure metric, not realized loss. See generated outputs for actual future runs.
