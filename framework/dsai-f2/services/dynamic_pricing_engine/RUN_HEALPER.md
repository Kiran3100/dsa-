# Create the virtual env
python -m venv .venv

# run the fastapi services
uvicorn src.api.pricing_api:app --reload

# Run application using main calss
D:\DSAI_Framework\Codebase\dynamic_pricing_engine\src\app>python main.py

## Start mlflow server locally 
mlflow server --backend-store-uri sqlite:///mlflow.db --default-artifact-root ./mlruns --host 0.0.0.0 --port 5000

## Start sqlite DB server
sqlite3 database/config_store.db

## To view all tables
.tables

## Update config.yml for docker and localhost
for docker 
mlflow:
  tracking_uri: http://mlflow:5000

for localhost:
    tracking_uri: http://localhost:5000

## To rebuild docker
docker compose down -v
docker compose pull
docker compose up --build
##### 1st time after server up

## Check the current configuration : API call
GET /config

## Crete the golden data set
POST /build_golden_data

## Train your module
/train-model

## Train multiple version xgboost model
/tran-model
model_name - xgboost
model-version - v2.o

## Promote model to productio
/promote-model
model-name -> dynamic_pricing_xgboost
vesion -> 1 

## Run pricing engine
/run-pricing