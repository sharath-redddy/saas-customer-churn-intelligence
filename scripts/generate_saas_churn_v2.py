"""Versioned synthetic SaaS simulation; never overwrites V1 by default."""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'data/saas_customer_churn_v2.csv'
SEED = 42


def generate(seed=SEED):
    rng = np.random.default_rng(seed)
    months = pd.date_range('2024-01-01', periods=18, freq='MS')
    industries = ['Technology','Finance','Healthcare','Retail','Manufacturing','Education','Professional Services','Logistics']
    regions = ['North America','Europe','Asia Pacific','Latin America','Middle East & Africa']
    sizes = ['Small Business','Mid Market','Enterprise']
    tiers = ['Bronze','Silver','Gold']
    seats_range = [(10,80),(80,300),(300,1000)]
    rows = []
    for cid, start in enumerate([0]*3000 + [m for m in range(1,18) for _ in range(80)], 1):
        industry = rng.choice(industries)
        region = rng.choice(regions, p=[.35,.25,.25,.08,.07])
        size = int(rng.choice(3,p=[.55,.32,.13]))
        tier = int(rng.choice(3,p=[.45,.38,.17]))
        monthly = rng.random() < .58
        seats = int(rng.integers(*seats_range[size]))
        tenure = int(rng.integers(1,18)) if start == 0 else 1
        baseline = rng.normal(65 + [-5,0,5][tier], 12)
        adoption_base = rng.uniform(.55,.95)
        stress = rng.normal(0,.6)
        fragility = rng.normal(0,.55)
        for m in range(start,18):
            # Persistent, mean-reverting stress with occasional independent shocks.
            stress = .83*stress + rng.normal(0,.38)
            if rng.random() < .07: stress += rng.uniform(.7,1.7)
            if rng.random() < .09: stress -= rng.uniform(.5,1.3)
            stress = float(np.clip(stress,-2,3))
            usage = int(np.clip(baseline - 13*stress + 3*np.sin(2*np.pi*m/12) + rng.normal(0,5),5,100))
            adoption = np.clip(adoption_base + (usage-65)/120 + rng.normal(0,.035),.08,1)
            active = max(1,int(seats*adoption))
            tickets = int(rng.poisson(max(.3,1.5 + .8*size + 1.3*max(stress,0) + max(45-usage,0)/10)))
            # Seat-based subscription billing; occasional expansion/contraction.
            if m > start and rng.random() < .06:
                seats = max(1,round(seats*rng.uniform(.85,1.18)))
                active = min(active,seats)
            mrr = round([300,900,2200][tier] + seats*[25,45,80][tier],2)
            health = int(np.clip(.6*usage + .25*100*active/seats - .15*min(tickets*8,100),1,100))
            # Stochastic event; no future label is used to construct features.
            logit = -4.6 + .55*monthly + .65*stress + .7*max(55-usage,0)/35 + .18*min(tickets,12) + .35*(tenure<6) + fragility
            p = np.clip(1/(1+np.exp(-logit)),.003,.22)
            churn = int(rng.random() < p)
            rows.append((f'CUST-{cid:05d}',months[m].strftime('%Y-%m-%d'),industry,region,sizes[size],tiers[tier],'Monthly' if monthly else 'Annual',seats,active,tickets,usage,health,tenure,mrr,churn,'Churned' if churn else 'Active'))
            tenure += 1
            if churn: break
    columns = 'company_id billing_month industry region company_size subscription_tier contract_type seats_purchased active_users support_tickets feature_usage_score account_health_score tenure_months mrr churn customer_status'.split()
    return pd.DataFrame(rows,columns=columns)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=OUTPUT)
    parser.add_argument('--seed',type=int,default=SEED)
    args=parser.parse_args()
    if args.output.resolve()==(ROOT/'data/saas_customer_churn.csv').resolve():
        parser.error('Refusing to overwrite the canonical V1 dataset; generate a candidate first.')
    data=generate(args.seed)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    data.to_csv(args.output,index=False)
    monthly=data.groupby('billing_month').agg(observed=('company_id','size'),churn_events=('churn','sum'))
    monthly['closing_active']=monthly.observed-monthly.churn_events
    monthly['event_rate']=monthly.churn_events/monthly.observed
    print(monthly.to_string())
    print(f'Rows: {len(data):,}; companies: {data.company_id.nunique():,}; churn events: {data.churn.sum():,}; latest active: {monthly.closing_active.iloc[-1]:,}')
    print(f'Customer-month event rate: {data.churn.mean():.2%}; cumulative company churn: {data.churn.sum()/data.company_id.nunique():.2%}')
    print(f'Saved {args.output}')

if __name__=='__main__': main()
