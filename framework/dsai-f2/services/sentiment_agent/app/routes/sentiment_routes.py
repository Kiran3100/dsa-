from fastapi import APIRouter, HTTPException
from typing import Optional
from app.model.models import SentimentInput, SentimentModelConfig, SentimentOutput, FlinkEvent
from app.streams.inference import run_sentiment_classification
from app.config.llm_loader import LLM_RESOLVED_CONFIG

labels = LLM_RESOLVED_CONFIG["labels"]

router = APIRouter()

@router.post("/analyze_sentiment", response_model=SentimentOutput)
async def analyze_sentiment_endpoint(sentiment_input: FlinkEvent):
    print(f"[➡️ Sentiment] Received request with Correlation ID: {sentiment_input.correlation_id}")
    classification_result = await run_sentiment_classification(sentiment_input.raw_query)
    if isinstance(classification_result, list) and isinstance(classification_result[0], list):
        classification_result = classification_result[0]
    if not isinstance(classification_result, list) or not classification_result:
        raise HTTPException(status_code=500, detail="Invalid or empty response from sentiment model.")
    try:
        all_scores_dict = {item["label"].upper(): item["score"] for item in classification_result}
    except (KeyError, TypeError):
        raise HTTPException(status_code=500, detail="Unexpected response format from sentiment model.")
    primary_sentiment, confidence_score = max(all_scores_dict.items(), key=lambda x: x[1])
    if primary_sentiment not in labels:
        primary_sentiment = "NEUTRAL"
    
    print(f"[✅ Sentiment] Classified sentiment as {primary_sentiment} with confidence {confidence_score:.4f} for ID: {sentiment_input.correlation_id}")
    return SentimentOutput(
        correlation_id=sentiment_input.correlation_id,
        overall_sentiment=primary_sentiment,
        confidence_score=confidence_score,
        all_scores=all_scores_dict
    )
