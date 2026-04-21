import requests
from fastapi import HTTPException
from services.ner_agent.app.llm.factory.LLMAdapter import LLMAdapter

class HuggingFaceAdapter(LLMAdapter):

      def __init__(self, config):
        self.model = config.huggingface.model_name
        self.url = config.huggingface.model_url + self.model
        self.api_key = config.huggingface.api_key

      async def predict(self, text: str):
        headers = {
            "Authorization": f"Bearer {self.api_key}"
        }

        payload = {"inputs": text}

        resp = requests.post(self.url, json=payload, headers=headers)
        resp.raise_for_status()

        return resp.json()    # huggingface NER returns list

