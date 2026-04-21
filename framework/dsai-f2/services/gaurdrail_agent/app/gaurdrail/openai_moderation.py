# app/guardrails/openai_moderation.py
import httpx
from typing import Dict, Any
from app.config.config import OPENAI_API_KEY

class OpenAIModerationGuardrail:
    """OpenAI Content Moderation"""
    
    MODERATION_URL = "https://api.openai.com/v1/moderations"
    
    def __init__(self):
        if not OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY required for OpenAIModerationGuardrail")
        
        self.api_key = OPENAI_API_KEY
    
    async def check(self, text: str) -> Dict[str, Any]:
        """
        Check content using OpenAI Moderation API
        
        Returns:
            Dict with:
                - safe: Boolean
                - issues: List of flagged categories
                - action: "allow" or "block"
        """
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        payload = {"input": text}
        
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.post(
                    self.MODERATION_URL,
                    headers=headers,
                    json=payload
                )
                response.raise_for_status()
                result = response.json()
            
            moderation_result = result["results"][0]
            
            if moderation_result["flagged"]:
                categories = moderation_result["categories"]
                flagged_categories = [
                    cat for cat, flagged in categories.items()
                    if flagged
                ]
                
                return {
                    "safe": False,
                    "issues": flagged_categories,
                    "action": "block",
                    "guardrail": "openai_moderation",
                    "message": f"⚠️ Content flagged for: {', '.join(flagged_categories)}"
                }
            
            return {
                "safe": True,
                "issues": [],
                "action": "allow",
                "guardrail": "openai_moderation"
            }
        
        except Exception as e:
            # On error, allow by default
            return {
                "safe": True,
                "issues": [],
                "action": "allow",
                "guardrail": "openai_moderation",
                "error": str(e)
            }
    
    @property
    def name(self) -> str:
        return "openai_moderation"