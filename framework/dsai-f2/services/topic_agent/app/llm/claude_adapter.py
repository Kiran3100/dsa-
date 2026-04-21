# llm/claude_adapter.py
from typing import List, Dict, Any
import os
from click import prompt
import requests
import json
from app.llm.factory.LLMAdapter import LLMAdapter

class ClaudeAdapter(LLMAdapter):
    def __init__(self, model_version: str, api_key: str = None, base_url: str = None, timeout: int = 20):
        self.model_version = model_version
        self.api_key = api_key or os.getenv("CLAUDE_API_KEY")
        self.base_url = base_url or os.getenv("CLAUDE_API_URL") or "https://api.anthropic.com/v1/claude/"
        if not self.api_key:
            raise ValueError("CLAUDE_API_KEY missing for ClaudeAdapter")
        self.timeout = timeout

    def classify(self, text: str, labels: List[str]) -> Any:
        # Build prompt asking Claude to return JSON only
        prompt = (
            "Return only valid JSON: an array of objects with keys 'label' and 'score' (float). "
            "Order by descending score. No additional commentary.\n\n"
            f"Text: '''{text}'''\nCandidate labels: {labels}"
        )
        url = (self.base_url.rstrip("/") + "/" + self.model_version) if self.base_url else self.base_url
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        payload = {"prompt": prompt, "max_tokens": 1000}
        r = requests.post(url, headers=headers, json=payload, timeout=self.timeout)
        r.raise_for_status()
        j = r.json()
        content = j.get("completion") or j.get("text") or str(j)
        try:
            return json.loads(content)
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
        """Generate text using Claude API"""
        url = (self.base_url.rstrip("/") + "/" + self.model_version) if self.base_url else self.base_url
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        payload = {"prompt": prompt, "max_tokens": 1000}
        r = requests.post(url, headers=headers, json=payload, timeout=self.timeout)
        r.raise_for_status()
        j = r.json()
        return j.get("completion") or j.get("text") or str(j)