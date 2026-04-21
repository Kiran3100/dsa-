# app/guardrails/services/presidio_service.py
from .base_service import Service
from typing import Dict, Any
from presidio_analyzer import AnalyzerEngine, PatternRecognizer, Pattern
from presidio_analyzer.nlp_engine import NlpEngineProvider
import os

# Minimal Presidio init (may require additional model downloads in real env)
nlp_config = {
    "nlp_engine_name": "spacy",
    "models": [{"lang_code": "en", "model_name": "en_core_web_sm"}]
}
_provider = NlpEngineProvider(nlp_configuration=nlp_config)
_nlp = _provider.create_engine()
_analyzer = AnalyzerEngine(nlp_engine=_nlp, supported_languages=["en"])

# Add a basic phone recognizer if you need
phone_pattern = Pattern(name="PHONE_NUMBER", regex=r"\+?\d[\d\s-]{9,12}", score=0.8)
phone_recognizer = PatternRecognizer(supported_entity="PHONE_NUMBER", patterns=[phone_pattern])
_analyzer.registry.add_recognizer(phone_recognizer)

class PresidioService(Service):
    name = "presidio"

    async def check(self, text: str) -> Dict[str, Any]:
        results = _analyzer.analyze(text=text, language="en")
        issues = []
        for r in results:
            issues.append({"entity": r.entity_type, "start": r.start, "end": r.end, "score": r.score})
        allowed = len(issues) == 0
        return {"allowed": allowed, "action": "block" if not allowed else "allow", "issues": issues, "meta": {}}
