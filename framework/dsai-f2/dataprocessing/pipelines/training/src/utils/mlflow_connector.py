import mlflow
from src.utils.logger import Logger

class MLflowConnector:
    def __init__(self, tracking_uri):
        self.tracking_uri = tracking_uri
        mlflow.set_tracking_uri(tracking_uri)
        Logger.info(f"MLflow Tracking URI set to: {tracking_uri}")

    def get_run_status(self, run_id):
        return mlflow.get_run(run_id).info.status