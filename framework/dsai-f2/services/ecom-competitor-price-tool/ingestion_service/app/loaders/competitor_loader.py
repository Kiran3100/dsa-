import json
from datetime import datetime
from sqlalchemy.exc import IntegrityError
from shared.db.db import get_db
from shared.models.models import CompetitorPriceRaw
from ingestion_service.app.utils.logger import get_logger

logger = get_logger("competitor_loader")


def load_competitor_json(file_path: str):
    logger.info(f"Loading competitor file: {file_path}")

    with open(file_path, "r") as f:
        data = json.load(f)

    session = get_db()

    inserted = 0
    updated = 0

    try:
        for product in data.get("results", []):
            product_name = product.get("name")
            summary = product.get("summary", {})

            for platform, details in summary.items():
                price = float(details.get("price", 0))
                stock = bool(details.get("stock", False))

                try:
                    # Try inserting first
                    record = CompetitorPriceRaw(
                        product_name=product_name,
                        platform=platform,
                        price=price,
                        stock=stock,
                        run_date=datetime.utcnow()
                    )
                    session.add(record)
                    session.commit()
                    inserted += 1

                except IntegrityError:
                    # duplicate found → update timestamp instead
                    session.rollback()

                    existing = session.query(CompetitorPriceRaw).filter(
                        CompetitorPriceRaw.product_name == product_name,
                        CompetitorPriceRaw.platform == platform,
                        CompetitorPriceRaw.price == price
                    ).first()

                    if existing:
                        existing.updated_at = datetime.utcnow()
                        session.commit()
                        updated += 1

        logger.info(
            f"Competitor ingestion completed. Inserted={inserted}, Updated={updated}"
        )

    except Exception as e:
        session.rollback()
        logger.error(f"Error loading competitor file: {str(e)}")

    finally:
        session.close()
