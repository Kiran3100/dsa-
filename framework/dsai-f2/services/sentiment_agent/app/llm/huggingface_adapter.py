import requests
from fastapi import HTTPException
from app.llm.factory.LLMAdapter import LLMAdapter

class HuggingFaceAdapter(LLMAdapter):

    async def analyze_sentiment(self, text: str):
        print("Using HuggingFaceAdapter for sentiment analysis")
        print(f"Text: {text}")
        print(f"Config: {self.config}")
        api_key = self.config["api_key"]

        url = f"{self.config['model_url']}{self.config['model_name']}"
        headers = {"Authorization": f"Bearer {api_key}"}
        payload = {"inputs": text}

        try:
            res = requests.post(url, headers=headers, json=payload, timeout=10)
            res.raise_for_status()
            return res.json()
        except Exception as e:
            raise HTTPException(status_code=503, detail=str(e))
