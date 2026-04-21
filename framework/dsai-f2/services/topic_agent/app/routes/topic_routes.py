from fastapi import APIRouter, HTTPException, Query
from app.model.models import QueryInput, TopicModelOutput, FlinkEvent
from app.streams.inference import run_zero_shot_classification
from app.config.config import MODEL_CONFIG

import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

router = APIRouter()

@router.post(MODEL_CONFIG.classify_topic_path, response_model=TopicModelOutput)
async def classify_topic_endpoint(
    query_input: FlinkEvent,
    label_type: str = Query(
        "candidate_labels",
        description="Which label set to use: candidate_labels, action_labels, api_call_labels"
    )
):
    logger.info(f"[➡️ Topic] Received request with Correlation ID: {query_input}")
    classification_result = run_zero_shot_classification(
        query_input.raw_query,
        MODEL_CONFIG,
        label_type
    )
    if isinstance(classification_result, list):
        labels = [item["label"] for item in classification_result]
        scores = [item["score"] for item in classification_result]
    elif isinstance(classification_result, dict):
        labels = classification_result.get("labels", [])
        scores = classification_result.get("scores", [])
    else:
        raise HTTPException(status_code=500, detail="Unexpected model output format.")
    if not labels or not scores:
        raise HTTPException(status_code=500, detail="Model returned empty results.")
    all_scores_dict = dict(zip(labels, scores))

    logger.info(f"[✅ Topic] Classified primary topic as {labels[0]} with confidence {scores[0]:.4f} for ID: {query_input.correlation_id}")
    return TopicModelOutput(
        correlation_id=query_input.correlation_id,
        primary_topic=labels[0],
        confidence_score=scores[0],
        all_scores=all_scores_dict
    )
