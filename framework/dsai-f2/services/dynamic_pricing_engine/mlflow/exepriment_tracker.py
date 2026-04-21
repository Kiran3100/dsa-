import mlflow
import mlflow.sklearn


class ExperimentTracker:

    def __init__(self, model_name, model_version):
        self.model_name = model_name
        self.model_version = model_version

    def start_run(self):
        return mlflow.start_run(
            run_name=f"{self.model_name}_{self.model_version}"
        )

    def log_params(self, params: dict):
        mlflow.log_params(params)

    def log_metrics(self, metrics: dict):
        mlflow.log_metrics(metrics)

    def log_model(self, model):
        mlflow.sklearn.log_model(
            model,
            artifact_path=self.model_name
        )

    def end_run(self):
        mlflow.end_run()