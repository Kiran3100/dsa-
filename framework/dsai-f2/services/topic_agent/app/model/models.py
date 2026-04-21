from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
import json


class FlinkEvent(BaseModel):
    correlation_id: str = Field(..., description="Unique ID to trace the request.")
    user_id: str = Field(..., description="User ID associated with the request.")
    user_roles: List[str] = Field(..., description="Roles assigned to the user.")
    raw_query: str = Field(..., description="The original query text from the user.")
    raw_image_b64: Optional[str] = Field(None, description="Base64-encoded image if applicable.")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional metadata for the event.")


class QueryInput(BaseModel):
    raw_query: str = Field(..., description="The user's original text query.")
    correlation_id: str = Field(..., description="Unique ID to trace the request back to the user session.")


class TopicModelConfig(BaseModel):
    model_name: str
    model_url: str
    classify_topic_path: str
    candidate_labels: List[str]
    action_labels: Optional[List[str]] = []
    api_call_labels: Optional[List[str]] = []

    @classmethod
    def from_json(cls, path: str) -> "TopicModelConfig":
        with open(path, "r") as f:
            data = json.load(f)
        return cls(**data)


class TopicModelOutput(BaseModel):
    correlation_id: str
    primary_topic: str
    confidence_score: float
    all_scores: Dict[str, float]

