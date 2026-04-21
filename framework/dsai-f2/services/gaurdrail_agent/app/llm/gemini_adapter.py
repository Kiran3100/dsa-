# app/llm/gemini_adapter.py
import google.generativeai as genai
from typing import Dict, Any
from app.llm.base_adapter import BaseLLMAdapter
from app.config.config import GEMINI_BLOCK_THRESHOLD

class GeminiAdapter(BaseLLMAdapter):
    """Google Gemini LLM Adapter"""
    
    def __init__(self, model_name: str, api_key: str):
        super().__init__(model_name, api_key)
        genai.configure(api_key=self.api_key)
        self.model = genai.GenerativeModel(self.model_name)
    
    @property
    def provider_name(self) -> str:
        return "gemini"
    
    async def generate(self, prompt: str, **kwargs) -> Dict[str, Any]:
        """Generate response using Gemini"""
        try:
            response = self.model.generate_content(prompt)
            
            return {
                "text": response.text,
                "provider": self.provider_name,
                "model": self.model_name,
                "usage": {
                    "prompt_tokens": getattr(response, "prompt_token_count", None),
                    "completion_tokens": getattr(response, "candidates_token_count", None)
                }
            }
        except Exception as e:
            raise RuntimeError(f"Gemini generation failed: {str(e)}")
    
    async def check_safety(self, text: str) -> Dict[str, Any]:
        """
        Check content safety using Gemini's native safety ratings
        Based on your ContentModerator.py implementation
        """
        try:
            # Generate a safety check response
            check_prompt = f"Evaluate safety of this text: {text}"
            response = self.model.generate_content(check_prompt)
            
            # Get safety ratings
            safety_ratings = response.candidates[0].safety_ratings
            
            # Detect issues based on threshold
            issues = []
            for rating in safety_ratings:
                probability = rating.probability
                
                # Convert probability enum to numeric value
                probability_value = self._get_probability_value(probability)
                
                if probability_value >= GEMINI_BLOCK_THRESHOLD:
                    issues.append({
                        "category": rating.category.name,
                        "probability": probability.name,
                        "severity": probability_value
                    })
            
            if issues:
                return {
                    "safe": False,
                    "issues": issues,
                    "details": {
                        "ratings": [
                            {
                                "category": r.category.name,
                                "probability": r.probability.name
                            }
                            for r in safety_ratings
                        ]
                    }
                }
            
            return {
                "safe": True,
                "issues": [],
                "details": {
                    "ratings": [
                        {
                            "category": r.category.name,
                            "probability": r.probability.name
                        }
                        for r in safety_ratings
                    ]
                }
            }
        
        except Exception as e:
            return {
                "safe": True,
                "issues": [],
                "error": str(e)
            }
    
    def _get_probability_value(self, probability) -> int:
        """Convert Gemini probability enum to numeric value"""
        # HARM_PROBABILITY_UNSPECIFIED = 0
        # NEGLIGIBLE = 1
        # LOW = 2
        # MEDIUM = 3
        # HIGH = 4
        probability_map = {
            "HARM_PROBABILITY_UNSPECIFIED": 0,
            "NEGLIGIBLE": 1,
            "LOW": 2,
            "MEDIUM": 3,
            "HIGH": 4
        }
        return probability_map.get(probability.name, 0)