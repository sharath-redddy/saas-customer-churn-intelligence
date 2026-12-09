# Next-month churn modeling

Run from the repository root in an activated environment:

```powershell
python scripts/train_churn_xgboost.py
python scripts/predict_churn.py
python scripts/explain_churn.py
python -m pytest tests -q
```

All local training uses `data/saas_customer_churn_v2.csv`. V1 remains at `data/saas_customer_churn.csv` for regression tests and archival comparison. The legacy model and scaler are superseded; only `models/churn_pipeline.joblib` is used by inference. Never load untrusted joblib files. Regenerate artifacts in the intended environment rather than transferring fitted binaries across dependency versions.

## Evaluation protocol

- Features: current month-end measurements and consecutive previous-month history. Only active customers with observable next-month outcomes enter supervised learning.
- Training feature months: January–October 2024. November 2024 validation features are reserved for fitting a candidate sigmoid calibrator; December 2024–January 2025 features select calibration by Brier score, model by Average Precision (excluding the dummy benchmark), and threshold by F1 (ties favor recall then lower threshold). Calibration is accepted only if ranking is preserved and selection Brier improves. No business cost optimum is claimed.
- Frozen test: February–May 2025 features. Outcomes extend through June 2025. At month end, current-month outcomes are assumed observable. No test-driven tuning. The grouped experiment separately trains on non-held-out companies and tests on held-out companies, with the same chronological boundaries; its chosen algorithm is inherited from the primary validation experiment, not independently selected on disjoint data.
- Latest scoring: June 2025 active accounts, prediction month July 2025 (synthetic historical demonstration, not a current forecast). Supply full monthly history and known current churn status for inference. Unknown prior history is imputed by the trained preprocessing pipeline. No historical predictions before model selection are generated.
- High risk: probability >= selected threshold; Medium: >= half threshold but below threshold; Low: below half threshold. These are heuristic operational bands, distinct from SQL rule-based bands. No Critical ML band is asserted.
- Feature importance: held-out permutation Average Precision; SHAP on latest active customers explains base-model log-odds, not calibrated probabilities or causal effects. Correlated variables can share importance. Do not interpret SHAP as treatment effects.
- Results: `outputs/model_metrics.csv` is the authoritative selected test result; `model_comparison.csv` includes all candidates and partitions; `threshold_analysis.csv` is validation only. Average Precision is a PR summary, not trapezoidal PR-AUC. See confusion matrix, calibration and ranking curves. False positives consume retention capacity; false negatives miss at-risk customers. Costs and intervention effects are unknown.
- V2 uses staggered acquisitions and persistent behavioral patterns, with stochastic churn. V1 and V2 are independent simulations; matching customer IDs do not represent the same businesses. Generalization to real SaaS businesses is unproven. No cloud or dashboard validation is implied.


See [Power BI policy](POWER_BI.md) for the separate 4% intervention policy; the stored model benchmark remains at 9%.
