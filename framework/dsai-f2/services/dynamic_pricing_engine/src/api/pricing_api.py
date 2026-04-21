import sys
import os
import json
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from config.config import DATA_PATH
from config.settings import reload_settings
from config.config_service import init_config_db, bootstrap_config_from_yaml,get_active_config,create_new_config_version
from config.file_watcher import start_config_watcher

from ingestion.sys_path_resolver import project_root

from fastapi import FastAPI, Query
from typing import Optional
from fastapi.responses import JSONResponse

from app.main import build_master_dataset,run_dynamic_pricing
from ml.inference import reload_model
from services.pricing_service import run_pricing
from services.training_service import run_training_service
from services.training_service import run_golden_data_service
from utils.json_sanitizer import sanitize_for_json
from simulation.ai_vs_rule_simulator import compare_ai_vs_rule
from mlflow.tracking import MlflowClient
from fastapi import HTTPException

app = FastAPI(
    title="Dynamic Pricing Engine API",
    version="1.0.0"
)

@app.get("/health")
def health_check():
    return {"status": "Pricing Engine Running"}

watcher = None

@app.on_event("startup")
def startup_event():
   global watcher
   print("Initializing Config System")
   init_config_db()
   bootstrap_config_from_yaml()
   
   watcher = start_config_watcher()
   print(" Config system ready")

@app.get("/config")
def view_config():
    return get_active_config()

@app.post("/update-config")
def update_config(section: str, key: str, value: str):

    config = get_active_config()

    if section not in config:
        config[section] = {}

    config[section][key] = value

    create_new_config_version(
        config,
        f"Updated {section}.{key} via API"
    )

    return {"status": "Config updated"}

@app.post("/reload-config")
def reload_config():
    new_config = reload_settings()

    return {
        "status": "Configuration reloaded successfully",
        "environment": new_config["system"]["environment"]
    }

# --------------------------------------------------
# RUN PRICING
# --------------------------------------------------
@app.post("/run-pricing")
def run_pricing_api(
    mode: str = Query("rule", description="rule | ai | hybrid"),
    model_name: Optional[str] = Query("linear", description="linear | rf | xgboost"),
    model_version: Optional[str] = Query("v1.0"),
    tolerance: float = 0.05
):

    master, orders_df = build_master_dataset()

    result = run_pricing(
        master_df=master,
        orders_df=orders_df,
        mode=mode,
        model_name=model_name,
        model_version=model_version,
        tolerance=tolerance
    )
    config = get_active_config()
    file_url = config["http_file_server"]["url"]

    response = {
        "status": "success",
        "mode": mode,
        "model_name": model_name,   
        "model_version": model_version,
        "file_path": result[0],
        "file_url": f"{file_url}{result[0]}",
        "summary": result[1]
    }
    return sanitize_for_json(response)

@app.get("/run-rule")
def run_rule():
    try:
        result = run_dynamic_pricing(mode="rule")
        config = get_active_config()
        file_url = config["http_file_server"]["url"]

        return {"status": "success",
                "message": "Rule pricing executed",
                "file_path": result[0],
                "file_url": f"{file_url}{result[0]}",
                "summary": result[1]
              }
    except Exception as e:
        return JSONResponse(
            status_code=400,
            content={
                "status": "error",
                "message": str(e)
            })

@app.get("/run-ai")
def run_ai():
    try:
        result =run_dynamic_pricing(mode="ai")
        config = get_active_config()
        file_url = config["http_file_server"]["url"]

        return {"status": "success",
                "message": "Ai pricing executed",
                "file_path": result[0],
                "file_url": f"{file_url}{result[0]}",
                "summary": result[1]
              }
    except Exception as e:
        return JSONResponse(
             status_code=400,
             content={
                 "status": "error",
                 "message": str(e)
     })

@app.get("/run-hybrid")
def run_hybrid():
    try:
        result = run_dynamic_pricing(mode="hybrid")
        config = get_active_config()
        file_url = config["http_file_server"]["url"]

        return {"status": "success",
                "message": "Hybrid pricing executed",
                "file_path": result[0],
                "file_url": f"{file_url}{result[0]}",
                "summary": result[1]
              }
    except Exception as e:
        return JSONResponse(
            status_code=400,
            content={
                "status": "error",
                "message": str(e)
        })

# BUILD GOLDEN DATA
@app.post("/build-golden-data")
def build_golden_data_api():

    master, orders_df = build_master_dataset()

    golden_df = run_golden_data_service(master, orders_df)
    print("Golden dataset generated with shape:", golden_df.shape)
    print

    return {
        "status": "Golden dataset generated",
        "rows": len(golden_df),
        "columns": list(golden_df.columns)
    }

# --------------------------------------------------
# TRAIN MODEL
# --------------------------------------------------
@app.post("/train-model")
def train_model_api(
    model_name: str = Query("linear", description="linear | rf | xgboost"),
    model_version: str = Query("v1.0")
):

    master, orders_df = build_master_dataset()

    metrics = run_training_service(
        master_df=master,
        orders_df=orders_df,
        model_name=model_name,
        model_version=model_version
    )

    response = {
        "status": "Model training completed",
        "model_name": model_name,
        "model_version": model_version,
        "metrics": metrics
    }
    safe_response = sanitize_for_json(response)
    return JSONResponse(content=safe_response)

## --------------------------------------------------
# Reload the new model and flush the cache
# --------------------------------------------------
@app.post("/reload-model")
def reload_model_api():
    reload_model()
    return {"status": "Model cache cleared. Next request will reload model."}

## --------------------------------------------------
# Revenue Comparison Endpoint
# --------------------------------------------------
@app.get("/revenue-comparison")
def revenue_comparison():

    summary_path = os.path.join(project_root, DATA_PATH, "pricing_summary.json")

    if not os.path.exists(summary_path):
        return {"message": "No pricing run found. Please execute pricing first."}

    with open(summary_path, "r") as f:
        data = json.load(f)

    return data

@app.get("/list-models")
def list_models():

    model_dir = "data/raw/ml/models"

    models = []

    if os.path.exists(model_dir):
        for file in os.listdir(model_dir):
            if file.endswith(".pkl"):
                models.append(file.replace(".pkl", ""))

    return {
        "available_models": models
    }

@app.get("/active-model")
def active_model():

    config_path = "data/raw/ml/active_model.json"

    if os.path.exists(config_path):
        with open(config_path) as f:
            return json.load(f)

    return {"active_model": None}

@app.get("/list-models")
def list_models():

    config = get_active_config()
    model_name = config["mlflow"]["registry_model_name"]

    client = MlflowClient()

    versions = client.search_model_versions(f"name='{model_name}'")

    models = []

    for v in versions:
        models.append({
            "version": v.version,
            "stage": v.current_stage,
            "run_id": v.run_id
        })

    return {"models": models}
# --------------------------------------------------
# Promote model to Production
# --------------------------------------------------
@app.post("/promote-model")
def promote_model(model_name: Optional[str] = Query(None, description="Model name to promote (defaults -> dynamic_pricing_model)"),
                  version: int = Query(..., description="Model version to promote")):
    try:
        config = get_active_config()

    # If model_name not passed, fallback to config
        registry_model = model_name or config["mlflow"]["registry_model_name"]

        client = MlflowClient()

        client.transition_model_version_stage(
            name=registry_model,
            version=version,
            stage="Production",
            archive_existing_versions=True
        )
        version_str = str(version)
        return JSONResponse(content={
                "status": "success",
                "model_name": registry_model,
                "promoted_version": version_str,
                "stage": "Production"
            })
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={
                "status": "failed",
                "error": str(e)
            }
        )
    
@app.post("/promote-latest-model")
def promote_latest_model(model_name: str):

    client = MlflowClient()

    versions = client.search_model_versions(f"name='{model_name}'")

    latest = max(versions, key=lambda x: int(x.version))

    client.transition_model_version_stage(
        name=model_name,
        version=latest.version,
        stage="Production",
        archive_existing_versions=True
    )

    return {
        "status": "success",
        "model_name": model_name,
        "promoted_version": latest.version,
        "stage": "Production"
    }


@app.post("/rollback-model")
def rollback_model(model_name: str, version: float):

    try:

        client = MlflowClient()

        version_str = str(int(version)) if isinstance(version, float) else str(version)

        # verify model exists
        versions = client.search_model_versions(f"name='{model_name}'")

        if not versions:
            raise HTTPException(status_code=404, detail="Model not found in registry")

        # verify version exists
        version_exists = any(v.version == version_str for v in versions)

        if not version_exists:
            raise HTTPException(status_code=404, detail=f"Version {version_str} not found")

        # promote selected version to Production
        client.transition_model_version_stage(
            name=model_name,
            version=version_str,
            stage="Production",
            archive_existing_versions=True
        )

        return {
            "status": "success",
            "action": "rollback",
            "model_name": model_name,
            "active_version": version_str,
            "stage": "Production"
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/model-stages")
def model_stages(model_name: str):

    client = MlflowClient()

    versions = client.search_model_versions(f"name='{model_name}'")

    result = []

    for v in versions:
        result.append({
            "model_name": v.name,
            "version": v.version,
            "stage": v.current_stage,
            "run_id": v.run_id
        })

    return {"models": result}

@app.get("/model-latest")
def get_latest_model(model_name: str):
    client = MlflowClient()
    versions = client.search_model_versions(f"name='{model_name}'")
    latest = max(versions, key=lambda x: int(x.version))
    return {
        "model_name": model_name,
        "latest_version": latest.version,
        "stage": latest.current_stage
    }

@app.post("/archive-model")
def archive_model(model_name: str, version: int):

    client = MlflowClient()

    client.transition_model_version_stage(
        name=model_name,
        version=str(version),
        stage="Archived"
    )

    return {
        "status": "archived",
        "model_name": model_name,
        "version": version
    }
