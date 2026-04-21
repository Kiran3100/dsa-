from ingestion_service.app.loaders.sku_loader import load_sku_csv
from ingestion_service.app.loaders.price_loader import load_price_csv
from ingestion_service.app.loaders.competitor_loader import load_competitor_json
from ingestion_service.app.utils.logger import get_logger

logger = get_logger("ingestion_main")

def run_ingestion():
    logger.info("Starting ingestion pipeline")

    # change paths to your actual files
    load_sku_csv("data/sku.csv")
    load_price_csv("data/price.csv")
    load_competitor_json("data/prisync_competitor_pricing.json")

    logger.info("Ingestion completed")

if __name__ == "__main__":
    run_ingestion()
