from pyspark.sql import DataFrame
from pyspark.sql.functions import split, col
from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry

@StageRegistry.register("text_parser")
class TextParserStage(BaseStage):
    """
    Parses raw text into structured format using regex or rules.
    """
    def execute(self, df: DataFrame) -> DataFrame:
        if df is None: return None
        
        source_col = self.params.get("source_column", "extracted_text")
        delimiter = self.params.get("delimiter", "\n")
        
        self.logger.info(f"✂️ Parsing text from {source_col}")
        
        # Example: Splitting text into an array of lines
        return df.withColumn("parsed_lines", split(col(source_col), delimiter))