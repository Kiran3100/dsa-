from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime


# ---- RBAC & ABAC ----
class RBAC(BaseModel):
    roles: Optional[List[str]] = None
    permissions: Optional[List[str]] = None


class ABAC(BaseModel):
    department: Optional[str] = None
    country: Optional[str] = None
    groups: Optional[List[str]] = None
    security_level: Optional[str] = None


# ---- Identity & Authentication ----
class Identity(BaseModel):
    user_id: Optional[str] = None
    email: Optional[str] = None
    name: Optional[str] = None
    tenant_id: Optional[str] = None


class IdpServer(BaseModel):
    issuer_url: Optional[str] = None
    client_id: Optional[str] = None
    client_secret: Optional[str] = None
    scopes: Optional[List[str]] = None
    saml_metadata_url: Optional[str] = None

    class Config:
        extra = "allow"  # allows additionalProperties


class Auth(BaseModel):
    api_key: Optional[str] = None
    use_idp: Optional[bool] = False
    idp_type: Optional[str] = Field(default=None, enum=["OIDC", "SAML"])
    idp_server: Optional[IdpServer] = None
    id_token: Optional[str] = None
    access_token: Optional[str] = None
    internal_token: Optional[str] = None


# ---- Licensing ----
class License(BaseModel):
    tenant_id: Optional[str] = None
    plan: Optional[str] = None
    subscription_level: Optional[str] = None
    rate_limit: Optional[int] = None


# ---- User Info Group ----
class UserInfo(BaseModel):
    identity: Identity
    auth: Auth
    license: Optional[License] = None
    rbac: Optional[RBAC] = None
    abac: Optional[ABAC] = None


# ---- Action Payload ----
class ActionPayload(BaseModel):
    actionPerformed: str
    payload: Dict[str, Any]


# ---- File ----
class FileItem(BaseModel):
    file_name: str
    file_type: str
    size: int
    content: Optional[str] = None  # base64 content
    url: Optional[str] = None      # external link


# ---- Main Request Model ----
class RequestModel(BaseModel):
    correlation_id: str = Field(..., description="UUID to track async flow")
    request_type: str = Field(
        ...,
        description="CONVERSATION | PREDICTION | ACTION | REPORT | INFORMATIONAL | TRANSACTIONAL"
    )

    raw_text_query: Optional[str] = None
    user_info: UserInfo

    action: Optional[ActionPayload] = None
    files: Optional[List[FileItem]] = None

    execution_params: Optional[Dict[str, Any]] = None

    channel_type: Optional[str] = None
    source_system: Optional[str] = None
    locale: Optional[str] = None

    request_timestamp: Optional[datetime] = None
    session_id: Optional[str] = None
    client_ip: Optional[str] = None
