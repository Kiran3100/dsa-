from app.core.config_loader import load_yaml


class AppConfig:
    _instance = None

    def __init__(self):
        self.llm = load_yaml("configs/llm.yaml")["llm"]
        self.vector_store = load_yaml("configs/vector_store.yaml")["vector_store"]


    @classmethod
    def get(cls):
        if cls._instance is None:
            cls._instance = AppConfig()
        return cls._instance
