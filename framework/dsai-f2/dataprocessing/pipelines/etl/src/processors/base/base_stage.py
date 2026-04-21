"""
Standard Base Class for all Pipeline Processors.
"""
from abc import ABC, abstractmethod
from pyspark.sql import DataFrame
from ...bootstrap.runtime_context import RuntimeContext
from ...utils.logger import get_logger

class BaseStage(ABC):
    """
    Abstract base class that defines how a processor should look.
    Every new processor (Jdbc, Filter, Masking) MUST inherit this.
    """

    def __init__(self, stage_params: dict, runtime_context: RuntimeContext):
        """
        Constructor that gets called during StageFactory.create_stage()
        """
        self.params = stage_params
        self.context = runtime_context
        self.spark = runtime_context.spark
        self.logger = get_logger(self.__class__.__name__)

    @abstractmethod
    def execute(self, df: DataFrame = None) -> DataFrame:
        """
        The main logic of the processor goes here.
        df: Input dataframe from the previous stage.
        Returns: Transformed dataframe for the next stage.
        """
        pass