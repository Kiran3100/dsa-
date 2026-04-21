# from anthropic import Anthropic
import json
from services.sentiment_agent.app.llm.factory.LLMAdapter import LLMAdapter

class ClaudeAdapter(LLMAdapter):

    async def analyze_sentiment(self, text: str):
        conf = self.config["claude"]

        client = Anthropic(api_key=conf["api_key"])
        prompt = f"Classify sentiment and return JSON list. Text: {text}"

        resp = client.messages.create(
            model=conf["model_name"],
            max_tokens=256,
            messages=[{"role": "user", "content": prompt}]
        )

        return json.loads(resp.content[0].text)
