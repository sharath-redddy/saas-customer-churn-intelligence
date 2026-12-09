"""Construct observable next-calendar-month churn labels from monthly histories."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / 'data' / 'saas_customer_churn_v2.csv'


def build_next_month_target(df: pd.DataFrame) -> pd.DataFrame:
    required = {'company_id', 'billing_month', 'churn'}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f'Missing columns: {sorted(missing)}')
    data = df.copy()
    if data.empty or data[list(required)].isna().any().any():
        raise ValueError('Empty data or missing company, month or churn value')
    data['billing_month'] = pd.to_datetime(data['billing_month'], errors='raise')
    if not data['billing_month'].eq(data['billing_month'].dt.to_period('M').dt.to_timestamp()).all():
        raise ValueError('billing_month must be the first day of a month')
    if not data['churn'].isin([0, 1]).all():
        raise ValueError('churn must be binary (0 or 1)')
    if data['company_id'].astype(str).str.strip().eq('').any():
        raise ValueError('Blank company ID')
    if data.duplicated(['company_id', 'billing_month']).any():
        raise ValueError('Duplicate company-month records')
    if 'customer_status' in data and not data['customer_status'].eq(data['churn'].map({0: 'Active', 1: 'Churned'})).all():
        raise ValueError('customer_status disagrees with churn')
    data = data.sort_values(['company_id', 'billing_month']).reset_index(drop=True)
    group = data.groupby('company_id', sort=False)
    next_month = group['billing_month'].shift(-1)
    next_churn = group['churn'].shift(-1)
    if (data['churn'].eq(1) & next_month.notna()).any():
        raise ValueError('Customer has records after churn')
    data['prediction_month'] = data['billing_month'] + pd.offsets.MonthBegin(1)
    eligible = data['churn'].eq(0) & next_month.eq(data['prediction_month'])
    data['churn_next_month'] = next_churn.where(eligible).astype('Int64')
    return data


def main():
    data = build_next_month_target(pd.read_csv(DATA_PATH))
    labeled = data.loc[data['churn_next_month'].notna()]
    latest = data['billing_month'].max()
    scoring = data.loc[data['billing_month'].eq(latest) & data['churn'].eq(0)]
    print(f'Original records: {len(data):,}')
    print(f'Labeled records: {len(labeled):,}')
    print(f'Positive targets: {labeled["churn_next_month"].eq(1).sum():,}')
    print(f'Negative targets: {labeled["churn_next_month"].eq(0).sum():,}')
    print(f'Excluded records: {data["churn_next_month"].isna().sum():,}')
    print(f'Latest active accounts for scoring: {len(scoring):,}')
    print(f'Latest observation: {latest:%Y-%m-%d}')
    print(f'Next-month target rate: {labeled["churn_next_month"].mean():.2%}')


if __name__ == '__main__':
    main()
