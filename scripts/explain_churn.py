"""Explain the selected base model's log-odds, not causal effects or calibrated probabilities."""
import joblib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import shap
from prepare_features import ROOT,DATA_PATH,build_next_month_target
from engineer_features import engineer_features,model_inputs
from split_data import chronological_split
from predict_churn import score_history


def main():
    bundle=joblib.load(ROOT/'models/churn_pipeline.joblib')
    raw=pd.read_csv(DATA_PATH)
    data=engineer_features(build_next_month_target(raw))
    train=chronological_split(data)['train']
    latest=data.loc[data.billing_month.eq(data.billing_month.max()) & data.churn.eq(0)]
    pipe=bundle['pipeline']; pre=pipe.named_steps['preprocessor']; model=pipe.named_steps['classifier']
    names=pre.get_feature_names_out()
    x=pre.transform(model_inputs(latest)); background=pre.transform(model_inputs(train.sample(min(100,len(train)),random_state=42)))
    if bundle['model_name']=='xgboost':
        exp=shap.TreeExplainer(model,data=background,feature_perturbation='interventional',model_output='raw')(x)
    else:
        exp=shap.LinearExplainer(model,background)(x)
    exp.feature_names=list(names)
    scores=score_history(raw,bundle).reset_index(drop=True)
    rows=[]
    for i,row in scores.iterrows():
        for j in np.argsort(np.abs(exp.values[i]))[-5:][::-1]:
            rows.append({'company_id':row.company_id,'billing_month':row.billing_month,'model_version':row.model_version,'feature':names[j],'shap_log_odds':float(exp.values[i,j]),'transformed_value':float(x[i,j]),'churn_probability':row.churn_probability})
    out=ROOT/'outputs'
    pd.DataFrame(rows).to_csv(out/'customer_explanations.csv',index=False)
    pd.DataFrame({'feature':names,'mean_abs_shap_log_odds':np.abs(exp.values).mean(axis=0)}).sort_values('mean_abs_shap_log_odds',ascending=False).to_csv(out/'shap_global_importance.csv',index=False)
    shap.plots.beeswarm(exp,max_display=15,show=False); plt.tight_layout(); plt.savefig(out/'shap_summary.png',dpi=150); plt.close()
    print(f'Explained {len(latest)} active accounts; SHAP values represent base-model log-odds, not causation.')

if __name__=='__main__': main()
