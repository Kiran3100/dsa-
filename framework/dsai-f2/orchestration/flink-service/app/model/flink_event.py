
# model/flink_event.py
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List,Literal

class FlinkEvent(BaseModel):
    correlation_id: str = Field(..., description="Unique ID to trace the request.")
    user_id: str = Field(..., description="User ID associated with the request.")
    user_roles: List[str] = Field(..., description="Roles assigned to the user.")
    raw_query: str = Field(..., description="The original query text from the user.")
    raw_image_b64: Optional[str] = Field(None, description="Base64-encoded image if applicable.")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional metadata for the event.")


class TopicModelOutput(BaseModel):
    correlation_id: str
    primary_topic: str
    confidence_score: float
    all_scores: Dict[str, float]

class SentimentOutput(BaseModel):
    correlation_id: str = Field(..., description="Original request ID for tracing.")
    overall_sentiment: Literal["POSITIVE", "NEGATIVE", "NEUTRAL"] = Field(..., description="Dominant sentiment.")
    confidence_score: float = Field(..., description="Confidence of the predicted sentiment.")
    all_scores: Dict[str, float] = Field(..., description="All sentiment scores (POSITIVE, NEGATIVE).")

class EntityDetail(BaseModel):
    entity_type: str = Field(..., description="Entity type (e.g., PERSON, DATE).")
    word: str = Field(..., description="Text span recognized as the entity.")
    score: float = Field(..., description="Confidence score of the entity extraction.")

class EntityOutput(BaseModel):
    correlation_id: str = Field(..., description="Request correlation ID for tracking.")
    extracted_entities: List[EntityDetail] = Field(..., description="List of extracted entities.")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Metadata such as model used or count.")

class AnomalyOutput(BaseModel):
    correlation_id: str = Field(..., description="Original request ID for tracing.")
    is_anomaly: bool = Field(..., description="True if the features are flagged as anomalous.")
    primary_metric: str = Field(..., description="The feature primarily responsible for the flag.")
    anomaly_score: float = Field(..., description="The score/probability assigned to the features (0.0 to 1.0).")
    details: Dict[str, str] = Field(..., description="Contextual details of the detection.")

class ConsolidatedOutput(BaseModel):
    TopicModelOutput: Optional[TopicModelOutput] = None # type: ignore
    SentimentOutput: Optional[SentimentOutput] = None # type: ignore
    EntityOutput: Optional[EntityOutput] = None # type: ignore


class OutputBase(BaseModel):
    correlation_id: str
    user_id: str
    raw_query: str
    consolidated_output: ConsolidatedOutput