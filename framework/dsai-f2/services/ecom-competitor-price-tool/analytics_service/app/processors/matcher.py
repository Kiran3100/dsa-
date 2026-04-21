import pandas as pd
from analytics_service.app.utils.logger import get_logger

logger = get_logger("matcher")

def match_products(sku_df, price_df, comp_df):

    logger.info("Merging SKU and price")
    sku_price = pd.merge(sku_df, price_df, on="sku_id")

    logger.info("Matching competitor product with SKU display name")
    merged = pd.merge(
        comp_df,
        sku_price,
        left_on="product_name",
        right_on="display_name",
        how="inner"
    )

    result = merged[[
        "sku_id",
        "display_name",
        "list_price",
        "platform",
        "price"
    ]].rename(columns={
        "list_price": "my_price",
        "price": "competitor_price"
    })

    return result
