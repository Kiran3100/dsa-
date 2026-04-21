from sklearn.model_selection import RandomizedSearchCV
from sklearn.ensemble import RandomForestRegressor
from xgboost import XGBRegressor


def tune_random_forest(X_train, y_train):
    param_grid = {
        "n_estimators": [100,200,300,400],
        "max_depth": [4,6,8,10],
        "min_samples_split": [2,5,10],
        "min_samples_leaf": [1,2,4],
        "max_features": ["sqrt","log2"]
    }
    model = RandomForestRegressor(random_state=42)

    search = RandomizedSearchCV(
        model,
        param_grid,
        n_iter=20,
        cv=3,
        scoring="neg_mean_absolute_error",
        n_jobs=-1,
        verbose=1
    )

    search.fit(X_train, y_train)
    return search.best_estimator_, search.best_params_


def tune_xgboost(X_train, y_train):
    param_grid = {
        "n_estimators":[200,300,400],
        "max_depth":[3,5,7],
        "learning_rate":[0.01,0.05,0.1],
        "subsample":[0.7,0.8,1.0],
        "colsample_bytree":[0.7,0.8,1.0]
    }
    model = XGBRegressor(random_state=42)
    search = RandomizedSearchCV(
        model,
        param_grid,
        n_iter=20,
        cv=3,
        scoring="neg_mean_absolute_error",
        n_jobs=-1,
        verbose=1
    )

    search.fit(X_train, y_train)
    return search.best_estimator_, search.best_params_