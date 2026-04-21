from pyspark.sql import DataFrame
from pyspark.sql.functions import col
from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry


@StageRegistry.register("null_handler")
class NullHandlerStage(BaseStage):

    """
    Handles NULL values by separating valid and invalid records.

    Valid records → passed to next stage (Silver clean data)
    Invalid records → written to bad records location

    This prevents permanent data loss and allows auditing.
    """

    def execute(self, df: DataFrame) -> DataFrame:
        if df is None:
            return None

        subset = self.params.get("subset", df.columns)
        bad_records_path = self.params.get("bad_records_path", "silver/orders_bad_records")

        # Build null condition
        null_condition = col(subset[0]).isNull()
        for c in subset[1:]:
            null_condition = null_condition | col(c).isNull()

        # Invalid records (contain NULL)
        invalid_df = df.filter(null_condition)

        # Valid records
        valid_df = df.dropna(subset=subset)

        invalid_count = invalid_df.count()
        valid_count = valid_df.count()

        if invalid_count > 0:
            self.logger.warning(
                f"⚠️ Found {invalid_count} records with NULL values. Writing to bad records path."
            )
            invalid_df.show(5, truncate=False)

            # Write bad records for audit
            invalid_df.write.mode("append").parquet(bad_records_path)

            self.logger.info(f"Bad records written to: {bad_records_path}")

        else:
            self.logger.info("✅ No NULL records found.")

        self.logger.info(
            f"Null handling complete. Valid records: {valid_count}, Invalid records: {invalid_count}"
        )

        return valid_df