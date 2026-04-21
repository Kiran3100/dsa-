# app/guardrails/engine.py
from nemoguardrails import LLMRails, RailsConfig
from app.config.guardrails_config import NEMO_CONFIG
from app.config.llm_loader import PROVIDER, MODEL_NAME, PROVIDER_SETTINGS, get_provider_api_key
from app.llm.factory import get_llm_client
import asyncio
import os

class GuardrailsEngine:
    def __init__(self, yaml_content: str = None, colang_content: str = None):
        yaml_content = yaml_content or NEMO_CONFIG.get("yaml_content")
        colang_content = colang_content or NEMO_CONFIG.get("colang_content")
        
        if yaml_content is None and colang_content is None:
            # Validate we have required config
            if not PROVIDER:
                raise ValueError("PROVIDER not configured in llm_config.json")
            if not MODEL_NAME:
                raise ValueError("MODEL_NAME not configured in llm_config.json")
            
            provider = PROVIDER.lower()
            model = MODEL_NAME
            api_key = get_provider_api_key(provider)
            
            if not api_key:
                raise ValueError(f"API key not found for provider '{provider}'. Check your .env file.")
            
            # Set environment variable for the provider
            if provider == "openai":
                os.environ.setdefault("OPENAI_API_KEY", api_key)
                yaml_content = f"""models:
- type: main
  engine: openai
  model: {model}
"""
            elif provider == "gemini":
                os.environ.setdefault("GOOGLE_API_KEY", api_key)
                yaml_content = f"""models:
- type: main
  engine: google
  model: {model}
"""
            else:
                raise ValueError(f"NeMo Guardrails requires yaml_content/colang_content or a supported provider (openai/gemini). Current provider: {provider}")
        
        config = RailsConfig.from_content(yaml_content=yaml_content, colang_content=colang_content)
        self.rails = LLMRails(config)

    async def generate_async(self, prompt: str):
        # wrapper to call rails.generate_async
        return await self.rails.generate_async(prompt=prompt)

    def generate(self, prompt: str):
        return self.rails.generate(prompt)