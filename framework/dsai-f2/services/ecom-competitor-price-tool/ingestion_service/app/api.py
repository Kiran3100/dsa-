from fastapi import FastAPI
from ingestion_service.app.loaders.sku_loader import load_sku_csv
from ingestion_service.app.loaders.price_loader import load_price_csv
from ingestion_service.app.loaders.competitor_loader import load_competitor_json
from ingestion_service.app.utils.logger import get_logger

logger = get_logger("ingestion_api")

app = FastAPI(title="Ecom Competitor Price Ingestion Service")

DATA_PATH = "data"

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/ingest/all")
def ingest_all():
    logger.info("Starting full ingestion")

    load_sku_csv(f"{DATA_PATH}/sku.csv")
    load_price_csv(f"{DATA_PATH}/price.csv")
    load_competitor_json(f"{DATA_PATH}/prisync_competitor_pricing.json")

    logger.info("Full ingestion completed")
    return {"status": "success"}

@app.post("/ingest/sku")
def ingest_sku():
    load_sku_csv(f"{DATA_PATH}/sku.csv")
    return {"status": "sku ingested"}

@app.post("/ingest/price")
def ingest_price():
    load_price_csv(f"{DATA_PATH}/price.csv")
    return {"status": "price ingested"}

@app.post("/ingest/competitor")
def ingest_competitor():
    load_competitor_json(f"{DATA_PATH}/prisync_competitor_pricing.json")
    return {"status": "competitor ingested"}
