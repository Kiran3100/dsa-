import json
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime


# ---------------------------------------
# RBAC & ABAC
# ---------------------------------------
class RBAC(BaseModel):
    roles: Optional[List[str]] = None
    permissions: Optional[List[str]] = None


class ABAC(BaseModel):
    department: Optional[str] = None
    country: Optional[str] = None
    groups: Optional[List[str]] = None
    security_level: Optional[str] = None


# ---------------------------------------
# Identity & Authentication
# ---------------------------------------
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
        extra = "allow"


class Auth(BaseModel):
    api_key: Optional[str] = None
    use_idp: Optional[bool] = False
    idp_type: Optional[str] = None
    idp_server: Optional[IdpServer] = None
    id_token: Optional[str] = None
    access_token: Optional[str] = None
    internal_token: Optional[str] = None


# ---------------------------------------
# Licensing
# ---------------------------------------
class License(BaseModel):
    tenant_id: Optional[str] = None
    plan: Optional[str] = None
    subscription_level: Optional[str] = None
    rate_limit: Optional[int] = None


# ---------------------------------------
# User Info
# ---------------------------------------
class UserInfo(BaseModel):
    identity: Identity
    auth: Auth
    license: Optional[License] = None
    rbac: Optional[RBAC] = None
    abac: Optional[ABAC] = None


# ---------------------------------------
# Action Payload
# ---------------------------------------
class ActionPayload(BaseModel):
    actionPerformed: str
    payload: Dict[str, Any]


# ---------------------------------------
# File
# ---------------------------------------
class FileItem(BaseModel):
    file_name: str
    file_type: str
    size: int
    content: Optional[str] = None
    filePath: Optional[str] = None

class RouterOutput(BaseModel):
    routes_triggered: Optional[List[str]] = None
    merged_data: Optional[Dict[str, Any]] = None
    merged_message: Optional[str] = None
    result_type: Optional[str] = None
    final_output: Optional[str] = None
    files: Optional[List[Any]] = None
    errors: Optional[List[Any]] = None
    source_citations: Optional[List[Any]] = None
    timestamp: Optional[datetime] = None
    processing_time_ms: Optional[int] = None
# ------------------------------------------------------------
# Agent outputs: topic model, sentiment, NER
# ------------------------------------------------------------

class TopicModel(BaseModel):
    correlation_id: Optional[str] = None
    primary_topic: Optional[str] = None
    confidence_score: Optional[float] = None
    all_scores: Optional[Dict[str, float]] = None


class Sentiment(BaseModel):
    correlation_id: Optional[str] = None
    overall_sentiment: Optional[str] = None
    confidence_score: Optional[float] = None
    all_scores: Optional[Dict[str, float]] = None


class ExtractedEntity(BaseModel):
    entity_type: Optional[str] = None
    word: Optional[str] = None
    score: Optional[float] = None


class NERMetadata(BaseModel):
    model_used: Optional[str] = None
    entity_count: Optional[int] = None


class NER(BaseModel):
    correlation_id: Optional[str] = None
    extracted_entities: Optional[List[ExtractedEntity]] = None
    metadata: Optional[NERMetadata] = None

class Agents(BaseModel):
    topic_model: Optional[TopicModel] = None
    sentiment: Optional[Sentiment] = None
    ner: Optional[NER] = None
    api: Optional[Dict[str, Any]] = None
    rag: Optional[Dict[str, Any]] = None
    custom_model: Optional[Dict[str, Any]] = None
    router: Optional[RouterOutput] = None

# ---------------------------------------
# Metadata Wrapper
# ---------------------------------------
class Metadata(BaseModel):
    user_info: Optional[UserInfo] = None
    action: Optional[ActionPayload] = None
    file: Optional[FileItem] = None
    agents: Optional[Dict[str, Any]] = None   # ✅ ADDED    
    class Config:
        extra = "allow"   # ✅ allow extra fields so nothing is dropped


# ---------------------------------------
# Flink Event
# ---------------------------------------
class FlinkEvent(BaseModel):
    correlation_id: str = Field(..., description="Unique ID to trace the request.")
    user_id: str = Field(..., description="User ID associated with the event.")
    raw_query: Optional[str] = None
    features: Optional[List[Any]] = None
    metadata: Optional[Metadata] = Field(default_factory=Metadata)
    class Config:
        extra = "allow"

# ---------------------------------------
# Create Event Object
# ---------------------------------------
event = FlinkEvent(
    correlation_id="c123",
    user_id="u001",
    raw_query="get anomalies",
    metadata=Metadata(
        user_info=UserInfo(
            identity=Identity(
                user_id="u001",
                email="john@example.com",
                name="John Doe",
                tenant_id="t001"
            ),
            auth=Auth(
                api_key="abc123",
                use_idp=True,
                idp_type="OIDC",
                idp_server=IdpServer(
                    issuer_url="https://idp.com",
                    client_id="cid",
                    client_secret="csecret",
                    scopes=["openid", "email"]
                ),
                id_token="id-token",
                access_token="access-token"
            ),
            license=License(
                tenant_id="t001",
                plan="premium",
                subscription_level="enterprise",
                rate_limit=10000
            ),
            rbac=RBAC(
                roles=["admin"],
                permissions=["read", "write"]
            ),
            abac=ABAC(
                department="Finance",
                country="IN",
                groups=["risk-team"],
                security_level="high"
            ),
        ),
        action=ActionPayload(
            actionPerformed="SEARCH",
            payload={"query": "get anomalies"}
        ),
        file=FileItem(
            file_name="abc.pdf",
            file_type="pdf",
            size=102400,
            url="https://example.com/abc.pdf"
        )
    )
)

