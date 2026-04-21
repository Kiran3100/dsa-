# app/llm/anthropic_adapter.py
import httpx
from typing import Dict, Any
from app.llm.base_adapter import BaseLLMAdapter

class AnthropicAdapter(BaseLLMAdapter):
    """Anthropic Claude LLM Adapter"""
    
    API_URL = "https://api.anthropic.com/v1/messages"
    API_VERSION = "2023-06-01"
    
    @property
    def provider_name(self) -> str:
        return "anthropic"
    
    async def generate(self, prompt: str, **kwargs) -> Dict[str, Any]:
        """Generate response using Claude"""
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": self.API_VERSION,
            "content-type": "application/json"
        }
        
        payload = {
            "model": self.model_name,
            "max_tokens": kwargs.get("max_tokens", 1024),
            "messages": [
                {"role": "user", "content": prompt}
            ]
        }
        
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(self.API_URL, headers=headers, json=payload)
            response.raise_for_status()
            result = response.json()
        
        return {
            "text": result["content"][0]["text"],
            "provider": self.provider_name,
            "model": self.model_name,
            "usage": result.get("usage", {})
        }
    
    async def check_safety(self, text: str) -> Dict[str, Any]:
        """
        Claude doesn't have a separate moderation API
        Return safe by default - rely on other guardrails
        """
        return {
            "safe": True,
            "issues": [],
            "details": {"note": "Claude relies on built-in safety, no separate API"}
        }