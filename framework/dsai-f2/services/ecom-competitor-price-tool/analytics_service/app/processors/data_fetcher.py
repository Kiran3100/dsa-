import pandas as pd
from shared.db.db import get_db
from shared.models.models import SKU, InternalPrice, CompetitorPriceRaw
from analytics_service.app.utils.logger import get_logger

logger = get_logger("data_fetcher")

def fetch_all_data():
    session = get_db()

    logger.info("Fetching SKU data")
    sku_df = pd.read_sql(session.query(SKU).statement, session.bind)

    logger.info("Fetching internal price data")
    price_df = pd.read_sql(session.query(InternalPrice).statement, session.bind)

    logger.info("Fetching competitor data")
    comp_df = pd.read_sql(session.query(CompetitorPriceRaw).statement, session.bind)

    session.close()

    return sku_df, price_df, comp_df
