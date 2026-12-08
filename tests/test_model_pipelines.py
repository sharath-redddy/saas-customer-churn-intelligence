import joblib
import numpy as np
import pandas as pd
import pytest
from scripts.engineer_features import engineer_features, model_inputs, NUMERIC_FEATURES
from scripts.prepare_features import DATA_PATH, build_next_month_target
from scripts.split_data import chronological_split
from scripts.model_pipelines import build_pipelines


@pytest.fixture(scope='module')
def partitions():
    return chronological_split(engineer_features(build_next_month_target(pd.read_csv(DATA_PATH))))


@pytest.fixture(scope='module')
def fitted(partitions):
    train = partitions['train']
    models = build_pipelines()
    for model in models.values():
        model.fit(model_inputs(train), train.churn_next_month.astype(int))
    return models


@pytest.mark.parametrize('name', ['dummy', 'logistic_regression', 'xgboost'])
def test_validation_probabilities(name, fitted, partitions):
    p = fitted[name].predict_proba(model_inputs(partitions['validation']))
    assert p.shape == (len(partitions['validation']), 2)
    assert np.isfinite(p).all() and ((p >= 0) & (p <= 1)).all()
    np.testing.assert_allclose(p.sum(axis=1), 1, atol=1e-6)


def test_training_only_statistics_and_categories(fitted, partitions):
    train = model_inputs(partitions['train'])
    pre = fitted['logistic_regression'].named_steps['preprocessor']
    imputer = pre.named_transformers_['numeric'].named_steps['imputer']
    np.testing.assert_allclose(imputer.statistics_, train[NUMERIC_FEATURES].median().to_numpy())
    encoder = pre.named_transformers_['categorical'].named_steps['encoder']
    assert set(encoder.categories_[0]) == set(train.industry.unique())
    before = imputer.statistics_.copy()
    val = model_inputs(partitions['validation'])
    val['industry'] = 'UNSEEN_VALIDATION_ONLY'
    val['mrr'] = 99999999.0
    pre.transform(val)
    np.testing.assert_array_equal(before, imputer.statistics_)
    assert 'UNSEEN_VALIDATION_ONLY' not in encoder.categories_[0]


def test_missing_and_unknown_inputs(fitted, partitions):
    x = model_inputs(partitions['validation']).head(5)
    x['industry'] = 'UNSEEN_CATEGORY'
    x['region'] = np.nan
    x['mrr'] = np.nan
    for model in fitted.values():
        assert np.isfinite(model.predict_proba(x)).all()


def test_scaling_only_logistic(fitted):
    for name, model in fitted.items():
        steps = model.named_steps['preprocessor'].named_transformers_['numeric'].named_steps
        assert ('scaler' in steps) == (name == 'logistic_regression')


def test_independent_preprocessors():
    models = build_pipelines()
    assert len({id(m.named_steps['preprocessor']) for m in models.values()}) == 3


def test_pipeline_round_trip(fitted, partitions, tmp_path):
    x = model_inputs(partitions['validation']).head(10)
    for name, model in fitted.items():
        path = tmp_path / f'{name}.joblib'
        joblib.dump(model, path)
        np.testing.assert_allclose(joblib.load(path).predict_proba(x), model.predict_proba(x))
