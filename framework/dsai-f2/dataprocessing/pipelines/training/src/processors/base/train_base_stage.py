from abc import ABC, abstractmethod
import pandas as pd
from src.utils.logger import Logger

try:
    from pyspark.sql import DataFrame as SparkDF
except ImportError:
    SparkDF = None

class TrainBaseStage(ABC):
    """
    Base class for all Training Processors (Trainers, Evaluators, Tuners).
    Supports both Spark for distributed data and Pandas for local training.
    """
    def __init__(self, name, params, context=None):
        self.name = name
        self.params = params
        self.context = context
        self.artifacts = {} # To store model objects, scalars, etc.

    def execute(self, data):
        """
        The Engine Switch: Routes data to the correct processing logic.
        """
        if SparkDF and isinstance(data, SparkDF):
            Logger.info(f"[{self.name}] Running in Spark/Distributed Mode")
            return self.train_spark(data)
        
        elif isinstance(data, pd.DataFrame):
            Logger.info(f"[{self.name}] Running in Pandas/Local Mode")
            return self.train_pandas(data)
        
        else:
            raise TypeError(f"Unsupported data type for stage {self.name}: {type(data)}")

    @abstractmethod
    def train_spark(self, df):
        """Implementation for Spark DataFrames (Distributed Training)"""
        pass

    @abstractmethod
    def train_pandas(self, df):
        """Implementation for Pandas DataFrames (Local/Sklearn Training)"""
        pass