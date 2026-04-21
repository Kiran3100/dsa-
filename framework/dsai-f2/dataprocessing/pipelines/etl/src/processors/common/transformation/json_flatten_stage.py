from pyspark.sql import DataFrame
from pyspark.sql.functions import from_json, col
from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry

@StageRegistry.register("json_flatten")
class JsonFlattenStage(BaseStage):
    def execute(self, df: DataFrame) -> DataFrame:
        if df is None: return None
        
        # Example: {"json_col": "raw_payload", "schema": "id INT, status STRING"}
        json_column = self.params.get("json_column")
        schema = self.params.get("schema")
        
        if not json_column or not schema:
            self.logger.error("json_column and schema are mandatory for JsonFlattenStage")
            return df

        self.logger.info(f"🕸️ Flattening JSON column: {json_column}")
        
        # Parse the JSON string into a Struct and then select all subfields
        df = df.withColumn("temp_struct", from_json(col(json_column), schema))
        return df.select("*", "temp_struct.*").drop("temp_struct", json_column)