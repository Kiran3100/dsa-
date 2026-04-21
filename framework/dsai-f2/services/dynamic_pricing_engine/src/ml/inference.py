import sys
import os
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
if project_root not in sys.path:
    sys.path.append(project_root)

import joblib
import pandas as pd
import mlflow.pyfunc
from config.config import DATA_PATH
from config.config_service import get_active_config
from mlflow.tracking import MlflowClient

FEATURE_COLUMNS = [
    "price",
    "competitor_price",
    "inventory_level",
    "price_diff_pct"
]
MODEL_CACHE = None
def load_model(model_name="linear", version="v1.0"):
    config = get_active_config()
    global MODEL_CACHE
    
    if MODEL_CACHE is not None:
        return MODEL_CACHE

    use_registry = config.get("mlflow", {}).get("use_registry", False)

    # ---------------------------------------------------
    # LOAD FROM MLFLOW REGISTRY (Production)
    # ---------------------------------------------------
    if use_registry:
        try:
           # registry_model = config["mlflow"]["registry_model_name"]
            # registry_model = f"dynamic_pricing_model_{model_name}"
            registry_model = f"dynamic_pricing_{model_name}"
            model_uri = f"models:/{registry_model}/Production"
            print(f" Loading Production Model from MLflow Registry: {model_uri}")

            MODEL_CACHE = mlflow.pyfunc.load_model(model_uri)

            return MODEL_CACHE
        except Exception as e:
            print("MLflow registry load failed. Falling back to local model.")
            print(e)

    # ---------------------------------------------------
    # FALLBACK → LOCAL MODEL
    # ---------------------------------------------------
    model_path = os.path.join(
        project_root,
        DATA_PATH,
        f"ml/models/{model_name}_{version}.pkl"
    )
    print(f"Loading Local Model: {model_path}")
    return joblib.load(model_path)

def predict_demand(model, price, competitor_price, inventory_level, price_diff_pct):

    # ======================================
    # SAFE IMPUTATION (MATCH TRAINING)
    # ======================================
    if competitor_price is None:
        competitor_price = price

    if inventory_level is None:
        inventory_level = 0

    if price_diff_pct is None:
        price_diff_pct = 0

    # replace NaN explicitly
    competitor_price = price if pd.isna(competitor_price) else competitor_price
    inventory_level = 0 if pd.isna(inventory_level) else inventory_level
    price_diff_pct = 0 if pd.isna(price_diff_pct) else price_diff_pct

    # ======================================
    # CREATE DATAFRAME FOR PREDICTION
    # ======================================
    X = pd.DataFrame([{
        "price": price,
        "competitor_price": competitor_price if competitor_price else price,
        "inventory_level": inventory_level if inventory_level else 0,
        "price_diff_pct": price_diff_pct if price_diff_pct else 0
    }])

    return model.predict(X)[0]

def get_model_metrics(model_name):
    client = MlflowClient()
    experiment = client.get_experiment_by_name("dynamic_pricing_models")
    runs = client.search_runs(
        experiment_ids=[experiment.experiment_id])

    #print(f"MLflow metrics for model {model_name}: {runs[0].data.metrics if runs else 'No runs found'}")
    if runs:
        run = runs[0]
        return {
            "r2": run.data.metrics.get("r2"),
            "mae": run.data.metrics.get("mae")
        }

    return {"r2": None, "mae": None}

def reload_model():
    global MODEL_CACHE
    MODEL_CACHE = None
    print("Model cache cleared")
