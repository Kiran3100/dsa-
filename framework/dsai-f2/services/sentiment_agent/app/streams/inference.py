# import requests
# import json
# from fastapi import HTTPException
# from app.config.config import HUGGINGFACE_API_KEY
# from app.model.models import SentimentModelConfig


# def run_sentiment_classification(text: str, config: SentimentModelConfig):
#     API_URL = f"{config.model_url}{config.model_name}"
#     headers = {"Authorization": f"Bearer {HUGGINGFACE_API_KEY}"}
#     payload = {"inputs": text}
#     try:
#         response = requests.post(API_URL, headers=headers, json=payload, timeout=10)
#         response.raise_for_status()
#         return response.json()
#     except requests.exceptions.RequestException as e:
#         raise HTTPException(status_code=503, detail=f"External model inference failed: {e}")
#     except json.JSONDecodeError:
#         raise HTTPException(status_code=500, detail="Invalid response format from external model.")





# def run_sentiment_classification(text: str):
#     provider = SENTIMENT_MODEL_CONFIG.provider
#     provider_cfg = getattr(SENTIMENT_MODEL_CONFIG, provider)

#     client = LLMFactory.get_llm_client(provider, provider_cfg)
#     return client.analyze_sentiment(text)

# from app.llm.factory import LLMFactory
# from app.config.config import SENTIMENT_MODEL_CONFIG
# from app.model.models import SentimentModelConfig
# import requests
# from fastapi import HTTPException


# def run_sentiment_classification(text: str, config: SentimentModelConfig):

#     provider = config.provider.lower()

#     if provider == "huggingface":
#         p = config.huggingface
#     elif provider == "openai":
#         p = config.openai
#     elif provider == "gemini":
#         p = config.gemini
#     elif provider == "claude":
#         p = config.claude
#     else:
#         raise HTTPException(status_code=400, detail=f"Unsupported provider: {provider}")

#     if not p:
#         raise HTTPException(status_code=500, detail="Provider configuration missing.")

#     API_URL = f"{p.model_url}{p.model_name}"
#     headers = {"Authorization": f"Bearer {p.api_key}"}

#     payload = {"inputs": text}

    # try:
    #     response = requests.post(API_URL, headers=headers, json=payload, timeout=10)
    #     response.raise_for_status()
    #     return response.json()
    # except requests.exceptions.RequestException as e:
    #     raise HTTPException(status_code=503, detail=f"External model inference failed: {e}")


from app.llm.factory.LLMFactory import LLMFactory

async def run_sentiment_classification(text: str):

    client = LLMFactory.get_llm_client()
    return await client.analyze_sentiment(text)