from typing import List
import os
from app.core.app_config import AppConfig
from google import genai
from google.genai import types


class GeminiEmbedder:

    def __init__(self):
        cfg = AppConfig.get().llm["gemini"]
        vector_cfg = AppConfig.get().vector_store["config"]

        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY not set")
        
        self.client = genai.Client(api_key=api_key)
        self.model = cfg["embadding_model"]
        self.vector_dimensionality = vector_cfg["vector_size"]

    def embed(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        
        embeddings = []

        for text in texts:
            result = self.client.models.embed_content(
                    model=self.model,
                    contents=text,
                    config=types.EmbedContentConfig(output_dimensionality=self.vector_dimensionality)
                )
            [embedding_obj] = result.embeddings
            embedding_values = embedding_obj.values
            embeddings.append(embedding_values)

        return embeddings