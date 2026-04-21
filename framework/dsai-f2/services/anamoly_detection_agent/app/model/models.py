from pydantic import BaseModel, Field
from typing import List, Dict
import json

class AnomalyFeature(BaseModel):
    feature_name: str = Field(..., description="Name of the feature (e.g., 'API_Call_Rate').")
    current_value: float = Field(..., description="The current observed numerical value.")

class AnomalyInput(BaseModel):
    correlation_id: str = Field(..., description="Unique ID to trace the request.")
    features: List[AnomalyFeature] = Field(..., description="List of numerical features for detection.")

class AnomalyModelConfig(BaseModel):
    detect_anomaly_path: str
    anomaly_threshold: float

    @classmethod
    def from_json(cls, path: str) -> "AnomalyModelConfig":
        with open(path, "r") as f:
            data = json.load(f)
        return cls(**data)

class AnomalyOutput(BaseModel):
    correlation_id: str = Field(..., description="Original request ID for tracing.")
    is_anomaly: bool = Field(..., description="True if the features are flagged as anomalous.")
    primary_metric: str = Field(..., description="The feature primarily responsible for the flag.")
    anomaly_score: float = Field(..., description="The score/probability assigned to the features (0.0 to 1.0).")
    details: Dict[str, str] = Field(..., description="Contextual details of the detection.")
