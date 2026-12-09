# SaaS Customer Churn Intelligence

An end-to-end portfolio project for next-month customer churn prediction, risk migration, revenue exposure and retention prioritization. Built with Python, scikit-learn, XGBoost, SHAP, BigQuery, SQL and Power BI.

**Synthetic case study:** January 2024–June 2025 observations; July 2025 prediction horizon. This is a historical demonstration using fictional customers, not a live commercial forecast.

## Business problem

Subscription businesses need to identify customers who may cancel before revenue is lost. This system combines customer engagement, support activity, subscription details and month-to-month behavior to rank future churn risk. Business rules complement model probabilities to produce an actionable review queue. Recommendations are illustrative, not experimentally proven interventions.

## Results at a glance

| Metric | V2 result |
|---|---:|
| Customer-month observations | 50,276 |
| Unique companies | 4,360 |
| Churn events | 1,767 |
| Active accounts at June 2025 close | 2,593 |
| Prediction coverage | 100% |
| Automated tests passed | 50 |
| Selected model | Logistic Regression |
| Held-out ROC-AUC | 0.6809 |
| Held-out Average Precision | 0.0854 |
| ML intervention accounts (4% policy) | 494 |
| Combined retention queue | 559 |

## Architecture

```mermaid
flowchart TD
 A[Synthetic V2 customer histories] --> B[Point-in-time features and next-month target]
 B --> C[Chronological split]
 C --> D[Training-only preprocessing and model comparison]
 D --> E[Validation selection and frozen test evaluation]
 E --> F[Latest active account predictions and SHAP]
 A --> G[BigQuery raw and analytics tables]
 F --> H[BigQuery prediction snapshot]
 G --> I[Integrated customer intelligence view]
 H --> I
 I --> J[Power BI executive, retention and Customer 360 pages]
```

## Data and methodology

V2 starts with 3,000 accounts and adds 80 each subsequent month. Persistent account stress, stochastic churn and seat-based subscription billing are simulated with seed 42. The original V1 data is preserved for regression tests and archival comparison; reused IDs do not identify the same fictional companies across versions.

Features are available at the end of each observation month. Only active rows with a known consecutive next-month outcome are labeled. Current churn, customer status and identifiers are excluded from model inputs. Previous-month features use only consecutive past observations. Encoders, imputers and scaling are fitted on training data only.

Training feature months: Jan–Oct 2024. Nov 2024 is reserved for candidate calibration; Dec 2024–Jan 2025 for model/calibration/threshold selection. Feb–May 2025 is the held-out test period. The selected model scores June 2025 active accounts for July 2025.

## Model performance

| Held-out metric | Dummy | Logistic Regression | XGBoost |
|---|---:|---:|---:|
| Accuracy | 3.27% | 95.63% | 87.17% |
| Precision | 3.27% | 18.23% | 9.01% |
| Recall | 100.00% | 9.65% | 32.16% |
| F1 | 6.33% | 12.62% | 14.08% |
| ROC-AUC | 0.5000 | 0.6809 | 0.6793 |
| Average Precision | 0.0327 | 0.0854 | 0.0812 |

Logistic Regression was selected by validation Average Precision (0.06515), not test metrics. The selected model is uncalibrated; its test Brier score is 0.03099. The 95.63% accuracy is below the approximately 96.73% always-negative baseline. The model offers modest ranking signal but low recall at its benchmark threshold. See [model card](docs/MODEL_CARD.md) and [evaluation outputs](outputs/).

### Benchmark versus operational policy

The saved model, CSV predictions and BigQuery flags retain the validation-F1-selected **9% threshold**. Power BI separately uses **4%** for operational review. On validation this changes recall from 10.32% to 50.32% and precision from 12.70% to 5.90%. In the June snapshot the policy flags 494 accounts; another 65 qualify through rule-based High/Critical risk, yielding 559 total. The 4% policy is not a new held-out test result. The workload and false alarms require human review.

## Dashboards

### Customer Risk Intelligence
Portfolio risk movement, active MRR, rule-based exposure and ML-assisted intervention metrics.

![Customer Risk Intelligence](images/customer_risk_intelligence.png)

### Retention Operations
Latest active eligible accounts, operational intervention flag, rule-based priority and suggested retention actions.

![Retention Operations](images/retention_operations.png)

### Customer 360
Individual account selection, Active/Churned status filter, monthly history, next-month probability where available and customer-specific recommendations.

![Customer 360](images/customer_360.png)

[Power BI report](dashboard/saas_churn_powerbi_dashboard.pbix) | [PDF export](dashboard/saas_churn_powerbi_dashboard.pdf)

## Reproduce locally (Windows PowerShell)

Tested environment: Python 3.13.14. Use the checked-in V2 CSV for exact data fingerprint reproduction; regeneration is optional. From repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip check
python scripts/train_churn_xgboost.py
python scripts/predict_churn.py
python scripts/explain_churn.py
python -m pytest tests -q
python scripts/run_sql.py --stage local
```

Stop if any command fails. The training filename is historical: it compares all three candidates. The fitted `models/churn_pipeline.joblib` is generated locally and is not tracked. Never load untrusted serialized models. `requirements.txt` pins direct dependencies; `requirements-lock.txt` captures the tested installed package versions on Windows (install it instead for closer reproduction). Results can vary across platforms. To regenerate the V2 CSV, run `python scripts/generate_saas_churn_v2.py` before training; keep V1 intact.

## Optional cloud workflow

Configure `.env` from `.env.example`, authenticate with `gcloud auth application-default login`, and follow [BigQuery setup](docs/BIGQUERY_SETUP.md). Cloud loaders replace named snapshot tables, so use a dedicated project and review costs. Refresh the PBIX only after warehouse validation; adjust its connection to your own project as necessary. PDF and PNG previews do not require cloud credentials.

## Repository guide

- `data/`: V1 archive and V2 synthetic CSV.
- `scripts/`: simulation, features, splitting, training, inference, explanation and cloud loading.
- `sql/`: warehouse initialization, transformations, migration, prediction integration and validation.
- `tests/`: unit and integration checks (run after generating model artifacts).
- `models/`: model metadata and locally generated pipeline.
- `outputs/`: evaluation, threshold analysis, predictions and explanations.
- `dashboard/`, `images/`: Power BI report and static exports.
- `docs/`: methodology, architecture, data dictionary, model card and dashboard policies.

## Documentation

[Architecture](docs/ARCHITECTURE.md) · [Data dictionary](docs/DATA_DICTIONARY.md) · [Model card](docs/MODEL_CARD.md) · [Power BI and KPI definitions](docs/POWER_BI.md) · [ML workflow](docs/ML_WORKFLOW.md) · [BigQuery](docs/BIGQUERY_SETUP.md) · [Simulation](docs/SYNTHETIC_V2.md) · [V2 migration](docs/V2_MIGRATION.md)

## Limitations

All data are synthetic. Model generalization to real customers, probability calibration, intervention effectiveness, financial benefits and actual retention capacity are unproven. Historical rows without a genuine prediction remain null. Revenue exposure is not guaranteed lost revenue. This is a reproducible analytics and ML portfolio demonstration, not a production-ready decision engine.
