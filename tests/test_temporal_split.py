import pandas as pd
import pytest
from scripts.prepare_features import DATA_PATH, build_next_month_target
from scripts.engineer_features import engineer_features
from scripts.split_data import chronological_split, split_summary


@pytest.fixture(scope='module')
def data():
    return engineer_features(build_next_month_target(pd.read_csv(DATA_PATH)))


def test_partition_counts(data):
    parts = chronological_split(data)
    assert sum(map(len, parts.values())) == data.churn_next_month.notna().sum()
    assert len(pd.concat(parts.values()).drop_duplicates(['company_id', 'billing_month'])) == data.churn_next_month.notna().sum()


def test_feature_boundaries(data):
    p = chronological_split(data)
    assert p['train'].billing_month.max() == pd.Timestamp('2024-10-01')
    assert p['validation'].billing_month.min() == pd.Timestamp('2024-11-01')
    assert p['validation'].billing_month.max() == pd.Timestamp('2025-01-01')
    assert p['test'].billing_month.min() == pd.Timestamp('2025-02-01')
    assert p['test'].billing_month.max() == pd.Timestamp('2025-05-01')


def test_outcome_availability(data):
    p = chronological_split(data)
    for a, b in [('train', 'validation'), ('validation', 'test')]:
        assert p[a].prediction_month.max() <= p[b].billing_month.min()


def test_eligible_rows_and_classes(data):
    for part in chronological_split(data).values():
        assert part.churn.eq(0).all()
        assert set(part.churn_next_month) == {0, 1}
        assert part.prediction_month.eq(part.billing_month + pd.offsets.MonthBegin(1)).all()


def test_invalid_horizon(data):
    bad = data.copy()
    i = bad.churn_next_month.first_valid_index()
    bad.loc[i, 'prediction_month'] += pd.offsets.MonthBegin(1)
    with pytest.raises(ValueError, match='horizon'):
        chronological_split(bad)


def test_invalid_boundaries(data):
    with pytest.raises(ValueError):
        chronological_split(data, '2025-02-01', '2025-01-01')


def test_summary(data):
    s = split_summary(chronological_split(data))
    assert s.positive.sum() == data.churn_next_month.eq(1).sum()
    assert s.negative.sum() == data.churn_next_month.eq(0).sum()
    assert (s.positive + s.negative).equals(s.records)
