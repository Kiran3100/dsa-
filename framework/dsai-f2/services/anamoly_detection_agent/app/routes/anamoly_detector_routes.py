from fastapi import APIRouter
from app.model.models import AnomalyInput, AnomalyOutput
from app.agents.inference import run_anomaly_model
from app.config.config import ANOMALY_MODEL_CONFIG

router = APIRouter()

@router.post(ANOMALY_MODEL_CONFIG.detect_anomaly_path, response_model=AnomalyOutput)
async def detect_anomaly_endpoint(anomaly_input: AnomalyInput):
    threshold = ANOMALY_MODEL_CONFIG.anomaly_threshold
    detection_result = run_anomaly_model(anomaly_input.features, threshold)

    return AnomalyOutput(
        correlation_id=anomaly_input.correlation_id,
        is_anomaly=detection_result["is_anomaly"],
        primary_metric=detection_result["primary_metric"],
        anomaly_score=detection_result["anomaly_score"],
        details=detection_result["details"]
    )

@router.get("/health", include_in_schema=False)
async def health_check():
    return {"status": "healthy"}