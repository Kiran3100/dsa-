from delta.tables import DeltaTable
from src.utils.logger import Logger
from src.utils.exceptions import TransformationError

class DeltaUtils:
    """
    Utility for Delta Lake operations like Upserts (Merge).
    """

    @staticmethod
    def upsert_to_delta(spark, df, target_path, merge_condition):
        """
        Performs a MERGE operation into a Delta Table.
        Used by the delta_offline_sink.py.
        """
        try:
            Logger.info(f"Performing Delta Merge at: {target_path}")
            
            # If table doesn't exist, just write it
            if not DeltaTable.isDeltaTable(spark, target_path):
                Logger.warning("Target table not found. Performing initial write.")
                df.write.format("delta").mode("overwrite").save(target_path)
                return

            # Perform Merge
            target_table = DeltaTable.forPath(spark, target_path)
            target_table.alias("target").merge(
                df.alias("updates"),
                merge_condition
            ).whenMatchedUpdateAll().whenNotMatchedInsertAll().execute()
            
            Logger.info("Delta Merge completed successfully.")

        except Exception as e:
            Logger.error(f"Delta Merge failed: {str(e)}")
            raise TransformationError(f"Delta Operation Error: {e}")