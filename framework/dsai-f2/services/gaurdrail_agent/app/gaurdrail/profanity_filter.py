# app/guardrails/profanity_filter.py
import logging
import re
from typing import Dict, Any

logger = logging.getLogger(__name__)

class ProfanityFilterGuardrail:
    """
    Profanity and offensive language detection
    """
    
    def __init__(self):
        # Common profanity list (expandable)
        self.profanity_list = [
            # Strong profanity
            r'\bfuck\w*\b', r'\bshit\w*\b', r'\bass\w*\b', r'\bbitch\w*\b',
            r'\bdamn\w*\b', r'\bhell\b', r'\bcrap\w*\b', r'\bbastard\w*\b',
            
            # Offensive terms
            r'\bnigga\w*\b', r'\bnigger\w*\b', r'\bfag\w*\b', r'\bfaggot\w*\b',
            r'\bretard\w*\b', r'\bcunt\w*\b', r'\bcock\w*\b', r'\bdick\w*\b',
            r'\bpussy\w*\b', r'\bwhore\w*\b', r'\bslut\w*\b',
            
            # Variations and intentional misspellings
            r'\bf+u+c+k+\w*\b', r'\bs+h+i+t+\w*\b', r'\bb+i+t+c+h+\w*\b',
            r'\bmofo\b', r'\bmotherfucker\w*\b', r'\bmockerfucker\w*\b',
            r'\basshole\w*\b', r'\bdumbass\w*\b', r'\bjackass\w*\b',
            
            # Leetspeak variations
            r'\bf\*ck\w*\b', r'\bsh\*t\w*\b', r'\bf@ck\w*\b', r'\bfu\$k\w*\b',
            r'\bf u c k\w*\b', r'\bs h i t\w*\b',
        ]
        
        # Compile patterns for efficiency
        self.patterns = [
            re.compile(pattern, re.IGNORECASE) 
            for pattern in self.profanity_list
        ]
        
        logger.info(f"Profanity filter initialized with {len(self.patterns)} patterns")
    
    async def check(self, text: str) -> Dict[str, Any]:
        """
        Check for profanity in text
        
        Returns:
            Dict with:
                - safe: Boolean
                - issues: List of detected profanity
                - action: "allow" or "block"
        """
        detected = []
        
        # Check each pattern
        for pattern in self.patterns:
            matches = pattern.finditer(text)
            for match in matches:
                word = match.group(0)
                detected.append({
                    "word": word,
                    "position": match.start(),
                    "censored": self._censor_word(word)
                })
        
        if detected:
            logger.warning(f"Profanity detected: {len(detected)} words")
            return {
                "safe": False,
                "issues": detected,
                "action": "block",
                "guardrail": "profanity_filter",
                "message": f"⚠️ Inappropriate language detected. Please keep your messages respectful."
            }
        
        return {
            "safe": True,
            "issues": [],
            "action": "allow",
            "guardrail": "profanity_filter"
        }
    
    def _censor_word(self, word: str) -> str:
        """Censor a word for logging"""
        if len(word) <= 2:
            return "*" * len(word)
        return word[0] + "*" * (len(word) - 2) + word[-1]
    
    @property
    def name(self) -> str:
        return "profanity_filter"