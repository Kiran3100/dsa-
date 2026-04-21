import mlflow
import mlflow.sklearn
from src.utils.logger import Logger

class ExperimentTracker:
    """
    The Watchman for ML Experiments. 
    Logs parameters, metrics, and models to MLflow.
    """
    def __init__(self, context):
        self.context = context
        self.experiment_name = context.config.get("experiment_name", "default_experiment")
        mlflow.set_experiment(self.experiment_name)

    def start_run(self):
        """Starts a new MLflow tracking run."""
        run_name = self.context.config.get("job_name", "training_run")
        return mlflow.start_run(run_name=run_name)

    def log_metadata(self):
        """Logs YAML parameters and environment details."""
        params = self.context.config.get("model_params", {})
        mlflow.log_params(params)
        Logger.info(f"Logged {len(params)} parameters to MLflow.")

    def log_metrics(self):
        """Logs metrics calculated by the Evaluator stage."""
        metrics = getattr(self.context, "latest_metrics", {})
        if metrics:
            mlflow.log_metrics(metrics)
            Logger.info(f"Logged metrics to MLflow: {metrics}")

    def log_model(self, model, model_name="model"):
        """Saves the trained model artifact."""
        if model:
            mlflow.sklearn.log_model(model, artifact_path=model_name)
            Logger.info(f"Model '{model_name}' registered in MLflow.")

    def end_run(self):
        """Closes the current tracking session."""
        mlflow.end_run()