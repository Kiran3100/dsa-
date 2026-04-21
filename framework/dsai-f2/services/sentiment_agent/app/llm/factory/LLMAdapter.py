from abc import ABC, abstractmethod

class LLMAdapter(ABC):

    def __init__(self, config: dict):
        self.config = config

    @abstractmethod
    async def analyze_sentiment(self, text: str) -> dict:
        pass
