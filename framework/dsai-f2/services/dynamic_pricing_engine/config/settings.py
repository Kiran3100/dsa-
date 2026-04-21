import os
import yaml
from pydantic_settings import BaseSettings
from threading import Lock


_config_lock = Lock()
_runtime_config = None


class Settings(BaseSettings):
    ENVIRONMENT: str = "dev"

    class Config:
        env_file = ".env"
        extra = "ignore"


def load_yaml_config(env: str):
    base_path = os.path.join("config", "config.yaml")

    with open(base_path, "r") as f:
        return yaml.safe_load(f)


def get_settings():
    global _runtime_config

    with _config_lock:
        if _runtime_config is None:
            settings = Settings()
            _runtime_config = load_yaml_config(settings.ENVIRONMENT)

        return _runtime_config


def reload_settings():
    global _runtime_config

    with _config_lock:
        settings = Settings()
        _runtime_config = load_yaml_config(settings.ENVIRONMENT)

        return _runtime_config