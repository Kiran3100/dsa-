"""
Feature Pipeline Base Stage.
All feature processors must inherit this class.
"""

from abc import ABC, abstractmethod
from pyspark.sql import DataFrame
from src.utils.logger import Logger


class FeatureBaseStage(ABC):

    def __init__(self, context, params: dict = None):
        self.context = context
        self.params = params or {}

        # 🔥 SAFE SPARK FETCH
        self.spark = context.get_spark()
        if self.spark is None:
            raise ValueError(
                f"[{self.__class__.__name__}] ❌ SparkSession is not initialized in context"
            )

        self.logger = Logger

    # -------------------------------------------------------
    # ABSTRACT METHOD
    # -------------------------------------------------------
    @abstractmethod
    def process(self, df: DataFrame) -> DataFrame:
        """
        Each stage must implement this.

        Rules:
        - Must return a DataFrame (unless intentionally skipped)
        - Should NOT return None unless explicitly handled by executor
        """
        pass

    # -------------------------------------------------------
    # PARAM HELPER
    # -------------------------------------------------------
    def get_param(self, key: str, default=None):
        return self.params.get(key, default)

    # -------------------------------------------------------
    # LOGGING HELPERS
    # -------------------------------------------------------
    def log_info(self, msg: str):
        self.logger.info(f"[{self.__class__.__name__}] {msg}")

    def log_warning(self, msg: str):
        self.logger.warning(f"[{self.__class__.__name__}] {msg}")

    def log_error(self, msg: str):
        self.logger.error(f"[{self.__class__.__name__}] {msg}")

    # -------------------------------------------------------
    # DEBUG UTILITIES (🔥 VERY USEFUL)
    # -------------------------------------------------------
    def log_df_info(self, df: DataFrame, label: str = "DataFrame"):
        """
        Logs basic DataFrame info WITHOUT triggering full scan.
        """
        if df is None:
            self.log_warning(f"{label} is None")
            return

        try:
            cols = df.columns
            self.log_info(
                f"{label} | cols: {len(cols)} | sample cols: {cols[:10]}"
            )
        except Exception as e:
            self.log_warning(f"Could not log df info: {e}")

    def validate_df(self, df: DataFrame, stage_name: str = ""):
        """
        Ensures DataFrame is valid before returning.
        """
        if df is None:
            raise ValueError(
                f"[{self.__class__.__name__}] ❌ Stage returned None DataFrame"
            )
        return df