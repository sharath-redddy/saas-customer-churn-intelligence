"""Train three candidates; select on validation; evaluate frozen models on test."""
import hashlib
import json
import platform
from pathlib import Path
from importlib.metadata import version
import joblib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, average_precision_score, brier_score_loss, classification_report,
    confusion_matrix, ConfusionMatrixDisplay, RocCurveDisplay, PrecisionRecallDisplay)
from sklearn.calibration import CalibrationDisplay
from sklearn.inspection import permutation_importance
from prepare_features import ROOT, DATA_PATH, build_next_month_target
from engineer_features import engineer_features, model_inputs, FEATURE_COLUMNS
from split_data import chronological_split, split_summary
from model_pipelines import build_pipelines
from predict_churn import logit, probabilities, score_history

OUT = ROOT/'outputs'
MODELS = ROOT/'models'


def metrics(y,p,t):
    pred = p >= t
    return dict(accuracy=accuracy_score(y,pred), precision=precision_score(y,pred,zero_division=0),
                recall=recall_score(y,pred,zero_division=0), f1=f1_score(y,pred,zero_division=0),
                roc_auc=roc_auc_score(y,p), average_precision=average_precision_score(y,p),
                brier=brier_score_loss(y,p), threshold=float(t))


def thresholds(y,p):
    grid = np.unique(np.r_[np.arange(.01,1,.01), .5])
    rows=[]
    for t in grid:
        m=metrics(y,p,t)
        tn,fp,fn,tp=confusion_matrix(y,p>=t,labels=[0,1]).ravel()
        rows.append({**m,'tn':tn,'fp':fp,'fn':fn,'tp':tp,'flagged':int(fp+tp)})
    return pd.DataFrame(rows)


def xy(frame):
    return model_inputs(frame), frame.churn_next_month.astype(int)


def fit_candidate(pipe, train, calibration, selection):
    X,y=xy(train); pipe.fit(X,y)
    Xc,yc=xy(calibration); Xs,ys=xy(selection)
    raw=pipe.predict_proba(Xs)[:,1]
    cal=LogisticRegression(C=1e3).fit(logit(pipe.predict_proba(Xc)[:,1]),yc)
    adjusted=cal.predict_proba(logit(raw))[:,1]
    # Do not accept a reversed risk ranking or worse held-out Brier score.
    use=cal.coef_[0,0]>0 and brier_score_loss(ys,adjusted)<brier_score_loss(ys,raw)
    bundle={'pipeline':pipe,'calibrator':cal if use else None}
    p=probabilities(bundle,Xs)
    table=thresholds(ys,p)
    best=table.sort_values(['f1','recall','threshold'],ascending=[False,False,True]).iloc[0]
    bundle['threshold']=float(best.threshold)
    return bundle,table,metrics(ys,p,bundle['threshold'])


def saveplot(name):
    plt.tight_layout(); plt.savefig(OUT/name,dpi=150); plt.close()


def main():
    OUT.mkdir(exist_ok=True); MODELS.mkdir(exist_ok=True)
    raw=pd.read_csv(DATA_PATH)
    parts=chronological_split(engineer_features(build_next_month_target(raw)))
    split_summary(parts).to_csv(OUT/'split_summary.csv',index=False)
    train,val,test=[parts[k] for k in ('train','validation','test')]
    calibration=val.loc[val.billing_month.eq(val.billing_month.min())]
    selection=val.loc[val.billing_month.gt(val.billing_month.min())]
    bundles={}; comparisons=[]; tables={}
    for name,pipe in build_pipelines().items():
        b,table,m=fit_candidate(pipe,train,calibration,selection)
        bundles[name]=b; tables[name]=table
        comparisons.append({'model':name,'split':'validation_selection','calibrated':b['calibrator'] is not None,**m})
    # Baseline is a benchmark, not a deployable candidate.
    chosen=max(('logistic_regression','xgboost'),key=lambda n: next(r['average_precision'] for r in comparisons if r['model']==n))
    bundle=bundles[chosen]
    tag=hashlib.sha256(DATA_PATH.read_bytes()+Path(__file__).read_bytes()+chosen.encode()).hexdigest()[:12]
    bundle.update(features=FEATURE_COLUMNS,model_name=chosen,model_version=tag,
                  first_scoring_month=str(test.billing_month.min().date()))
    Xt,yt=xy(test)
    for name,b in bundles.items():
        p=probabilities(b,Xt)
        comparisons.append({'model':name,'split':'test','calibrated':b['calibrator'] is not None,**metrics(yt,p,b['threshold'])})
    pd.DataFrame(comparisons).to_csv(OUT/'model_comparison.csv',index=False)
    p=probabilities(bundle,Xt); t=bundle['threshold']; pred=p>=t
    final={'model':chosen,**metrics(yt,p,t)}
    pd.DataFrame([final]).to_csv(OUT/'model_metrics.csv',index=False)
    tables[chosen].to_csv(OUT/'threshold_analysis.csv',index=False)
    pd.DataFrame(classification_report(yt,pred,output_dict=True,zero_division=0)).T.to_csv(OUT/'classification_report.csv')
    cm=confusion_matrix(yt,pred,labels=[0,1]); pd.DataFrame(cm,index=['actual_0','actual_1'],columns=['pred_0','pred_1']).to_csv(OUT/'confusion_matrix.csv')
    ConfusionMatrixDisplay(cm).plot(); saveplot('confusion_matrix.png')
    for Display,name in [(RocCurveDisplay,'roc_curve.png'),(PrecisionRecallDisplay,'precision_recall_curve.png'),(CalibrationDisplay,'calibration_curve.png')]:
        fig,ax=plt.subplots()
        for key,b in bundles.items():
            Display.from_predictions(yt,probabilities(b,Xt),name=key,ax=ax)
        saveplot(name)
    tables[chosen].plot(x='threshold',y=['precision','recall','f1']); saveplot('threshold_analysis.png')
    # Independent company-disjoint chronological evaluation with deterministic ID hash.
    def held(frame):
        return frame.company_id.astype(str).map(lambda s:int(hashlib.sha256(s.encode()).hexdigest()[:8],16)%5==0)
    gtrain=train.loc[~held(train)]; gcal=calibration.loc[~held(calibration)]; gsel=selection.loc[~held(selection)]; gtest=test.loc[held(test)]
    assert not set(gtrain.company_id)&set(gtest.company_id)
    gb,_,_=fit_candidate(build_pipelines()[chosen],gtrain,gcal,gsel)
    gx,gy=xy(gtest)
    pd.DataFrame([{'model':chosen,'train_companies':gtrain.company_id.nunique(),'test_companies':gtest.company_id.nunique(),'test_records':len(gtest),**metrics(gy,probabilities(gb,gx),gb['threshold'])}]).to_csv(OUT/'grouped_evaluation.csv',index=False)
    # Permutation importance measures base model ranking, unchanged by positive sigmoid calibration.
    imp=permutation_importance(bundle['pipeline'],Xt,yt,scoring='average_precision',n_repeats=4,random_state=42,n_jobs=1)
    importance=pd.DataFrame({'feature':FEATURE_COLUMNS,'importance':imp.importances_mean,'std':imp.importances_std}).sort_values('importance',ascending=False)
    importance.to_csv(OUT/'feature_importance.csv',index=False)
    importance.head(15).sort_values('importance').plot.barh(x='feature',y='importance',legend=False); saveplot('feature_importance_top15.png')
    joblib.dump(bundle,MODELS/'churn_pipeline.joblib')
    meta={k:v for k,v in bundle.items() if k not in ('pipeline','calibrator')}
    meta.update(dataset_file=DATA_PATH.name, dataset_sha256=hashlib.sha256(DATA_PATH.read_bytes()).hexdigest(), calibration='sigmoid' if bundle['calibrator'] is not None else 'none', calibration_month=str(calibration.billing_month.min().date()),selection_start=str(selection.billing_month.min().date()),selection_end=str(selection.billing_month.max().date()),threshold_policy='maximum validation F1; tie: higher recall, then lower threshold',risk_policy='High >= threshold; Medium >= threshold/2; else Low; operational heuristic',python=platform.python_version(),dependencies={k:version(k) for k in ['pandas','numpy','scikit-learn','xgboost','joblib']},test_metrics=final)
    (MODELS/'model_metadata.json').write_text(json.dumps(meta,indent=2),encoding='utf-8')
    score_history(raw,bundle).to_csv(OUT/'churn_predictions.csv',index=False)
    print(pd.DataFrame(comparisons).to_string(index=False))
    print('Selected:',chosen,'Threshold:',t,'Version:',tag)
    print('Saved model, metrics, plots and latest active predictions.')

if __name__=='__main__':
    main()
