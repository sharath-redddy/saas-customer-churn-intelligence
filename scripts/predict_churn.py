"""Batch next-month scoring from raw monthly customer histories."""
import argparse
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
if __package__:
    from .prepare_features import ROOT, DATA_PATH, build_next_month_target
    from .engineer_features import engineer_features, model_inputs, FEATURE_COLUMNS
else:
    from prepare_features import ROOT, DATA_PATH, build_next_month_target
    from engineer_features import engineer_features, model_inputs, FEATURE_COLUMNS


def logit(p):
    p = np.clip(np.asarray(p), 1e-6, 1-1e-6)
    return np.log(p / (1-p)).reshape(-1, 1)


def probabilities(bundle, X):
    p = bundle['pipeline'].predict_proba(X)[:, 1]
    if bundle.get('calibrator') is not None:
        p = bundle['calibrator'].predict_proba(logit(p))[:, 1]
    return p


def score_history(raw, bundle):
    if bundle['features'] != FEATURE_COLUMNS:
        raise ValueError('Model feature schema differs from current code')
    data = engineer_features(build_next_month_target(raw))
    latest = data.billing_month.max()
    active = data.loc[data.billing_month.eq(latest) & data.churn.eq(0)].copy()
    if active.empty:
        raise ValueError('No active accounts in latest observation month')
    if latest < pd.Timestamp(bundle['first_scoring_month']):
        raise ValueError('Scoring date precedes model selection availability')
    p = probabilities(bundle, model_inputs(active))
    t = bundle['threshold']
    result = active[['company_id','billing_month','prediction_month']].copy()
    result['churn_probability'] = p
    result['predicted_churn'] = (p >= t).astype(int)
    result['model_risk_category'] = np.select([p >= t, p >= t/2], ['High Risk','Medium Risk'], default='Low Risk')
    result['model_version'] = bundle['model_version']
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=DATA_PATH)
    parser.add_argument('--model', type=Path, default=ROOT/'models/churn_pipeline.joblib')
    parser.add_argument('--output', type=Path, default=ROOT/'outputs/churn_predictions.csv')
    args = parser.parse_args()
    result = score_history(pd.read_csv(args.input), joblib.load(args.model))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(args.output,index=False)
    print(f'Scored {len(result)} active accounts; saved {args.output}')

if __name__ == '__main__':
    main()
