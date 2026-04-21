"""
Admin gateway — License request/response schemas
"""
from typing import Optional
from pydantic import BaseModel
from datetime import date, datetime
from enum import Enum


class LicenseStatus(str, Enum):
    ACTIVE    = "ACTIVE"
    EXPIRED   = "EXPIRED"
    SUSPENDED = "SUSPENDED"


class LicenseEnvironment(str, Enum):
    DEV  = "DEV"
    QA   = "QA"
    PROD = "PROD"


class APIKeyType(str, Enum):
    INTERNAL = "INTERNAL"
    EXTERNAL = "EXTERNAL"


class CreateLicenseRequest(BaseModel):
    customer_id:  int
    api_key:      str
    api_key_type: Optional[APIKeyType]         = APIKeyType.EXTERNAL
    plan:         Optional[str]                = None
    environment:  Optional[LicenseEnvironment] = LicenseEnvironment.PROD
    start_date:   Optional[date]               = None
    end_date:     Optional[date]               = None
    max_users:    Optional[int]                = None
    status:       Optional[LicenseStatus]      = LicenseStatus.ACTIVE


class LicenseResponse(BaseModel):
    license_id:   int
    customer_id:  int
    api_key:      Optional[str]  = None
    api_key_type: Optional[str]  = None
    plan:         Optional[str]  = None
    environment:  Optional[str]  = None
    start_date:   Optional[date] = None
    end_date:     Optional[date] = None
    max_users:    Optional[int]  = None
    status:       str
    created_at:   Optional[datetime] = None

    model_config = {"from_attributes": True}
