import pandas as pd
from datetime import datetime
from shared.db.db import get_db
from shared.models.models import InternalPrice
from ingestion_service.app.utils.logger import get_logger

logger = get_logger("price_loader")


def load_price_csv(file_path: str):
    logger.info(f"Loading price file: {file_path}")
    df = pd.read_csv(file_path)

    session = get_db()

    inserted = 0
    updated = 0

    try:
        for _, row in df.iterrows():

            sku_id = str(row["sku_id"])
            price_val = float(row["list_price"]) if row["list_price"] else 0.0

            # if same sku + price exists
            existing = session.query(InternalPrice).filter(
                InternalPrice.sku_id == sku_id,
                InternalPrice.list_price == price_val
            ).first()

            if existing:
                # same price already present → update timestamp
                #existing.list_price = price_val,
                existing.updated_at = datetime.utcnow()
                updated += 1

            else:
                # new price version → insert
                price = InternalPrice(
                    sku_id=sku_id,
                    list_price=price_val,
                    created_at=datetime.utcnow()
                )
                session.add(price)
                inserted += 1

            session.commit()

        logger.info(
            f"Price ingestion completed. Inserted={inserted}, Updated={updated}"
        )

    except Exception as e:
        session.rollback()
        logger.error(f"Error loading price file: {str(e)}")

    finally:
        session.close()
