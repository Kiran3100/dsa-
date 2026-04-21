# app/api/v1/schemas/pyflink_payload.py

from typing import Optional, List
from pydantic import BaseModel, Field


class FilePayload(BaseModel):
    file_name: Optional[str] = None
    file_type: Optional[str] = None
    size: Optional[int] = None
    content: Optional[str] = None
    access_level: Optional[str] = Field(
        default=None, description="public or private or temp"
    )
    storage_provider_id: Optional[str] = None
    file_path: Optional[str] = None


class Identity(BaseModel):
    user_id: str
    tenant_id: str
    name: Optional[str] = None
    email: Optional[str] = None


class UserInfo(BaseModel):
    identity: Identity


class Result(BaseModel):
    message: Optional[str] = None


class PyFlinkPayload(BaseModel):
    correlation_id: str
    user_info: UserInfo
    raw_text_query: Optional[str] = None
    #result: Optional[Result] = None
    files: Optional[List[FilePayload]] = None
    conversation_type: Optional[str] = Field(
        default=None, description="public or private or temp"
    )
