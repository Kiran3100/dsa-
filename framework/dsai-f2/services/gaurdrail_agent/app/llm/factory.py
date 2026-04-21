# app/llm/factory.py
from typing import Dict, Any
from app.llm.base_adapter import BaseLLMAdapter
from app.llm.openai_adapter import OpenAIAdapter
from app.llm.gemini_adapter import GeminiAdapter
from app.llm.anthropic_adapter import AnthropicAdapter

class LLMFactory:
    """Factory for creating LLM adapters"""
    
    # Registry of available adapters
    _adapters = {
        "openai": OpenAIAdapter,
        "gemini": GeminiAdapter,
        "anthropic": AnthropicAdapter
    }
    
    @classmethod
    def create(cls, provider: str, model_name: str, api_key: str) -> BaseLLMAdapter:
        """
        Create an LLM adapter instance
        
        Args:
            provider: Provider name (openai, gemini, anthropic)
            model_name: Model identifier
            api_key: API key for the provider
        
        Returns:
            Instance of appropriate LLM adapter
        
        Raises:
            ValueError: If provider is not supported
        """
        provider = provider.lower()
        
        if provider not in cls._adapters:
            available = ", ".join(cls._adapters.keys())
            raise ValueError(
                f"Unsupported LLM provider: {provider}. "
                f"Available providers: {available}"
            )
        
        adapter_class = cls._adapters[provider]
        return adapter_class(model_name=model_name, api_key=api_key)
    
    @classmethod
    def register_adapter(cls, provider: str, adapter_class: type):
        """
        Register a new adapter (for extensibility)
        
        Args:
            provider: Provider name
            adapter_class: Adapter class (must inherit from BaseLLMAdapter)
        """
        if not issubclass(adapter_class, BaseLLMAdapter):
            raise TypeError(
                f"Adapter must inherit from BaseLLMAdapter, "
                f"got {adapter_class}"
            )
        
        cls._adapters[provider.lower()] = adapter_class
    
    @classmethod
    def get_available_providers(cls) -> list:
        """Get list of available providers"""
        return list(cls._adapters.keys())