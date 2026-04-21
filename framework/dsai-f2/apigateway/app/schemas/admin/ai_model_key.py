from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from enum import Enum


class AiKeyScopeEnum(str, Enum):
    DEV = "DEV"
    QA = "QA"
    PROD = "PROD"


# ── Create ──
class AiModelKeyCreate(BaseModel):
    ai_model_id: int
    api_key_encrypted: Optional[str] = None
    is_active: Optional[bool] = True
    scope: Optional[AiKeyScopeEnum] = None
    customer_id: Optional[int] = None   # Required for SUPER_ADMIN


# ── Update ──
class AiModelKeyUpdate(BaseModel):
    api_key_encrypted: Optional[str] = None
    is_active: Optional[bool] = None
    scope: Optional[AiKeyScopeEnum] = None


# ── Response ──
class AiModelKeyResponse(BaseModel):
    api_key_id: int
    customer_id: Optional[int]
    ai_model_id: Optional[int]
    api_key_encrypted: Optional[str]
    is_active: Optional[bool]
    scope: Optional[AiKeyScopeEnum]
    created_at: Optional[datetime]

    class Config:
        from_attributes = True