from pydantic import BaseModel, EmailStr
from enum import Enum
from datetime import datetime
from typing import Optional


class CustomerStatus(str, Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    SUSPENDED = "SUSPENDED"


class CustomerCreate(BaseModel):

    # Admin User Details
    first_name: str
    last_name: str
    username: str
    password: str
    user_email: EmailStr

    # Company Details
    company_name: str
    address: str
    phone: str
    company_email: EmailStr

    # Default status
    status: CustomerStatus = CustomerStatus.INACTIVE


class CustomerResponse(BaseModel):
    customer_id: int
    customer_name: str
    contact_email: Optional[str]
    contact_phone: Optional[str]
    contact_address: Optional[str]
    status: str

    class Config:
        from_attributes = True


class GetAllCustomerResponse(BaseModel):
    customer_id: int
    customer_code: str
    customer_name: str
    contact_email: Optional[str] = None
    contact_address: Optional[str] = None
    contact_phone: Optional[str] = None
    status: Optional[CustomerStatus] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class GetCustomerByIdResponse(BaseModel):
    customer_id: int
    customer_code: Optional[str] = None
    customer_name: str
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    contact_address: Optional[str] = None
    status: Optional[CustomerStatus] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True