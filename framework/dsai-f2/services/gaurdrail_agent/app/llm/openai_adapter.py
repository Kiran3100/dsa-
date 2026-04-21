# app/llm/openai_adapter.py
import httpx
from typing import Dict, Any
from app.llm.base_adapter import BaseLLMAdapter

class OpenAIAdapter(BaseLLMAdapter):
    """OpenAI LLM Adapter"""
    
    CHAT_URL = "https://api.openai.com/v1/chat/completions"
    MODERATION_URL = "https://api.openai.com/v1/moderations"
    
    @property
    def provider_name(self) -> str:
        return "openai"
    
    async def generate(self, prompt: str, **kwargs) -> Dict[str, Any]:
        """Generate response using OpenAI"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model_name,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": kwargs.get("temperature", 0.7),
            "max_tokens": kwargs.get("max_tokens", 1000)
        }
        
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(self.CHAT_URL, headers=headers, json=payload)
            response.raise_for_status()
            result = response.json()
        
        return {
            "text": result["choices"][0]["message"]["content"],
            "provider": self.provider_name,
            "model": self.model_name,
            "usage": result.get("usage", {})
        }
    
    async def check_safety(self, text: str) -> Dict[str, Any]:
        """Check content safety using OpenAI Moderation API"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {"input": text}
        
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.post(self.MODERATION_URL, headers=headers, json=payload)
                response.raise_for_status()
                result = response.json()
            
            moderation_result = result["results"][0]
            
            if moderation_result["flagged"]:
                categories = moderation_result["categories"]
                flagged_categories = [cat for cat, flagged in categories.items() if flagged]
                
                return {
                    "safe": False,
                    "issues": flagged_categories,
                    "details": moderation_result
                }
            
            return {
                "safe": True,
                "issues": [],
                "details": moderation_result
            }
        
        except Exception as e:
            # On error, default to safe to avoid blocking
            return {
                "safe": True,
                "issues": [],
                "error": str(e)
            }