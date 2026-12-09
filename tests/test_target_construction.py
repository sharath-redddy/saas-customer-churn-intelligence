from pathlib import Path
import sys
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from prepare_features import build_next_month_target


def frame(rows):
    return pd.DataFrame(rows, columns=['company_id', 'billing_month', 'churn'])


def test_future_target_and_sorting():
    data = frame([('A','2024-03-01',1), ('A','2024-01-01',0), ('A','2024-02-01',0), ('B','2024-02-01',0)])
    result = build_next_month_target(data)
    assert result.loc[0, 'churn_next_month'] == 0
    assert result.loc[1, 'churn_next_month'] == 1
    assert result.loc[2:, 'churn_next_month'].isna().all()
    assert result.loc[1, 'prediction_month'] == pd.Timestamp('2024-03-01')


def test_gap_is_not_next_month():
    result = build_next_month_target(frame([('A','2024-01-01',0), ('A','2024-03-01',1)]))
    assert result['churn_next_month'].isna().all()


@pytest.mark.parametrize('rows', [
    [('A','2024-01-01',0), ('A','2024-01-01',1)],
    [('A','2024-01-01',1), ('A','2024-02-01',0)],
    [('A','2024-01-01',2)],
    [('A','2024-01-15',0)],
    [('A','2024-01-01',None)],
])
def test_invalid_histories_rejected(rows):
    with pytest.raises(ValueError):
        build_next_month_target(frame(rows))


def test_original_dataset():
    raw = pd.read_csv(ROOT / 'data' / 'saas_customer_churn.csv')
    data = build_next_month_target(raw)
    labels = data['churn_next_month']
    assert len(data) == 22082
    assert labels.notna().sum() == 19082
    assert labels.eq(1).sum() == 2202
    assert labels.eq(0).sum() == 16880
    assert data.loc[data['churn'].eq(1), 'churn_next_month'].isna().all()
    latest_active = data['billing_month'].eq(data['billing_month'].max()) & data['churn'].eq(0)
    assert latest_active.sum() == 355
    assert labels[latest_active].isna().all()
