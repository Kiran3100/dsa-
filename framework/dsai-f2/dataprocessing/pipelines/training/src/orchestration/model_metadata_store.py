import json
from datetime import datetime

class ModelMetadataStore:
    def __init__(self, context):
        self.context = context

    def save_metadata(self, path):
        metadata = {
            "job_name": self.context.config.get("job_name"),
            "timestamp": datetime.now().isoformat(),
            "metrics": self.context.latest_metrics,
            "model_type": str(type(self.context.active_model)),
            "spark_version": self.context.spark.version if self.context.spark else "N/A"
        }
        
        with open(path, 'w') as f:
            json.dump(metadata, f, indent=4)
        
        print(f"Model metadata archived at {path}")