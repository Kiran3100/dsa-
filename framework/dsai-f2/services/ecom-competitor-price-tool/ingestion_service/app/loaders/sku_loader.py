import pandas as pd
from datetime import datetime
from shared.db.db import get_db
from shared.models.models import SKU
from ingestion_service.app.utils.logger import get_logger

logger = get_logger("sku_loader")


def load_sku_csv(file_path: str):
    logger.info(f"Loading SKU file: {file_path}")
    df = pd.read_csv(file_path)

    session = get_db()

    inserted = 0
    updated = 0

    try:
        for _, row in df.iterrows():
            sku_id = str(row["sku_id"])
            display_name = str(row["display_name"])

            # check if SKU exists
            existing = session.query(SKU).filter(
                SKU.sku_id == sku_id
            ).first()

            if existing:
                # update timestamp only
                existing.updated_at = datetime.utcnow()
                updated += 1

            else:
                # insert new SKU
                sku = SKU(
                    sku_id=sku_id,
                    display_name=display_name,
                    created_at=datetime.utcnow()
                )
                session.add(sku)
                inserted += 1

        session.commit()

        logger.info(f"SKU ingestion completed. Inserted={inserted}, Updated={updated}")

    except Exception as e:
        session.rollback()
        logger.error(f"Error loading SKU file: {str(e)}")

    finally:
        session.close()
