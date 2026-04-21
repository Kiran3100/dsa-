from pydantic import BaseModel, Field
from typing import List, Dict, Literal, Optional, Any
import json
from pathlib import Path



class FlinkEvent(BaseModel):
    correlation_id: str = Field(..., description="Unique ID to trace the request.")
    user_id: str = Field(..., description="User ID associated with the request.")
    user_roles: List[str] = Field(..., description="Roles assigned to the user.")
    raw_query: str = Field(..., description="The original query text from the user.")
    raw_image_b64: Optional[str] = Field(None, description="Base64-encoded image if applicable.")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional metadata for the event.")

class SentimentInput(BaseModel):
    text_input: str = Field(..., description="The text chunk or query to be analyzed.")
    correlation_id: str = Field(..., description="Unique ID to trace the request back to the session.")

class ProviderConfig(BaseModel):
    model_name: Optional[str] = None
    model_url: Optional[str] = None
    api_key: Optional[str] = None


class SentimentModelConfig(BaseModel):
    provider: str

    huggingface: Optional[ProviderConfig] = None
    openai: Optional[ProviderConfig] = None
    gemini: Optional[ProviderConfig] = None
    claude: Optional[ProviderConfig] = None
    endpoint: Optional[str] = None
    analyze_sentiment_path: str
    labels: List[str] = Field(
        default=["POSITIVE", "NEGATIVE", "NEUTRAL"],
        description="Supported sentiment labels"
    )

    @classmethod
    def from_json(cls, path):
        print("CONFIG_PATH =", path)
        print("Path exists?", Path(path).exists())

        with open(path, "r") as f:
            data = json.load(f)
        return cls(**data)

class SentimentOutput(BaseModel):
    correlation_id: str = Field(..., description="Original request ID for tracing.")
    overall_sentiment: Literal["POSITIVE", "NEGATIVE", "NEUTRAL"] = Field(..., description="Dominant sentiment.")
    confidence_score: float = Field(..., description="Confidence of the predicted sentiment.")
    all_scores: Dict[str, float] = Field(..., description="All sentiment scores (POSITIVE, NEGATIVE).")
