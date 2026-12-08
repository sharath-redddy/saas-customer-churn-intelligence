"""Integration tests; run training, prediction and explainability first."""
import json
import joblib
import numpy as np
import pandas as pd
import pytest
from scripts.prepare_features import ROOT, DATA_PATH
from scripts.predict_churn import score_history

@pytest.fixture(scope='module')
def artifacts():
    return joblib.load(ROOT/'models/churn_pipeline.joblib'), pd.read_csv(DATA_PATH)

def test_saved_inference(artifacts):
    bundle,raw=artifacts
    scored=score_history(raw,bundle)
    assert len(scored)==355 and scored.company_id.is_unique
    assert scored.churn_probability.between(0,1).all()
    assert scored.prediction_month.eq(pd.Timestamp('2025-07-01')).all()
    assert (scored.predicted_churn==(scored.churn_probability>=bundle['threshold']).astype(int)).all()
    assert scored.loc[scored.predicted_churn.eq(1),'model_risk_category'].eq('High Risk').all()
    expected=pd.read_csv(ROOT/'outputs/churn_predictions.csv')
    np.testing.assert_allclose(scored.churn_probability,expected.churn_probability)
    assert scored.company_id.tolist()==expected.company_id.tolist()

def test_invalid_input(artifacts):
    bundle,raw=artifacts
    with pytest.raises(ValueError):
        score_history(raw.drop(columns='industry'),bundle)
    with pytest.raises(ValueError):
        score_history(raw.loc[raw.billing_month<'2025-01-01'],bundle)

def test_unseen_and_missing_inference(artifacts):
    bundle,raw=artifacts
    raw=raw.copy(); raw.loc[raw.billing_month.eq('2025-06-01'),'industry']='NEW_INDUSTRY'
    raw.loc[raw.billing_month.eq('2025-06-01'),'mrr']=np.nan
    assert score_history(raw,bundle).churn_probability.between(0,1).all()

def test_metrics_match_metadata(artifacts):
    bundle,_=artifacts
    meta=json.loads((ROOT/'models/model_metadata.json').read_text())
    m=pd.read_csv(ROOT/'outputs/model_metrics.csv').iloc[0]
    assert m.model==bundle['model_name']==meta['model_name']
    for k in ['accuracy','precision','recall','f1','roc_auc','average_precision','brier','threshold']:
        assert m[k]==pytest.approx(meta['test_metrics'][k])
    cm=pd.read_csv(ROOT/'outputs/confusion_matrix.csv',index_col=0).to_numpy()
    assert cm.sum()==1809 and cm[1].sum()==171
    assert cm[1,1]/cm[1].sum()==pytest.approx(m.recall)

def test_model_selected_on_validation(artifacts):
    bundle,_=artifacts
    comp=pd.read_csv(ROOT/'outputs/model_comparison.csv')
    valid=comp.loc[comp.split.eq('validation_selection') & comp.model.ne('dummy')]
    assert valid.sort_values('average_precision',ascending=False).iloc[0].model==bundle['model_name']
    threshold=pd.read_csv(ROOT/'outputs/threshold_analysis.csv')
    assert threshold.sort_values(['f1','recall','threshold'],ascending=[False,False,True]).iloc[0].threshold==pytest.approx(bundle['threshold'])

def test_shap_outputs(artifacts):
    bundle,_=artifacts
    exp=pd.read_csv(ROOT/'outputs/customer_explanations.csv')
    assert len(exp)==355*5 and exp.company_id.nunique()==355
    assert exp.model_version.eq(bundle['model_version']).all()
    assert np.isfinite(exp.shap_log_odds).all()
