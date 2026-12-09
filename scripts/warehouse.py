"""Configure BigQuery and validate local snapshot files before loading."""
import os,re
from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'data/saas_customer_churn_v2.csv'
PRED=ROOT/'outputs/churn_predictions.csv'
RAW_COLUMNS='company_id billing_month industry region company_size subscription_tier contract_type seats_purchased active_users support_tickets feature_usage_score account_health_score tenure_months mrr churn customer_status'.split()
PRED_COLUMNS='company_id billing_month prediction_month churn_probability predicted_churn model_risk_category model_version'.split()

def validate(raw,pred=None):
    if list(raw.columns)!=RAW_COLUMNS or raw.empty or raw.isna().any().any(): raise ValueError('Invalid raw schema or missing values')
    if raw.duplicated(['company_id','billing_month']).any(): raise ValueError('Duplicate raw keys')
    dates=pd.to_datetime(raw.billing_month,format='%Y-%m-%d',errors='raise')
    if not dates.dt.day.eq(1).all() or not raw.churn.isin([0,1]).all() or not raw.seats_purchased.gt(0).all(): raise ValueError('Invalid raw dates, churn or seats')
    if not raw.active_users.between(0,raw.seats_purchased).all() or not raw.mrr.ge(0).all(): raise ValueError('Invalid raw usage or MRR')
    if pred is not None:
        if list(pred.columns)!=PRED_COLUMNS or pred.empty or pred.isna().any().any(): raise ValueError('Invalid prediction schema')
        if pred.duplicated(['company_id','billing_month']).any(): raise ValueError('Duplicate prediction keys')
        if not pred.churn_probability.between(0,1).all() or not pred.predicted_churn.isin([0,1]).all(): raise ValueError('Invalid probabilities/classes')
        if not pred.model_risk_category.isin(['Low Risk','Medium Risk','High Risk']).all() or not pred.predicted_churn.eq(pred.model_risk_category.eq('High Risk').astype(int)).all() or pred.model_version.nunique()!=1: raise ValueError('Invalid risk category or mixed versions')
        month=pd.to_datetime(pred.billing_month,format='%Y-%m-%d'); future=pd.to_datetime(pred.prediction_month,format='%Y-%m-%d')
        if not month.eq(dates.max()).all() or not future.eq(month+pd.offsets.MonthBegin(1)).all(): raise ValueError('Invalid prediction horizon')
        expected=set(raw.loc[dates.eq(dates.max()) & raw.churn.eq(0),'company_id'])
        if set(pred.company_id)!=expected: raise ValueError('Predictions must cover exactly latest active accounts')
    return {'records':len(raw),'companies':raw.company_id.nunique(),'churn_events':int(raw.churn.sum()),'latest_active':int((dates.eq(dates.max()) & raw.churn.eq(0)).sum())}

def render(sql,project,location):
    if not re.fullmatch(r'[a-z][a-z0-9-]{4,28}[a-z0-9]',project) or not re.fullmatch(r'[A-Za-z0-9-]+',location): raise ValueError('Invalid project or location')
    return sql.replace('{{PROJECT}}',project).replace('{{LOCATION}}',location)

def config():
    from dotenv import load_dotenv
    from google.cloud import bigquery
    load_dotenv(ROOT/'.env')
    project=os.environ.get('BQ_PROJECT_ID',''); location=os.environ.get('BQ_LOCATION','US')
    render('',project,location)
    return bigquery.Client(project=project,location=location),project,location

def load_snapshot(path,dataset,table):
    from google.cloud import bigquery
    client,project,location=config()
    target=f'{project}.{dataset}.{table}'
    schema=client.get_table(target).schema
    cfg=bigquery.LoadJobConfig(schema=schema,source_format=bigquery.SourceFormat.CSV,skip_leading_rows=1,write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,autodetect=False,max_bad_records=0)
    with path.open('rb') as f: job=client.load_table_from_file(f,target,job_config=cfg,location=location)
    job.result(); print(f'Loaded {job.output_rows} rows into {target}')
