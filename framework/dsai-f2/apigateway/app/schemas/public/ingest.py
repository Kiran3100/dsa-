"""
Public gateway schemas — fully aligned with InputRequestSchema.json
"""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum


class RequestType(str, Enum):
    CONVERSATION   = "CONVERSATION"
    PREDICTION     = "PREDICTION"
    ACTION         = "ACTION"
    REPORT         = "REPORT"
    INFORMATIONAL  = "INFORMATIONAL"
    TRANSACTIONAL  = "TRANSACTIONAL"


class IDPType(str, Enum):
    OIDC = "OIDC"
    SAML = "SAML"


class AccessLevel(str, Enum):
    PRIVATE      = "PRIVATE"
    CONFIDENTIAL = "CONFIDENTIAL"
    GLOBAL       = "GLOBAL"
    TEMP         = "TEMP"


class RBAC(BaseModel):
    roles:       Optional[List[str]] = None
    permissions: Optional[List[str]] = None


class ABAC(BaseModel):
    department:     Optional[str]       = None
    country:        Optional[str]       = None
    groups:         Optional[List[str]] = None
    security_level: Optional[str]       = None

    class Config:
        extra = "allow"


class Identity(BaseModel):
    user_id:   Optional[str] = None
    email:     Optional[str] = None
    name:      Optional[str] = None
    tenant_id: Optional[str] = None


class IdpServer(BaseModel):
    issuer_url:        Optional[str]       = None
    client_id:         Optional[str]       = None
    client_secret:     Optional[str]       = None
    scopes:            Optional[List[str]] = None
    saml_metadata_url: Optional[str]       = None

    class Config:
        extra = "allow"


class Auth(BaseModel):
    api_key:        Optional[str]     = None
    use_idp:        Optional[bool]    = False
    idp_type:       Optional[IDPType] = None
    idp_server:     Optional[IdpServer] = None
    id_token:       Optional[str]     = None
    access_token:   Optional[str]     = None
    internal_token: Optional[str]     = None


class License(BaseModel):
    tenant_id:          Optional[str] = None
    plan:               Optional[str] = None
    subscription_level: Optional[str] = None
    rate_limit:         Optional[int] = None


class UserInfo(BaseModel):
    identity: Identity
    auth:     Auth
    license:  Optional[License] = None
    rbac:     Optional[RBAC]    = None
    abac:     Optional[ABAC]    = None


class ActionPayload(BaseModel):
    actionPerformed: str
    payload:         Dict[str, Any]


class FileItem(BaseModel):
    file_name:        str
    file_type:        str
    size:             int
    content:          Optional[str]         = None
    access_level:     Optional[AccessLevel] = None
    storage_provider: Optional[str]         = None
    file_path:        Optional[str]         = None


class IngestRequest(BaseModel):
    correlation_id:    str         = Field(..., description="UUID to track async flow")
    request_type:      RequestType = Field(..., description="CONVERSATION|PREDICTION|ACTION|REPORT|INFORMATIONAL|TRANSACTIONAL")
    raw_text_query:    Optional[str]             = None
    user_info:         UserInfo
    action:            Optional[ActionPayload]   = None
    files:             Optional[List[FileItem]]  = None
    execution_params:  Optional[Dict[str, Any]] = None
    channel_type:      Optional[str]             = None
    source_system:     Optional[str]             = None
    locale:            Optional[str]             = None
    request_timestamp: Optional[datetime]        = None
    session_id:        Optional[str]             = None
    client_ip:         Optional[str]             = None


class UploadedFileItem(BaseModel):
    file_id:          str
    file_name:        str
    file_path:        str
    file_size_bytes:  int
    file_type:        str
    access_level:     str
    storage_provider: str
    checksum:         str


class ResultData(BaseModel):
    forecast_values: Optional[List[float]] = None
    confidence:      Optional[float]       = None


class Result(BaseModel):
    summary: Optional[str]       = None
    message: Optional[str]       = None
    data:    Optional[ResultData] = None


class SourceCitation(BaseModel):
    source_id:   str
    source_type: str
    title:       Optional[str] = None


class IngestResponse(BaseModel):
    correlation_id:     str
    user_id:            Optional[str]                    = None
    response_timestamp: Optional[datetime]               = None
    rbac:               Optional[RBAC]                   = None
    abac:               Optional[ABAC]                   = None
    status:             str = Field(..., description="SUCCESS | FAILURE | PARTIAL")
    result_type:        Optional[str]                    = None
    result:             Optional[Result]                 = None
    files:              Optional[List[UploadedFileItem]] = None
    source_citations:   Optional[List[SourceCitation]]  = None
