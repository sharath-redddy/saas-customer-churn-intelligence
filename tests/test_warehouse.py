import pandas as pd
import pytest
from scripts.warehouse import RAW,validate,render,PRED_COLUMNS

def test_raw():
    assert validate(pd.read_csv(RAW))==dict(records=50276,companies=4360,churn_events=1767,latest_active=2593)

def test_duplicate():
    raw=pd.read_csv(RAW); raw=pd.concat([raw,raw.iloc[:1]])
    with pytest.raises(ValueError,match='Duplicate'): validate(raw)

def test_render():
    assert render('`{{PROJECT}}.x` {{LOCATION}}','example-project','US')=='`example-project.x` US'
    with pytest.raises(ValueError): render('', 'bad;project','US')

def test_prediction_contract():
    raw=pd.read_csv(RAW); active=raw[(raw.billing_month==raw.billing_month.max()) & (raw.churn==0)]
    pred=active[['company_id','billing_month']].copy(); pred['prediction_month']='2025-07-01'; pred['churn_probability']=0.2; pred['predicted_churn']=1; pred['model_risk_category']='High Risk'; pred['model_version']='fixture'
    validate(raw,pred[PRED_COLUMNS])
    with pytest.raises(ValueError,match='cover exactly'): validate(raw,pred.iloc[:-1])
    with pytest.raises(ValueError,match='Duplicate'): validate(raw,pd.concat([pred,pred.iloc[:1]]))
