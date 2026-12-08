"""Unfitted model factories. Fit only on the chronological training partition."""
import numpy as np
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBClassifier

if __package__:
    from .engineer_features import CATEGORICAL_FEATURES, NUMERIC_FEATURES, model_inputs
else:
    from engineer_features import CATEGORICAL_FEATURES, NUMERIC_FEATURES, model_inputs


def build_preprocessor(scale=False):
    numeric = [('imputer', SimpleImputer(strategy='median', keep_empty_features=True))]
    if scale:
        numeric.append(('scaler', StandardScaler()))
    categorical = Pipeline([
        ('imputer', SimpleImputer(strategy='constant', fill_value='__MISSING__')),
        ('encoder', OneHotEncoder(handle_unknown='ignore', sparse_output=False)),
    ])
    return ColumnTransformer([
        ('numeric', Pipeline(numeric), NUMERIC_FEATURES),
        ('categorical', categorical, CATEGORICAL_FEATURES),
    ], remainder='drop')


def build_pipelines(seed=42):
    """Independent preprocessing per model; no fitted state is shared."""
    estimators = {
        'dummy': DummyClassifier(strategy='prior'),
        'logistic_regression': LogisticRegression(max_iter=2000, random_state=seed),
        'xgboost': XGBClassifier(n_estimators=200, max_depth=3, learning_rate=0.05,
                                 subsample=0.9, colsample_bytree=0.9,
                                 objective='binary:logistic', eval_metric='logloss',
                                 tree_method='hist', random_state=seed, n_jobs=2),
    }
    return {name: Pipeline([('preprocessor', build_preprocessor(name == 'logistic_regression')),
                            ('classifier', estimator)]) for name, estimator in estimators.items()}


def main():
    """Smoke test only. Does not tune models, evaluate test data or save artifacts."""
    import pandas as pd
    from prepare_features import DATA_PATH, build_next_month_target
    from engineer_features import engineer_features
    from split_data import chronological_split
    parts = chronological_split(engineer_features(build_next_month_target(pd.read_csv(DATA_PATH))))
    X_train = model_inputs(parts['train'])
    y_train = parts['train'].churn_next_month.astype(int)
    X_val = model_inputs(parts['validation'])
    print(f'Training records: {len(X_train):,}')
    print(f'Validation records: {len(X_val):,}')
    for name, pipeline in build_pipelines().items():
        pipeline.fit(X_train, y_train)
        p = pipeline.predict_proba(X_val)[:, 1]
        assert len(p) == len(X_val) and np.isfinite(p).all() and ((p >= 0) & (p <= 1)).all()
        print(f'{name}: fit and validation probability smoke test passed')
    print('No final test evaluation or production model artifacts generated.')


if __name__ == '__main__':
    main()
