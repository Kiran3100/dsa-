import pickle
import os
from src.utils.logger import Logger

class ModelUtils:
    @staticmethod
    def save_pickle(model, path):
        """Standard Python model serialization"""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as f:
            pickle.dump(model, f)
        Logger.info(f"Model saved as Pickle at: {path}")

    @staticmethod
    def load_pickle(path):
        with open(path, 'rb') as f:
            return pickle.load(f)

    @staticmethod
    def convert_to_onnx(model, path):
        """Future support for ONNX (Cross-platform serving)"""
        Logger.info("ONNX conversion logic to be implemented based on model type.")