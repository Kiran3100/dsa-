# app/guardrails/services/openai_moderation_service.py
from .base_service import Service
from typing import Dict, Any
from app.llm.openai_adapter import OpenAIAdapter
from app.config.llm_loader import PROVIDER_SETTINGS, PROVIDER, MODEL_NAME, get_provider_api_key

class OpenAIModerationService(Service):
    name = "openai_moderation"

    def __init__(self):
        # find openai settings
        openai_cfg = PROVIDER_SETTINGS.get("openai", {})
        api_key = get_provider_api_key("openai")
        model_for_moderation = openai_cfg.get("moderation_model") or None
        self.adapter = OpenAIAdapter(model_name=MODEL_NAME if PROVIDER == "openai" else (openai_cfg.get("model_name") or "gpt-4o-mini"), api_key=api_key, provider_settings=openai_cfg)

    async def check(self, text: str) -> Dict[str, Any]:
        res = await self.adapter.moderate(text)
        # OpenAI moderation returns a structure with "results" etc.
        issues = []
        allowed = True
        results = res.get("results") if isinstance(res, dict) else None
        if results:
            for r in results:
                # example: r["flagged"] or categories/likelihoods
                if r.get("flagged"):
                    allowed = False
                    issues.append(r)
        else:
            # some API shapes return 'categories' etc
            if res.get("flagged"):
                allowed = False
                issues.append(res)
        return {"allowed": allowed, "action": "block" if not allowed else "allow", "issues": issues, "meta": res}
