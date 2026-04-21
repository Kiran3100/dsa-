import random
from typing import List, Dict
from app.model.models import AnomalyFeature

def run_anomaly_model(features: List[AnomalyFeature], threshold: float) -> Dict:
    total_score = sum(f.current_value for f in features)
    simulated_score = min(1.0, total_score * random.uniform(0.001, 0.05))
    is_anomalous = simulated_score > threshold
    primary_metric_name = max(features, key=lambda f: f.current_value).feature_name

    return {
        "is_anomaly": is_anomalous,
        "primary_metric": primary_metric_name,
        "anomaly_score": simulated_score,
        "details": {
            "threshold_used": str(threshold),
            "simulated_factor": "Based on a 5% random multiplier of feature sum."
        }
    }
