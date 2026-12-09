import numpy as np
import pandas as pd
import pytest
from scripts.engineer_features import engineer_features, model_inputs, FEATURE_COLUMNS
from scripts.prepare_features import DATA_PATH, build_next_month_target


def sample():
    base = dict(industry='Tech', region='Asia', company_size='Small', subscription_tier='Gold', contract_type='Annual', seats_purchased=100, active_users=50, support_tickets=2, tenure_months=4, mrr=1000, churn=0)
    return pd.DataFrame([dict(base, company_id=c, billing_month=m, feature_usage_score=u) for c,m,u in [('A','2024-03-01',30),('B','2024-02-01',80),('A','2024-01-01',70),('A','2024-02-01',50),('B','2024-04-01',90)]])


def test_history_and_sorting():
    d = engineer_features(sample())
    assert d.loc[1, 'feature_usage_score_previous'] == 70
    assert d.loc[1, 'feature_usage_score_change'] == -20
    assert d.loc[2, 'feature_usage_score_previous'] == 50
    assert d.loc[0, 'user_adoption_rate'] == .5


def test_no_cross_company_or_gap_history():
    d = engineer_features(sample())
    assert d.loc[[0,3,4], 'has_previous_month'].eq(0).all()
    assert d.loc[[0,3,4], 'mrr_previous'].isna().all()
    assert d.loc[[0,3,4], 'mrr_change'].isna().all()


def test_future_invariance():
    raw = sample()
    cutoff = '2024-02-01'
    early = engineer_features(raw.loc[raw.billing_month <= cutoff])
    raw.loc[raw.billing_month > cutoff, 'feature_usage_score'] = 99
    full = engineer_features(raw)
    pd.testing.assert_frame_equal(model_inputs(early).reset_index(drop=True), model_inputs(full.loc[full.billing_month <= pd.Timestamp(cutoff)]).reset_index(drop=True))


def test_allowlist_and_label_independence():
    raw = sample().assign(churn_next_month=1, prediction_month='2025-01-01', customer_status='Active', account_health_score=50, health_segment='High', churn_risk_reason='Other')
    a = model_inputs(engineer_features(raw))
    b = model_inputs(engineer_features(raw.assign(churn=1, churn_next_month=0, account_health_score=99)))
    assert list(a.columns) == FEATURE_COLUMNS
    assert len(a.columns) == 21
    pd.testing.assert_frame_equal(a,b)


@pytest.mark.parametrize('column,value', [('seats_purchased',0),('active_users',101),('mrr',-1),('feature_usage_score',101),('support_tickets',np.inf)])
def test_invalid_numeric(column,value):
    raw = sample()
    raw[column] = value
    with pytest.raises(ValueError):
        engineer_features(raw)


def test_missing_measurement_preserved():
    raw = sample()
    raw['mrr'] = np.nan
    assert engineer_features(raw).mrr.isna().all()


def test_duplicate_rejected():
    raw = sample()
    with pytest.raises(ValueError):
        engineer_features(pd.concat([raw,raw.iloc[:1]]))


def test_original_data():
    data = engineer_features(build_next_month_target(pd.read_csv(DATA_PATH.with_name("saas_customer_churn.csv"))))
    labeled = data.loc[data.churn_next_month.notna()]
    assert len(labeled) == 19082
    assert len(model_inputs(labeled)) == 19082
    assert labeled.has_previous_month.sum() == 16525
    assert not np.isinf(model_inputs(labeled).select_dtypes(include='number')).any().any()
