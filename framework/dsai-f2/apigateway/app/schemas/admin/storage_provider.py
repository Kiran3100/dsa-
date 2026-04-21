from pydantic import BaseModel
from typing import Optional


class StorageProviderCreate(BaseModel):
    provider: str
    bucket_name: Optional[str] = None
    container_name: Optional[str] = None
    base_path: Optional[str] = None
    region: Optional[str] = None
    project_id: Optional[str] = None
    endpoint_url: Optional[str] = None
    environment: str
    customer_id: Optional[int] = None  # Required for SUPER_ADMIN


class StorageProviderUpdate(BaseModel):
    provider: Optional[str] = None
    bucket_name: Optional[str] = None
    container_name: Optional[str] = None
    base_path: Optional[str] = None
    region: Optional[str] = None
    project_id: Optional[str] = None
    endpoint_url: Optional[str] = None
    environment: Optional[str] = None


class StorageProviderResponse(BaseModel):
    storage_provider_id: int
    customer_id: Optional[int]
    provider: Optional[str]
    bucket_name: Optional[str]
    container_name: Optional[str]
    base_path: Optional[str]
    region: Optional[str]
    project_id: Optional[str]
    endpoint_url: Optional[str]
    environment: Optional[str]

    class Config:
        from_attributes = True