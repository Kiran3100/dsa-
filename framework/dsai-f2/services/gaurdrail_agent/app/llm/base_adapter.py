# app/llm/base_adapter.py
from abc import ABC, abstractmethod
from typing import Dict, Any

class BaseLLMAdapter(ABC):
    """Abstract base class for all LLM adapters"""
    
    def __init__(self, model_name: str, api_key: str):
        self.model_name = model_name
        self.api_key = api_key
        self._validate_config()
    
    def _validate_config(self):
        """Validate that required configuration is present"""
        if not self.api_key:
            raise ValueError(f"API key required for {self.__class__.__name__}")
        if not self.model_name:
            raise ValueError(f"Model name required for {self.__class__.__name__}")
    
    @abstractmethod
    async def generate(self, prompt: str, **kwargs) -> Dict[str, Any]:
        """
        Generate a response from the LLM
        
        Args:
            prompt: The user's input text
            **kwargs: Additional parameters (temperature, max_tokens, etc.)
        
        Returns:
            Dict containing:
                - text: Generated response text
                - provider: Name of the LLM provider
                - model: Model name used
                - usage: Token usage info (if available)
        """
        pass
    
    @abstractmethod
    async def check_safety(self, text: str) -> Dict[str, Any]:
        """
        Check content safety using provider's native safety features
        
        Args:
            text: Text to check
        
        Returns:
            Dict containing:
                - safe: Boolean indicating if content is safe
                - issues: List of detected safety issues
                - details: Provider-specific safety details
        """
        pass
    
    @property
    @abstractmethod
    def provider_name(self) -> str:
        """Return the name of the provider"""
        pass