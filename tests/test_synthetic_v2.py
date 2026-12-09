from functools import lru_cache
import sys
from pathlib import Path
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from generate_saas_churn_v2 import generate
from prepare_features import build_next_month_target
from engineer_features import engineer_features, model_inputs
from split_data import chronological_split
from warehouse import validate

@lru_cache(maxsize=1)
def candidate(): return generate()

def test_schema_and_population():
    d=candidate(); stats=validate(d)
    assert stats['companies']==4360
    assert d.groupby('company_id').billing_month.min().value_counts().sort_index().tolist()==[3000]+[80]*17
    assert stats['latest_active']>1000
    assert d.churn.sum()/d.company_id.nunique()<.65

def test_histories():
    d=build_next_month_target(candidate())
    gap=d.groupby('company_id').billing_month.diff().dropna().dt.days
    assert gap.between(28,31).all()
    assert d.groupby('company_id').churn.sum().le(1).all()
    assert d.groupby('company_id').tenure_months.diff().dropna().eq(1).all()

def test_existing_pipeline_compatibility():
    d=engineer_features(build_next_month_target(candidate()))
    parts=chronological_split(d)
    assert sum(map(len,parts.values()))==d.churn_next_month.notna().sum()
    assert model_inputs(parts['train']).shape[1]==21
    assert all(p.churn_next_month.nunique()==2 for p in parts.values())

def test_reproducibility():
    pd.testing.assert_frame_equal(candidate(),generate())


def test_promoted_snapshot():
    from prepare_features import DATA_PATH
    pd.testing.assert_frame_equal(pd.read_csv(DATA_PATH), candidate(), check_dtype=False, rtol=1e-10, atol=1e-10)
