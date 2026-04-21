import mlflow
from src.utils.logger import Logger

class ModelRegistryApp:
    @staticmethod
    def register_best_model(run_id, model_name):
        """Registers the model in MLflow Model Registry"""
        model_uri = f"runs:/{run_id}/model"
        result = mlflow.register_model(model_uri, model_name)
        
        Logger.info(f"Successfully registered model: {model_name}, Version: {result.version}")
        return result