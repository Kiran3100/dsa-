# llm/openai_adapter.py
from typing import List, Dict, Any
import os
from wsgiref import headers
import requests
import json
from app.llm.factory.LLMAdapter import LLMAdapter

OPENAI_CHAT_URL = "https://api.openai.com/v1/chat/completions"

class OpenAIAdapter(LLMAdapter):
    def __init__(self, model_version: str, api_key: str = None, timeout: int = 15):
        self.model_version = model_version
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY missing for OpenAIAdapter")
        self.timeout = timeout

    def classify(self, text: str, labels: List[str]) -> Any:
        system = "You are a JSON-only assistant. Return only valid JSON (no explanations)."
        user = (
            "Perform a zero-shot classification. Given the text and candidate labels, return a JSON array of objects "
            "with keys 'label' and 'score' (float 0..1). Order descending by score. "
            f"Text: '''{text}'''. Candidate labels: {labels}."
        )
        payload = {
            "model": self.model_version,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user}
            ],
            "temperature": 0.0,
            "max_tokens": 500
        }
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        r = requests.post(OPENAI_CHAT_URL, headers=headers, json=payload, timeout=self.timeout)
        r.raise_for_status()
        j = r.json()
        # best-effort parsing
        try:
            content = j["choices"][0]["message"]["content"]
        except Exception:
            content = json.dumps(j)
        # try to parse JSON strictly; fall back to extracting first JSON array substring
        try:
            parsed = json.loads(content)
            return parsed
        except Exception:
            import re
            m = re.search(r'(\[.*\])', content, flags=re.S)
            if m:
                try:
                    return json.loads(m.group(1))
                except Exception:
                    pass
            return {"raw": content}
    
    async def generate(self, prompt: str) -> str:
        """Generate text using OpenAI API"""
        payload = {
        "model": self.model_version,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.0,
        "max_tokens": 500
    }
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        r = requests.post(OPENAI_CHAT_URL, headers=headers, json=payload, timeout=self.timeout)
        r.raise_for_status()
        j = r.json()

        return j["choices"][0]["message"]["content"]