"""Point-in-time features shared by training and batch inference.

Inputs are monthly snapshots available at month end. Provide prior months
for historical features; missing or nonconsecutive history stays missing.
No label, customer identifier or future-derived column enters model inputs.
"""
from pathlib import Path
import numpy as np
import pandas as pd

CATEGORICAL_FEATURES = ['industry', 'region', 'company_size', 'subscription_tier', 'contract_type']
CURRENT_NUMERIC = ['seats_purchased', 'active_users', 'support_tickets', 'feature_usage_score', 'tenure_months', 'mrr']
HISTORY_BASE = ['feature_usage_score', 'support_tickets', 'user_adoption_rate', 'mrr']
HISTORY_FEATURES = [f'{c}_{suffix}' for c in HISTORY_BASE for suffix in ['previous', 'change']]
NUMERIC_FEATURES = CURRENT_NUMERIC + ['user_adoption_rate', 'has_previous_month'] + HISTORY_FEATURES
FEATURE_COLUMNS = CATEGORICAL_FEATURES + NUMERIC_FEATURES
REQUIRED_COLUMNS = ['company_id', 'billing_month'] + CATEGORICAL_FEATURES + CURRENT_NUMERIC


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    missing = set(REQUIRED_COLUMNS) - set(df.columns)
    if missing:
        raise ValueError(f'Missing columns: {sorted(missing)}')
    if df.empty:
        raise ValueError('Empty feature input')
    data = df.copy()
    if data[['company_id', 'billing_month']].isna().any().any() or data['company_id'].astype(str).str.strip().eq('').any():
        raise ValueError('Missing company or billing month')
    data['billing_month'] = pd.to_datetime(data['billing_month'], errors='raise')
    if not data['billing_month'].eq(data['billing_month'].dt.to_period('M').dt.to_timestamp()).all():
        raise ValueError('billing_month must be the first day of a month')
    if data.duplicated(['company_id', 'billing_month']).any():
        raise ValueError('Duplicate company-month records')
    for col in CURRENT_NUMERIC:
        data[col] = pd.to_numeric(data[col], errors='raise').astype(float)
        if np.isinf(data[col]).any() or data[col].lt(0).any():
            raise ValueError(f'Invalid numeric values: {col}')
    if data['seats_purchased'].eq(0).any() or data['active_users'].gt(data['seats_purchased']).any():
        raise ValueError('Invalid purchased seats or active users')
    if data['feature_usage_score'].gt(100).any():
        raise ValueError('Usage score exceeds 100')
    for col in CATEGORICAL_FEATURES:
        data[col] = data[col].astype(object).where(data[col].notna(), np.nan)
    data = data.sort_values(['company_id', 'billing_month']).reset_index(drop=True)
    data['user_adoption_rate'] = data['active_users'] / data['seats_purchased']
    group = data.groupby('company_id', sort=False)
    previous_month = group['billing_month'].shift(1)
    consecutive = previous_month.eq(data['billing_month'] - pd.offsets.MonthBegin(1))
    data['has_previous_month'] = consecutive.astype(int)
    for col in HISTORY_BASE:
        previous = group[col].shift(1).where(consecutive)
        data[f'{col}_previous'] = previous
        data[f'{col}_change'] = data[col] - previous
    return data


def model_inputs(data: pd.DataFrame) -> pd.DataFrame:
    """Explicit allowlist: never infer features from all remaining columns."""
    return data.loc[:, FEATURE_COLUMNS].copy()


def main():
    from prepare_features import DATA_PATH, build_next_month_target
    data = engineer_features(build_next_month_target(pd.read_csv(DATA_PATH)))
    labeled = data.loc[data['churn_next_month'].notna()]
    latest = data.loc[data['billing_month'].eq(data['billing_month'].max()) & data['churn'].eq(0)]
    print(f'Original records: {len(data):,}')
    print(f'Labeled records: {len(labeled):,}')
    print(f'Model features: {len(FEATURE_COLUMNS)} ({len(CATEGORICAL_FEATURES)} categorical, {len(NUMERIC_FEATURES)} numeric)')
    print(f'Labeled records with previous month: {labeled.has_previous_month.sum():,}')
    print(f'Latest active scoring accounts: {len(latest):,}')
    print('Model input columns:', ', '.join(model_inputs(labeled).columns))


if __name__ == '__main__':
    main()
