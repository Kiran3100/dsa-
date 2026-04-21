import os
from openai import OpenAI
from typing import List
from app.domain.ports.embedding import EmbeddingProvider
#import random
from app.core.app_config import AppConfig


class OpenAIEmbeddingProvider(EmbeddingProvider):

    def __init__(self):
        cfg = AppConfig.get().llm["openai"]

        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY not found in .env")

        self.client = OpenAI(api_key=api_key)
        self.model = cfg["embadding_model"]


    def embed(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []

        # 1. Call OpenAI embeddings API
        response = self.client.embeddings.create(
            model=self.model,
            input=texts
        )

        # 2. Extract vectors in correct order
        embeddings = [item.embedding for item in response.data]

        return embeddings

    #def embed(self, texts: List[str]) -> List[List[float]]:
    #    # v1 stub: generate fake vectors
    #    return [[random.random() for _ in range(1536)] for _ in texts]
