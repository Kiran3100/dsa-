from app.config.llm_loader import LLM_RESOLVED_CONFIG
from app.utils.dynamic_import import import_class   # you must have this

class LLMFactory:

    @staticmethod
    def get_llm_client():
        provider = LLM_RESOLVED_CONFIG["provider"]

        # This is already a dict containing adapter, model_name, model_url, api_key
        provider_cfg = LLM_RESOLVED_CONFIG["provider_settings"]

        adapter_path = provider_cfg["adapter"]
        AdapterClass = import_class(adapter_path)

        return AdapterClass(provider_cfg)
