from abc import ABC, abstractmethod

class LLMAdapter(ABC):
    """
    Abstract base class for all LLM adapters.
    Each adapter receives the provider config dict from llm_config.json
    """

    def __init__(self, config: dict):
        """
        Args:
            config: Provider-specific config dict from llm_config.json
                   Contains: adapter, model_name, api_key, model_url, etc.
        """
        self.config = config

    @abstractmethod
    async def predict(self, text: str) -> dict:
        """
        Extract named entities from text.
        
        Args:
            text: Input text to analyze
            
        Returns:
            dict: Extracted entities in format:
                  {"entities": [{"text": "...", "label": "...", "start": 0, "end": 5}]}
        """
        pass