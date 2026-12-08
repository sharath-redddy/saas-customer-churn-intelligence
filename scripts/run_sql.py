import argparse
from warehouse import ROOT,config,render,validate,RAW,PRED,pd
STAGES={'init':['01','05'],'analytics':['02','03','04'],'reporting':['06'],'validate':['validation']}
def main():
    p=argparse.ArgumentParser(); p.add_argument('--stage',choices=[*STAGES,'local'],required=True); a=p.parse_args()
    if a.stage=='local':
        print(validate(pd.read_csv(RAW),pd.read_csv(PRED) if PRED.exists() else None)); print('Local validation passed; no cloud queries executed'); return
    client,project,location=config()
    for prefix in STAGES[a.stage]:
        path=next((ROOT/'sql').glob(prefix+'*.sql'))
        job=client.query(render(path.read_text(encoding='utf-8'),project,location),location=location)
        rows=job.result(); print('Executed',path.name)
        if a.stage=='validate':
            for row in rows: print(dict(row))
if __name__=='__main__': main()
