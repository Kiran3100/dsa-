from openai import OpenAI
import json
from app.llm.factory.base import LLMAdapter

class OpenAIAdapter(LLMAdapter):

    def __init__(self, config):
        self.client = OpenAI(api_key=config.openai.api_key)

    async def predict(self, text: str):
        resp = self.client.chat.completions.create(
            model="gpt-4.1",
            messages=[
                {"role": "system", "content": "Return entities in JSON format"},
                {"role": "user", "content": text}
            ]
        )
        return resp.choices[0].message["content"]
