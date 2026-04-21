import json
from services.sentiment_agent.app.llm.factory.LLMAdapter import LLMAdapter

class GeminiAdapter(LLMAdapter):

    async def analyze_sentiment(self, text: str):
        conf = self.config["gemini"]

        client = genai.Client(api_key=conf["api_key"])
        prompt = f"Classify sentiment and return JSON list. Text: {text}"

        result = client.models.generate_content(
            model=conf["model_name"],
            contents=prompt
        )

        return json.loads(result.text)
