import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pandas as pd
import joblib
import math
import json
import numpy as np
import mlflow
import mlflow.sklearn
import matplotlib.pyplot as plt

from sklearn.model_selection import train_test_split
from sklearn.metrics import r2_score, mean_absolute_error
from mlflow.tracking import MlflowClient

from config.config import DATA_PATH
from config.config_service import get_active_config
from ml.model_factory import ModelFactory
from ml.hyperparameter_tuner import tune_random_forest, tune_xgboost



# --------------------------------------------
# CLEAN METRIC VALUES
# --------------------------------------------
def clean_metric(x):
    try:
        if x is None:
            return 0.0

        if isinstance(x, (np.floating, np.integer)):
            x = float(x)

        if math.isnan(x) or math.isinf(x):
            return 0.0

        return float(x)

    except:
        return 0.0


# --------------------------------------------
# TRAIN ELASTICITY MODEL
# --------------------------------------------
def train_elasticity_model(model_name="linear",
                           version="v1.0"):

    print(" Training Price Elasticity Model")

    config = get_active_config()

    # ---------------------------------------
    # SETUP MLFLOW
    # ---------------------------------------
    mlflow.set_tracking_uri(config["mlflow"]["tracking_uri"])
    mlflow.set_experiment(config["mlflow"]["experiment_name"])

    # ---------------------------------------
    # LOAD TRAINING DATA
    # ---------------------------------------
    dataset_path = DATA_PATH + "data/golden_training_data.csv"

    df = pd.read_csv(dataset_path)

    print("Golden Dataset Loaded")
    print("Rows:", len(df))

    # ---------------------------------------
    # CLEAN DATA
    # ---------------------------------------
    df["competitor_price"] = df["competitor_price"].fillna(df["price"])
    df["price_diff_pct"] = df["price_diff_pct"].fillna(0)
    df["inventory_level"] = df["inventory_level"].fillna(0)

    df = df.dropna()

    # ---------------------------------------
    # FEATURES
    # ---------------------------------------
    feature_cols = [
        "price",
        "competitor_price",
        "inventory_level",
        "price_diff_pct"
    ]

    X = df[feature_cols]
    y = df["demand_qty"]

    mlflow.log_params({
        "features_used": ",".join(feature_cols)
    })

    # ---------------------------------------
    # TRAIN TEST SPLIT
    # ---------------------------------------
    X_train, X_test, y_train, y_test = train_test_split(
        X, y,
        test_size=0.2,
        random_state=42
    )

    # ---------------------------------------
    # MODEL CREATION
    # ---------------------------------------
    #model = ModelFactory.create(model_name)
    # ---------------------------------------
    # MODEL CREATION / HYPERPARAMETER TUNING
    # ---------------------------------------
    enable_hyperparameter_tuning = json.loads(str(config["ml_training"]["enable_hyperparameter_tuning"]).lower())
    best_params = {}
    if model_name == "rf" and enable_hyperparameter_tuning:
        print("Running RandomForest hyperparameter tuning")
        model, best_params = tune_random_forest(X_train, y_train)
    elif model_name == "xgboost" and enable_hyperparameter_tuning:
        print("Running XGBoost hyperparameter tuning")
        model, best_params = tune_xgboost(X_train, y_train)
    else:
        model = ModelFactory.create(model_name)

    # ---------------------------------------
    # START MLFLOW RUN
    # ---------------------------------------
    # To Ensure previous run of Mlflow closed
    if mlflow.active_run():
        mlflow.end_run()
    with mlflow.start_run(run_name=f"{model_name}_{version}"):
        # -----------------------------------
        # LOG PARAMETERS
        # -----------------------------------
        mlflow.log_params({
            "model_name": model_name,
            "model_version": version,
            "dataset_rows": len(df),
            "features": ",".join(feature_cols),
            "train_size": len(X_train),
            "test_size": len(X_test),
            "pricing_strategy": "hybrid",
            "tolerance": config["pricing"]["tolerance"],
            "dataset_name": "golden_training_data",
            "dataset_version": "v1"
        })

        # -----------------------------------
        # TRAIN MODEL
        # -----------------------------------
        model.fit(X_train, y_train)

        preds = model.predict(X_test)

        r2 = clean_metric(r2_score(y_test, preds))
        mae = clean_metric(mean_absolute_error(y_test, preds))

        mlflow.log_metric("r2", r2)
        mlflow.log_metric("mae", mae)
        
        if best_params:
         mlflow.log_params(best_params)
       
        print("Model Performance")
        print("R2 :", round(r2, 3))
        print("MAE:", round(mae, 3))

        # -----------------------------------
        # LOG METRICS
        # -----------------------------------
        mlflow.log_metrics({
            "r2": r2,
            "mae": mae
        })

        # -----------------------------------
        # SAVE MODEL LOCALLY
        # -----------------------------------
        model_path = DATA_PATH + f"ml/models/{model_name}_{version}.pkl"

        joblib.dump(model, model_path)

        print("Model saved:", model_path)

        # -----------------------------------
        # LOG MODEL TO MLFLOW
        # -----------------------------------
        # Log model
        if model_name == "xgboost":
            mlflow.xgboost.log_model(model, "model")
        else:
            mlflow.sklearn.log_model(model, "model")

        run_id = mlflow.active_run().info.run_id
       # mlflow.sklearn.log_model(
       #     model,
       #     artifact_path=model_name
       # )

        if hasattr(model, "feature_importances_"):

            importance = model.feature_importances_

            plt.figure()
            plt.bar(feature_cols, importance)
            plt.xticks(rotation=45)
            plt.title("Feature Importance")

            plt.tight_layout()
            plt.savefig("feature_importance.png")

            mlflow.log_artifact("feature_importance.png")
            print("Model logged to MLflow")

    # -----------------------------------
    # Register model TO MLFLOW
    # -----------------------------------
    #model_name_registry = config["mlflow"]["registry_model_name"]
    model_name_registry = f"dynamic_pricing_{model_name}"
    model_uri = f"runs:/{run_id}/model"
    registered_model = mlflow.register_model(
        model_uri,
        model_name_registry
    )
    print(f" Model registered: {model_name_registry}")
    print(f"Version: {registered_model.version}")
    
    # -----------------------------------
    # Remove model to staging
    # -----------------------------------
    client = MlflowClient()

    client.transition_model_version_stage(
        name=model_name_registry,
        version=registered_model.version,
        stage="Staging"
    )

    return {
        "model_name": str(model_name),
        "version": str(version),
        "r2": r2,
        "mae": mae
    }