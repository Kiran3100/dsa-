from openai import OpenAI
import json
from app.llm.factory.base import LLMAdapter

class OpenAIAdapter(LLMAdapter):

    async def analyze_sentiment(self, text: str):
        model_conf = self.config["openai"]

        client = OpenAI(api_key=model_conf["api_key"])

        prompt = f"Classify sentiment (POSITIVE, NEGATIVE, NEUTRAL) and return JSON list. Text: {text}"

        resp = client.chat.completions.create(
            model=model_conf["model_name"],
            messages=[{"role": "user", "content": prompt}]
        )

        return json.loads(resp.choices[0].message["content"])
