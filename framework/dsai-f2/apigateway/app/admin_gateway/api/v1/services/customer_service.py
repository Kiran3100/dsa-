from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.schemas.admin.customer import CustomerCreate
from app.database.operations.customer import (
    register_customer,
    get_all_customer,
    get_customer_by_id,
)


def register_new_customer(db: Session, customer: CustomerCreate):
    """
    Handles business logic for customer registration.
    Delegates persistence to the database operations layer.
    """
    try:
        return register_customer(db, customer)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def get_all_customer_service(db: Session):
    try:
        return get_all_customer(db)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


def get_customer_by_id_service(db: Session, customer_id: int):
    try:
        return get_customer_by_id(db, customer_id)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))