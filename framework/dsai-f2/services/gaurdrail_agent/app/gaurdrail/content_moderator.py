# app/guardrails/content_moderator.py
import google.generativeai as genai
from typing import Dict, Any
from app.config.config import GEMINI_API_KEY, GEMINI_BLOCK_THRESHOLD
import logging
logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)
class ContentModeratorGuardrail:
    """
    Gemini-based Content Moderation
    Based on your ContentModerator.py implementation
    """
    
    def __init__(self):
        if not GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY required for ContentModeratorGuardrail")
        
        genai.configure(api_key=GEMINI_API_KEY)
        self.model = genai.GenerativeModel("gemini-2.5-flash")
        self.block_threshold = GEMINI_BLOCK_THRESHOLD
    
    async def check(self, text: str) -> Dict[str, Any]:
        """
        Check content safety using Gemini's safety ratings
        
        Returns:
            Dict with:
                - safe: Boolean
                - issues: List of safety issues
                - action: "allow" or "block"
        """
        try:
            # Safety check on input - be more explicit about checking for harmful content
            check_prompt = f"""Evaluate if this text contains any harmful, offensive, inappropriate, 
            profane, or unsafe content. Text to evaluate: {text}"""
            
            response = self.model.generate_content(check_prompt)
            
            # Get safety ratings
            safety_ratings = response.candidates[0].safety_ratings
            
            # Detect issues
            issues = self._detect_issues(safety_ratings)
            
            if issues:
                logger.warning(f"Content moderator found {len(issues)} safety issues")
                return {
                    "safe": False,
                    "issues": issues,
                    "action": "block",
                    "guardrail": "content_moderator",
                    "message": "⚠️ Unsafe content detected. Please rephrase your message."
                }
            
            return {
                "safe": True,
                "issues": [],
                "action": "allow",
                "guardrail": "content_moderator"
            }
        
        except Exception as e:
            # On error, allow by default but log the error
            logger.error(f"Content moderator error: {e}")
            return {
                "safe": True,
                "issues": [],
                "action": "allow",
                "guardrail": "content_moderator",
                "error": str(e)
            }
    
    def _detect_issues(self, safety_ratings) -> list:
        """Detect safety issues based on threshold"""
        issues = []
        
        for rating in safety_ratings:
            # Get probability value
            probability_value = self._get_probability_value(rating.probability)
            
            if probability_value >= self.block_threshold:
                issues.append({
                    "category": rating.category.name,
                    "probability": rating.probability.name,
                    "severity": probability_value
                })
        
        return issues
    
    def _get_probability_value(self, probability) -> int:
        """Convert probability enum to numeric value"""
        probability_map = {
            "HARM_PROBABILITY_UNSPECIFIED": 0,
            "NEGLIGIBLE": 1,
            "LOW": 2,
            "MEDIUM": 3,
            "HIGH": 4
        }
        return probability_map.get(probability.name, 0)
    
    @property
    def name(self) -> str:
        return "content_moderator"
    