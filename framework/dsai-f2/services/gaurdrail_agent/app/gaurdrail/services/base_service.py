# app/guardrails/services/base_service.py
from abc import ABC, abstractmethod
from typing import Dict, Any

class Service(ABC):
    name: str

    @abstractmethod
    async def check(self, text: str) -> Dict[str, Any]:
        """
        Return dict:
        {
            "allowed": True/False,
            "action": "block" | "allow" | "mask",
            "issues": [...],
            "meta": {...}
        }
        """
        raise NotImplementedError
