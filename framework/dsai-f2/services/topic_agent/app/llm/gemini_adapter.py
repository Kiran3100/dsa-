import requests
import json
import os
from app.llm.factory.LLMAdapter import LLMAdapter

class GeminiAdapter(LLMAdapter):

    def __init__(self, config: dict):
        self.model_version = config.get("model_name", "gemini-2.0-flash")
        self.api_key = config.get("api_key")
        if "exp" in self.model_version or "preview" in self.model_version:
            version_path = "v1beta"
        else:
            version_path = "v1"
        
        self.base_url = f"https://generativelanguage.googleapis.com/{version_path}/models"
        self.timeout = config.get("timeout", 20)

        if not self.api_key:
            raise ValueError("Gemini API key missing.")

    def classify(self, text, labels):
        prompt = (
        "Return a JSON array of objects with 'label' and 'score' keys. "
        "Order by score descending. "
        f"Text to classify: '''{text}'''\n"
        f"Candidate labels: {labels}"
    )

        version = "v1beta" if "exp" in self.model_version or "preview" in self.model_version else "v1"
        url = f"https://generativelanguage.googleapis.com/{version}/models/{self.model_version}:generateContent"

        headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": self.api_key
    }

    # 2. Correct camelCase keys for the REST API
        payload = {
        "contents": [{
            "parts": [{"text": prompt}]
        }],
        "generation_config": {
            "temperature": 0,
            "maxOutputTokens": 1000,
        }
    }

        print(f"[GeminiAdapter] Classifying with {self.model_version} via {version}")
    
        try:
            r = requests.post(url, json=payload, headers=headers, timeout=self.timeout)
            if r.status_code != 200:
                print(f"[ERROR] HTTP {r.status_code}: {r.text}")
                r.raise_for_status()
            
            response_json = r.json()
        
        # 3. Safe extraction of the text part
            try:
                text_out = response_json["candidates"][0]["content"]["parts"][0]["text"]
            # Since we used application/json, text_out is a raw JSON string
                return json.loads(text_out)
            except (KeyError, IndexError) as e:
                print(f"[ERROR] Unexpected API structure: {response_json}")
                return {"error": "Invalid API response structure", "details": str(e)}
            
        except json.JSONDecodeError:
            print(f"[ERROR] Model failed to return valid JSON: {text_out}")
            return {"error": "JSON decode failure", "raw": text_out}
        except Exception as e:
            print(f"[ERROR] Classification failed: {str(e)}")
            raise

    async def generate(self, prompt: str) -> str:
        """Generate text using Gemini API with automatic version routing"""
    
    # 1. Determine the correct API version path
    # Experimental/Preview models usually require v1beta
        version_path = "v1beta" if "exp" in self.model_version or "preview" in self.model_version else "v1"
        url = f"https://generativelanguage.googleapis.com/{version_path}/models/{self.model_version}:generateContent"
    
        headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": self.api_key
    }
    
        payload = {
        "contents": [{
            "parts": [{"text": prompt}]
        }],
        "generationConfig": {
            "temperature": 0.7, # Slightly higher for general generation
            "maxOutputTokens": 1000
        }
    }
    
        print(f"[GeminiAdapter] Generating with {self.model_version} via {version_path}")
        try:
            r = requests.post(url, json=payload, headers=headers, timeout=self.timeout)
            r.raise_for_status()
        
            response = r.json()
        
        # Safely extract the text
            return response["candidates"][0]["content"]["parts"][0]["text"]
        
        except requests.exceptions.HTTPError as e:
            print(f"[ERROR] API Call Failed: {e}")
            if r.status_code == 404:
                print(f"HINT: Model '{self.model_version}' might not exist in {version_path}.")
            raise 
        except (KeyError, IndexError):
            print(f"[ERROR] Unexpected API response: {response}")
            return "Error: Could not parse response from Gemini."