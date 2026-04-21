from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List
from app.auth.dependencies import get_current_user
from app.models.user import User

from app.schemas.admin.customer import CustomerCreate, CustomerResponse, GetAllCustomerResponse, GetCustomerByIdResponse
from app.database.connection import get_db
from app.admin_gateway.api.v1.services.customer_service import (
    register_new_customer,
    get_all_customer_service,
    get_customer_by_id_service,
)

router = APIRouter()


# ──────────────────────────────────────────────
# POST /customers/register
# Register a new customer along with admin user,
# role assignment and onboarding checklist population.
# Access: Public
# ──────────────────────────────────────────────
@router.post("/register", response_model=CustomerResponse)
def register_customer_api(customer: CustomerCreate, db: Session = Depends(get_db)):
    return register_new_customer(db, customer)


# ──────────────────────────────────────────────
# GET /customers/get-all-customers
# Fetch all registered customers.
# Access: Public
# ──────────────────────────────────────────────
@router.get("/get-all-customers", response_model=List[GetAllCustomerResponse])
def get_all_customer_api(db: Session = Depends(get_db)):
    return get_all_customer_service(db)


# ──────────────────────────────────────────────
# GET /customers/{customer_id}
# Fetch a single customer by their ID.
# Returns 404 if customer does not exist.
# Access: Public
# ──────────────────────────────────────────────
@router.get("/me", response_model=GetCustomerByIdResponse)
def get_my_customer_api(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return get_customer_by_id_service(db, current_user.customer_id)
 