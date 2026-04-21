from fastapi import HTTPException
import requests
import json 
from app.llm.factory.LLMAdapter import LLMAdapter
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class HuggingFaceAdapter(LLMAdapter):
    def __init__(self, config: dict):
        self.model = config["model_name"]
        self.api_key = config["api_key"]
        self.url = config["model_url"]
        
        logger.info(f"[HuggingFace] Initialized with model: {self.model}")
        logger.info(f"[HuggingFace] URL: {self.url}")

    def classify(self, text, labels):
        logger.info("=" * 80)
        logger.info("[HuggingFace] CLASSIFY CALLED")
        logger.info(f"[HuggingFace] Input text: {text}")
        logger.info(f"[HuggingFace] Labels: {labels}")
        logger.info(f"[HuggingFace] Labels type: {type(labels)}")
        logger.info(f"[HuggingFace] Number of labels: {len(labels) if isinstance(labels, list) else 'N/A'}")
        
        payload = {
            "inputs": text,
            "parameters": {
                "candidate_labels": labels,
                "multi_label": False
            }
        }
        
        full_url = self.url + self.model
        logger.info(f"[HuggingFace] Full URL: {full_url}")
        logger.info(f"[HuggingFace] Payload: {json.dumps(payload, indent=2)}")
        
        headers = {"Authorization": f"Bearer {self.api_key}"}
        
        try:
            response = requests.post(full_url, headers=headers, json=payload, timeout=10)
            
            logger.info(f"[HuggingFace] Response Status: {response.status_code}")
            logger.info(f"[HuggingFace] Response Headers: {dict(response.headers)}")
            logger.info(f"[HuggingFace] Response Body: {response.text[:1000]}")
            
            response.raise_for_status()
            
            result = response.json()
            logger.info(f"[HuggingFace] Parsed Result: {json.dumps(result, indent=2)}")
            logger.info("=" * 80)
            
            return result
            
        except requests.exceptions.RequestException as e:
            logger.info(f"[HuggingFace ERROR] Request failed: {str(e)}")
            logger.info(f"[HuggingFace ERROR] Response text: {response.text if 'response' in locals() else 'No response'}")
            raise HTTPException(status_code=503, detail=f"External model inference failed: {e}")
        except json.JSONDecodeError as e:
            logger.info(f"[HuggingFace ERROR] JSON decode failed: {str(e)}")
            logger.info(f"[HuggingFace ERROR] Response text: {response.text}")
            raise HTTPException(status_code=500, detail="Invalid response format from external model.")

    async def generate(self, prompt: str) -> str:
        # Dummy implementation to satisfy abstract method
        return str(self.classify(prompt, []))