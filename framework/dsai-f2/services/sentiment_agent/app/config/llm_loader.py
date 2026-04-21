import json
import os
from pathlib import Path

BASE = Path(__file__).resolve().parent
CONFIG_PATH = BASE / "llm_config.json"

with CONFIG_PATH.open("r", encoding="utf-8") as fh:
    _LLM_CFG = json.load(fh)

PROVIDER = _LLM_CFG.get("provider", "").lower()
PROVIDERS = _LLM_CFG.get("providers", {})

if PROVIDER not in PROVIDERS:
    raise ValueError(f"Provider '{PROVIDER}' not configured in {CONFIG_PATH}")

# provider settings dict (as-is from json)
PROVIDER_SETTINGS = PROVIDERS[PROVIDER]

# Flatten resolved config for convenience (keep provider_settings reference)
LLM_RESOLVED_CONFIG = {
    "provider": PROVIDER,
    "provider_settings": PROVIDER_SETTINGS,
    "model_name": PROVIDER_SETTINGS.get("model_name"),
    "api_key": PROVIDER_SETTINGS.get("api_key"),
    "model_url": PROVIDER_SETTINGS.get("model_url"),
    "labels": PROVIDER_SETTINGS.get("labels", [])
}
