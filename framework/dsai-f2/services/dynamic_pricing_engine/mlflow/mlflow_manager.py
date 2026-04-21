import mlflow
from config.config_service import get_active_config


def setup_mlflow():

    config = get_active_config()

    tracking_uri = config["mlflow"]["tracking_uri"]
    experiment_name = config["mlflow"]["experiment_name"]

    mlflow.set_tracking_uri(tracking_uri)

    mlflow.set_experiment(experiment_name)

    return experiment_name