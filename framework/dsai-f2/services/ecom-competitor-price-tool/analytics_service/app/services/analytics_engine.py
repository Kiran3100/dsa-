from analytics_service.app.processors.data_fetcher import fetch_all_data
from analytics_service.app.processors.matcher import match_products
from analytics_service.app.processors.comparator import compare_prices
from shared.db.db import get_db
from shared.models.models import ComparisonResult, IgnoredSkuMapping, PriceHistory
from analytics_service.app.utils.logger import get_logger
from sqlalchemy.exc import IntegrityError

logger = get_logger("analytics_engine")


# -----------------------------
# store price history
# -----------------------------
def store_price_history(session, r):
    history = PriceHistory(
        sku_id=r["sku_id"],
        sku_name=r["sku_name"],
        price=r["my_price"],
        category_code=r["category_code"]
    )
    session.add(history)


# -----------------------------
# update or insert comparison_result 
# -----------------------------
def upsert_comparison_result(session, r):

    existing = session.query(ComparisonResult).filter(
        ComparisonResult.sku_name == r["sku_name"]
    ).first()

    # -----------------------------
    # IF EXISTS → UPDATE
    # -----------------------------
    if existing is not None:

        # update only if changed
        if (
            float(existing.my_price) != float(r["my_price"])
            or existing.category_code != r["category_code"]
            or str(existing.details) != str(r["details"])
        ):
            #existing.sku_name = r["sku_name"]
            existing.my_price = float(r["my_price"])
            existing.category_code = r["category_code"]
            existing.details = r["details"]
            existing.price_diff = r.get("price_diff")

        return "updated"

    # -----------------------------
    # NEW INSERT
    # -----------------------------
    else:
        record = ComparisonResult(
            sku_id=r["sku_id"],
            sku_name=r["sku_name"],
            my_price=float(r["my_price"]),
            category_code=r["category_code"],
            details=r["details"],
            price_diff=r.get("price_diff")
        )
        session.add(record)
        return "inserted"



# -----------------------------
# store ignored mapping
# -----------------------------
def store_ignored_mapping(session, r):

    primary = session.query(ComparisonResult).filter(
        ComparisonResult.sku_name == r["sku_name"],
        ComparisonResult.my_price == r["my_price"]
        #ComparisonResult.sku_id == r["sku_id"]
    ).first()

    if not primary:
       return

    if primary.sku_id == r["sku_id"]:
        return

    exists_mapping = session.query(IgnoredSkuMapping).filter(
        IgnoredSkuMapping.primary_sku_id == primary.sku_id,
        IgnoredSkuMapping.ignored_sku_id == r["sku_id"]
    ).first()

    if not exists_mapping:
        ignored = IgnoredSkuMapping(
            primary_sku_id=primary.sku_id,
            ignored_sku_id=r["sku_id"]
        )
        session.add(ignored)


# -----------------------------
# MAIN ENGINE
# -----------------------------
def run_full_analytics():

    logger.info("Starting analytics engine")

    sku_df, price_df, comp_df = fetch_all_data()
    merged_df = match_products(sku_df, price_df, comp_df)
    results = compare_prices(merged_df)

    session = get_db()
    processed = 0

    try:
        for r in results:
            try:
                # upsert comparison result
                upsert_comparison_result(session, r)

                # always store history
                store_price_history(session, r)

                session.commit()
                processed += 1

            except IntegrityError:
                session.rollback()

                # duplicate name+price → store ignored mapping
                store_ignored_mapping(session, r)
                session.commit()
                continue

            except Exception as e:
                session.rollback()
                logger.error(f"Error processing SKU {r['sku_id']}: {str(e)}")
                continue

    finally:
        session.close()

    logger.info(f"Analytics completed. Processed {processed} SKUs")

    return {"processed": processed}
