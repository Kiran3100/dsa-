from pyspark.sql import DataFrame
from pyspark.sql.functions import col
from functools import reduce

from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry


@StageRegistry.register("null_handler_stage")
class NullHandlerStage(BaseStage):

    def execute(self, df: DataFrame) -> DataFrame:

        self.logger.info("========== NULL HANDLER STAGE STARTED ==========")

        if df is None:
            self.logger.error("Received None DataFrame. Skipping stage.")
            return None

        # Log schema and columns
        self.logger.info(f"Incoming DataFrame columns: {df.columns}")
        self.logger.info(f"Incoming DataFrame schema: {df.schema.simpleString()}")

        required_columns = self.params.get("required_columns", [])
        fill_columns = self.params.get("fill_columns", {})
        bad_records_path = self.params.get("bad_records_path")

        self.logger.info(f"Stage parameters: {self.params}")
        self.logger.info(f"Required columns: {required_columns}")
        self.logger.info(f"Fill columns: {fill_columns}")
        self.logger.info(f"Bad records path: {bad_records_path}")

        initial_count = df.count()
        self.logger.info(f"Initial row count: {initial_count}")

        # Fill optional columns
        if fill_columns:
            self.logger.info("Filling NULL values for optional columns")
            df = df.fillna(fill_columns)

        # If no required columns configured
        if not required_columns:
            self.logger.warning(
                "No required columns configured. Returning original DataFrame."
            )
            return df

        # Build NULL condition
        self.logger.info("Building NULL validation condition")

        null_condition = reduce(
            lambda acc, c: acc | col(c).isNull(),
            required_columns[1:],
            col(required_columns[0]).isNull(),
        )

        # Separate invalid records
        invalid_df = df.filter(null_condition)

        # Valid records
        valid_df = df.filter(~null_condition)

        invalid_count = invalid_df.count()
        valid_count = valid_df.count()

        self.logger.warning(f"Invalid record count: {invalid_count}")
        self.logger.info(f"Valid record count: {valid_count}")

        if invalid_count > 0:

            self.logger.warning("Sample invalid records:")
            invalid_df.show(5, truncate=False)

            if bad_records_path:
                try:
                    # ── Use bad_records_connection if specified ────────────────
                    bad_conn_name = self.params.get(
                        "bad_records_connection",
                        self.context.config.get("target", {}).get("connection")
                    )

                    if bad_conn_name:
                        bad_conn = self.context.runtime_context.connections[bad_conn_name]

                        # ✅ resolve_path() handles s3a:// prefix
                        if hasattr(bad_conn, "resolve_path"):
                            final_bad_records_path = bad_conn.resolve_path(bad_records_path)
                        elif hasattr(bad_conn, "base_path") and bad_conn.base_path:
                            final_bad_records_path = f"{bad_conn.base_path.rstrip('/')}/{bad_records_path.lstrip('/')}"
                        else:
                            final_bad_records_path = bad_records_path
                    else:
                        final_bad_records_path = bad_records_path

                    self.logger.warning(f"Writing bad records to: {final_bad_records_path}")
                    invalid_df.write.mode("append").format("delta").save(final_bad_records_path)
                    self.logger.info("Bad records successfully written as Delta table.")


                except Exception as e:
                    self.logger.error(f"Failed to write bad records: {e}")

        else:
            self.logger.info("No invalid records detected.")

        self.logger.info("========== NULL HANDLER STAGE COMPLETED ==========")

        return valid_df
