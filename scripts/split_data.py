"""Chronological splits for month-end features and next-month outcomes."""
from pathlib import Path
import pandas as pd

TRAIN_END = pd.Timestamp('2024-10-01')
VALIDATION_END = pd.Timestamp('2025-01-01')


def chronological_split(data, train_end=TRAIN_END, validation_end=VALIDATION_END):
    """At month end, the outcome of that month is observable.

    The final training outcome may occur in the first validation feature
    month, and the final validation outcome in the first test feature month.
    No outcome later than the next partition's first scoring month is used.
    """
    train_end, validation_end = map(pd.Timestamp, (train_end, validation_end))
    if not train_end.is_month_start or not validation_end.is_month_start or train_end >= validation_end:
        raise ValueError('Invalid split boundaries')
    required = ['company_id', 'billing_month', 'prediction_month', 'churn', 'churn_next_month']
    if not set(required).issubset(data.columns):
        raise ValueError('Missing split columns')
    labeled = data.loc[data.churn_next_month.notna()].copy()
    for col in ['billing_month', 'prediction_month']:
        labeled[col] = pd.to_datetime(labeled[col], errors='raise')
    if labeled[required].isna().any().any() or labeled.duplicated(['company_id', 'billing_month']).any():
        raise ValueError('Missing or duplicate labeled records')
    if not labeled.billing_month.eq(labeled.billing_month.dt.to_period('M').dt.to_timestamp()).all():
        raise ValueError('Invalid feature month')
    if not labeled.prediction_month.eq(labeled.billing_month + pd.offsets.MonthBegin(1)).all():
        raise ValueError('Invalid prediction horizon')
    if not labeled.churn.eq(0).all() or not labeled.churn_next_month.isin([0, 1]).all():
        raise ValueError('Invalid labeled population')
    labeled = labeled.sort_values(['billing_month', 'company_id']).reset_index(drop=True)
    m = labeled.billing_month
    parts = {'train': labeled.loc[m.le(train_end)].copy(),
             'validation': labeled.loc[m.gt(train_end) & m.le(validation_end)].copy(),
             'test': labeled.loc[m.gt(validation_end)].copy()}
    for name, part in parts.items():
        if part.empty or part.churn_next_month.nunique() != 2:
            raise ValueError(f'{name} must contain both target classes')
    for earlier, later in [('train', 'validation'), ('validation', 'test')]:
        a, b = parts[earlier], parts[later]
        if a.billing_month.max() >= b.billing_month.min() or a.prediction_month.max() > b.billing_month.min():
            raise ValueError('Temporal leakage across partitions')
    return parts


def split_summary(parts):
    return pd.DataFrame([{'split': name, 'feature_start': p.billing_month.min().date(),
                          'feature_end': p.billing_month.max().date(),
                          'outcome_start': p.prediction_month.min().date(),
                          'outcome_end': p.prediction_month.max().date(),
                          'records': len(p), 'companies': p.company_id.nunique(),
                          'positive': int(p.churn_next_month.sum()),
                          'negative': int(p.churn_next_month.eq(0).sum()),
                          'target_rate': float(p.churn_next_month.mean())}
                         for name, p in parts.items()])


def main():
    from prepare_features import DATA_PATH, build_next_month_target
    from engineer_features import engineer_features
    data = engineer_features(build_next_month_target(pd.read_csv(DATA_PATH)))
    parts = chronological_split(data)
    summary = split_summary(parts)
    print(summary.to_string(index=False))
    print(f'Total labeled records: {sum(map(len, parts.values())):,}')
    print('Chronological and label-availability checks passed.')
    path = Path(__file__).resolve().parents[1] / 'outputs' / 'split_summary.csv'
    path.parent.mkdir(exist_ok=True)
    summary.to_csv(path, index=False)
    print('Saved outputs/split_summary.csv')


if __name__ == '__main__':
    main()
