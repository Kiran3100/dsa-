from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
import json

from pydantic import BaseModel, Field

class ExtractedEntities(BaseModel):
    PERSON: list[str] = Field(default_factory=list)
    ORG: list[str] = Field(default_factory=list)
    LOC: list[str] = Field(default_factory=list)
    DATE: list[str] = Field(default_factory=list)
    PRODUCT_ID: list[str] = Field(default_factory=list)
    ORDER_ID: list[str] = Field(default_factory=list)
    INVOICE: list[str] = Field(default_factory=list)
    AMOUNT: list[str] = Field(default_factory=list)


class FlinkEvent(BaseModel):
    correlation_id: str = Field(..., description="Unique ID to trace the request.")
    user_id: str = Field(..., description="User ID associated with the request.")
    user_roles: List[str] = Field(..., description="Roles assigned to the user.")
    raw_query: str = Field(..., description="The original query text from the user.")
    raw_image_b64: Optional[str] = Field(None, description="Base64-encoded image if applicable.")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Additional metadata for the event.")


class EntityInput(BaseModel):
    text_input: str = Field(..., description="Text to be processed for entity extraction.")
    correlation_id: str = Field(..., description="Unique ID to trace the request.")

from pydantic import BaseModel
from typing import List, Optional


class ProviderConfig(BaseModel):
    model_name: Optional[str] = None
    model_url: Optional[str] = None
    extract_entities_path: Optional[str] = None
    expected_entity_types: Optional[List[str]] = None
    entity_mappings: Optional[dict] = None
    api_key: Optional[str] = None



class NERModelConfig(BaseModel):
    provider: str  # "openai", "gemini", "huggingface", "claude"

    huggingface: Optional[ProviderConfig] = None
    openai: Optional[ProviderConfig] = None
    gemini: Optional[ProviderConfig] = None
    claude: Optional[ProviderConfig] = None

    extract_entities_path: str

    expected_entity_types: List[str] = Field(
        default=[],
        description="Supported entity labels"
    )

    @classmethod
    def from_json(cls, path: str):
        with open(path, "r") as f:
            data = json.load(f)
        return cls(**data)


class EntityDetail(BaseModel):
    entity_type: str = Field(..., description="Entity type (e.g., PERSON, DATE).")
    word: str = Field(..., description="Text span recognized as the entity.")
    score: float = Field(..., description="Confidence score of the entity extraction.")

class EntityOutput(BaseModel):
    correlation_id: str = Field(..., description="Request correlation ID for tracking.")
    extracted_entities: List[EntityDetail] = Field(..., description="List of extracted entities.")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Metadata such as model used or count.")
