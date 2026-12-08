from warehouse import RAW,validate,load_snapshot,pd
if __name__=='__main__':
    print(validate(pd.read_csv(RAW)))
    load_snapshot(RAW,'saas_churn_raw','saas_customer_churn_raw')
