from pyspark.sql import DataFrame
from ...base.base_stage import BaseStage
from ....pipeline.stage_registry import StageRegistry

@StageRegistry.register("duplicate_removal")
class DuplicateRemovalStage(BaseStage):
    """
    Removes redundant or identical records from the dataset.

    This stage ensures data uniqueness. It can be configured to look for 
    duplicates across the entire row or only within a specific subset of 
    columns (e.g., Primary Keys).

    Configuration (YAML):
        subset (list, optional): List of column names to consider for identifying 
                                 duplicates. If omitted, the stage checks all columns.
                                 Example: ["transaction_id", "user_id"]
    """
    def execute(self, df: DataFrame) -> DataFrame:
        if df is None: return None
        
        initial_count = df.count()
        subset = self.params.get("subset")
        
        # Identify duplicates for logging
        from pyspark.sql.functions import count
        cols_to_group = subset if subset else df.columns
        duplicate_groups = df.groupBy(cols_to_group).agg(count("*").alias("dup_count")).filter("dup_count > 1")
        
        num_duplicate_groups = duplicate_groups.count()
        if num_duplicate_groups > 0:
            self.logger.warning(f"🚫 Found {num_duplicate_groups} sets of duplicate records. Showing sample of duplicates:")
            duplicate_groups.show(5, truncate=False)
        else:
            self.logger.info("🚫 No duplicates found.")
        
        if subset:
            self.logger.info(f"🚫 Removing duplicates based on subset: {subset}")
            clean_df = df.dropDuplicates(subset)
        else:
            self.logger.info("🚫 Removing exact row duplicates across all columns.")
            clean_df = df.dropDuplicates()
            
        final_count = clean_df.count()
        self.logger.info(f"🚫 Deduplication complete. Removed: {initial_count - final_count} records. Remaining: {final_count} records.")
        
        return clean_df