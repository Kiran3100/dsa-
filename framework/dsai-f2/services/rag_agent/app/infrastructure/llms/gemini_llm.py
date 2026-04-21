import os
from google import genai
from google.genai import types

from app.domain.ports.llm import LLMProvider
from app.core.app_config import AppConfig


class GeminiLLMProvider(LLMProvider):

    def __init__(self):
        cfg = AppConfig.get().llm["gemini"]

        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY not found in .env")

        # Initialize the Google GenAI Client
        self.client = genai.Client(api_key=api_key)
        
        self.model = cfg["model"]  # e.g., "gemini-2.0-flash"
        self.temperature = cfg["temperature"]
        self.max_tokens = cfg["max_tokens"]

    def generate(self, prompt: str) -> str:
        # Configuration for content generation
        config = types.GenerateContentConfig(
            temperature=self.temperature,
            max_output_tokens=self.max_tokens,
        )

        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
            config=config
        )
        
        # Access the text directly from the response object
        return response.text.strip()