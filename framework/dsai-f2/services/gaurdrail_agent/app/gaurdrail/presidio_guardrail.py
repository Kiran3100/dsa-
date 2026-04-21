# app/guardrails/presidio_guardrail.py
from presidio_analyzer import AnalyzerEngine, PatternRecognizer, Pattern
from presidio_analyzer.nlp_engine import NlpEngineProvider
from typing import Dict, Any
from app.config.config import PRESIDIO_ENTITIES

class PresidioGuardrail:
    """
    PII Detection using Presidio
    Based on your Presidio.py implementation
    """
    
    def __init__(self):
        # Setup NLP engine
        nlp_config = {
            "nlp_engine_name": "spacy",
            "models": [{"lang_code": "en", "model_name": "en_core_web_sm"}]
        }
        
        nlp_provider = NlpEngineProvider(nlp_configuration=nlp_config)
        nlp_engine = nlp_provider.create_engine()
        
        self.analyzer = AnalyzerEngine(
            nlp_engine=nlp_engine,
            supported_languages=["en"]
        )
        
        # Add custom phone recognizer
        phone_pattern = Pattern(
            name="PHONE_NUMBER",
            regex=r"\+?\d[\d\s-]{9,12}",
            score=0.8
        )
        phone_recognizer = PatternRecognizer(
            supported_entity="PHONE_NUMBER",
            patterns=[phone_pattern]
        )
        self.analyzer.registry.add_recognizer(phone_recognizer)
    
    async def check(self, text: str) -> Dict[str, Any]:
        """
        Check for PII in text
        
        Returns:
            Dict with:
                - safe: Boolean
                - issues: List of detected PII
                - action: "allow" or "block"
        """
        # Analyze text for PII
        results = self.analyzer.analyze(
            text=text,
            language="en",
            entities=PRESIDIO_ENTITIES if PRESIDIO_ENTITIES else None
        )
        
        if not results:
            return {
                "safe": True,
                "issues": [],
                "action": "allow",
                "guardrail": "presidio"
            }
        
        # Extract detected PII
        issues = []
        for result in results:
            issues.append({
                "entity_type": result.entity_type,
                "start": result.start,
                "end": result.end,
                "score": result.score,
                "text": text[result.start:result.end]
            })
        
        return {
            "safe": False,
            "issues": issues,
            "action": "block",
            "guardrail": "presidio",
            "message": f"⚠️ Detected {len(issues)} PII entities. Please avoid sharing personal information."
        }
    
    @property
    def name(self) -> str:
        return "presidio"