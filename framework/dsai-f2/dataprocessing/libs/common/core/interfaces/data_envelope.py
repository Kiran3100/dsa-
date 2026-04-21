# core/data_envelope.py
from dataclasses import dataclass
from typing import Any, Literal

@dataclass(frozen=True)
class DataEnvelope:
    payload: Any
    data_type: Literal[
        "structured",
        "unstructured",
        "binary",
        "text",
        "image"
    ]
    format: str
