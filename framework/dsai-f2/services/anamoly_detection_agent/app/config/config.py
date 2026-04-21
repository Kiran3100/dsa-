import os
from app.model.models import AnomalyModelConfig

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ANOMALY_CONFIG_PATH = os.path.join(BASE_DIR, "anomaly_model_config.json")
ANOMALY_MODEL_CONFIG = AnomalyModelConfig.from_json(ANOMALY_CONFIG_PATH)

ANOMALY_CLIENT_PORT="0.0.0.0:50056"