# app/guardrails/services/gemini_safety_service.py
from .base_service import Service
from typing import Dict, Any
from app.llm.gemini_adapter import GeminiAdapter
from app.config.llm_loader import PROVIDER_SETTINGS, get_provider_api_key, MODEL_NAME, PROVIDER

class GeminiSafetyService(Service):
    name = "gemini_safety"

    def __init__(self):
        gemini_cfg = PROVIDER_SETTINGS.get("gemini", {})
        api_key = get_provider_api_key("gemini")
        model = gemini_cfg.get("model_name") or MODEL_NAME
        self.adapter = GeminiAdapter(model_name=model, api_key=api_key, provider_settings=gemini_cfg)

    async def check(self, text: str) -> Dict[str, Any]:
        # We use adapter.moderate if implemented
        res = await self.adapter.moderate(text)
        # adapter.moderate returns an object in vendor shape; try to detect issues
        issues = []
        allowed = True
        if isinstance(res, dict):
            # heuristic
            if not res.get("safe", True):
                allowed = False
                issues.append(res)
            elif res.get("results"):
                for r in res.get("results", []):
                    if r.get("severity", 0) > 0:
                        allowed = False
                        issues.append(r)
        return {"allowed": allowed, "action": "block" if not allowed else "allow", "issues": issues, "meta": res}
