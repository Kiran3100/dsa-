from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from enum import Enum


class AiProviderEnum(str, Enum):
    OPENAI = "OPENAI"
    AWS = "AWS"
    AZURE = "AZURE"
    GCP = "GCP"
    LOCAL = "LOCAL"


# ── Create ──
class AiModelCreate(BaseModel):
    model_name: str
    provider: Optional[AiProviderEnum] = None
    model_url: Optional[str] = None
    modality: Optional[str] = None
    default_version: Optional[str] = None


# ── Update ──
class AiModelUpdate(BaseModel):
    model_name: Optional[str] = None
    provider: Optional[AiProviderEnum] = None
    model_url: Optional[str] = None
    modality: Optional[str] = None
    default_version: Optional[str] = None


# ── Response ──
class AiModelResponse(BaseModel):
    ai_model_id: int
    model_name: str
    provider: Optional[AiProviderEnum]
    model_url: Optional[str]
    modality: Optional[str]
    default_version: Optional[str]
    created_at: Optional[datetime]

    class Config:
        from_attributes = True