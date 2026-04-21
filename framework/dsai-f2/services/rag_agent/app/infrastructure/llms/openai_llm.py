import os
from openai import OpenAI

from app.domain.ports.llm import LLMProvider
from app.core.app_config import AppConfig


class OpenAILLMProvider(LLMProvider):

    def __init__(self):
        cfg = AppConfig.get().llm["openai"]

        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY not found in .env")

        self.client = OpenAI(
            api_key=api_key,
            organization=os.getenv("OPENAI_ORG_ID"),
            project=os.getenv("OPENAI_PROJECT_ID")
        )
        self.model = cfg["model"]
        self.temperature = cfg["temperature"]
        self.max_tokens = cfg["max_tokens"]
       ## print(f"Initialized OpenAILLMProvider with model {self.model}")

    def generate(self, prompt: str) -> str:
        response = self.client.responses.create(
            model=self.model,
            input=prompt,
            temperature=self.temperature,
            max_output_tokens=self.max_tokens
        )
        return response.output_text.strip()
