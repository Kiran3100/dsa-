from app.infrastructure.embeddings.openai_embedding import OpenAIEmbeddingProvider
from app.infrastructure.embeddings.gemini_embedding import GeminiEmbedder
from app.core.app_config import AppConfig


class EmbeddingFactory:

    @staticmethod
    def create():
        provider = AppConfig.get().llm["provider"]

        if provider == "openai":
            return OpenAIEmbeddingProvider()
        
        if provider == "gemini":
            return GeminiEmbedder()

        raise ValueError(f"Unsupported embedding provider: {provider}")
