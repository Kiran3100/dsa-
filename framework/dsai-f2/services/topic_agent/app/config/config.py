import os
from pathlib import Path
from app.model.models import TopicModelConfig

BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "topic_model_config.json"

if not CONFIG_PATH.exists():
    raise FileNotFoundError(f"Topic config not found: {CONFIG_PATH}")

MODEL_CONFIG = TopicModelConfig.from_json(str(CONFIG_PATH))

