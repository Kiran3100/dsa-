# app/guardrails/inference.py
from app.config.llm_loader import PROVIDER, MODEL_NAME, PROVIDER_SETTINGS, get_provider_api_key
from app.config.guardrails_config import ENABLED_SERVICES, SERVICE_ORDER, NEMO_CONFIG
from app.llm.factory import get_llm_client
from app.gaurdrail.pipeline import SafetyPipeline
import asyncio

# Build pipeline using enabled services and configured order
_enabled = list(ENABLED_SERVICES)
_pipeline = SafetyPipeline(enabled_services=_enabled, order=SERVICE_ORDER)

# Initialize LLM client for direct generation (skip NeMo for now)
_llm = None
if PROVIDER and MODEL_NAME:
    try:
        _llm = get_llm_client(
            provider=PROVIDER,
            model_name=MODEL_NAME,
            api_key=get_provider_api_key(PROVIDER),
            provider_settings=PROVIDER_SETTINGS.get(PROVIDER, {})
        )
    except Exception as e:
        print(f"Warning: Could not initialize LLM client: {e}")

async def process_input(user_input: str) -> dict:
    # 1) run safety pipeline
    safety = await _pipeline.run(user_input)
    if not safety.get("allowed", True):
        return {"allowed": False, "reason": "blocked_by_safety", "details": safety}

    # 2) Generate response using LLM if available
    if _llm:
        try:
            result = await _llm.generate(user_input)
            return {"allowed": True, "response": result.get("text", "")}
        except Exception as e:
            return {"allowed": True, "response": f"Error generating response: {str(e)}"}
    else:
        # No LLM configured, just return that input passed safety checks
        return {"allowed": True, "response": "Input passed all safety checks. No LLM configured for generation."}