from warehouse import RAW,PRED,validate,load_snapshot,pd
if __name__=='__main__':
    print(validate(pd.read_csv(RAW),pd.read_csv(PRED)))
    load_snapshot(PRED,'saas_churn_ml','customer_churn_predictions')
