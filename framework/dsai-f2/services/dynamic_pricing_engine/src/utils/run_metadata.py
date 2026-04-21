import uuid
from datetime import datetime


def generate_run_metadata(model_version="v1.0"):

    timestamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    run_id = uuid.uuid4().hex[:6].upper()

    return {
        "timestamp": timestamp,
        "model_version": model_version,
        "run_id": run_id
    }