from typing import Dict, Optional, Any
import logging
from pyspark.sql import DataFrame
import pyspark.sql.functions as F
from pyspark.sql.utils import AnalysisException

logger = logging.getLogger(__name__)

class BronzeDeltaWriter:
    """
    Specialized Writer for Bronze Layer (Raw Ingestion).
    
    Principles:
    1. Immutable (Append-Only)
    2. Raw Data Preservation (No transformations)
    3. Metadata Enrichment (arrival_timestamp)
    4. Delta Lake Format
    5. Path-Based Storage
    """
    
    def __init__(self, target_path: Optional[str] = None):
        """
        Initialize the writer.
        
        Args:
            target_path: Default storage path (can be overridden in write)
        """
        self.default_path = target_path

    def write(self, df: DataFrame, 
              metadata: Optional[Dict[str, Any]] = None,
              path: Optional[str] = None,
              mode: str = "append") -> None:
        """
        Write data to Bronze Layer.
        
        Args:
            df: The raw DataFrame.
            metadata: Optional metadata to append (data_source, batch_id, etc.)
            path: Target storage path (overrides default).
            mode: Write mode. Defaults to 'append' (Bronze Standard). 
                  'overwrite' allowed only if explicitly requested.
        """
        target_path = path or self.default_path
        if not target_path:
            raise ValueError("Target path must be specified for BronzeDeltaWriter")

        logger.info(f"Preparing to write to Bronze Layer at: {target_path}")
        
        # 1. Enforce Immutability / Append-Only Default
        if mode != "append":
             logger.warning(f"Starting Bronze Write with mode='{mode}'. Bronze calls explicitly creating overwrite are allowed but discouraged.")
        
        # 2. Add Mandatory Metadata
        # Use simple column addition. No business logic.
        logger.debug("Adding mandatory metadata: arrival_timestamp")
        enriched_df = df.withColumn("arrival_timestamp", F.current_timestamp())
        
        # 3. Add Optional Metadata
        if metadata:
            for key, value in metadata.items():
                logger.debug(f"Adding metadata column: {key}={value}")
                enriched_df = enriched_df.withColumn(key, F.lit(value))
        
        # 4. Write to Delta
        try:
            logger.info(f"Writing to Delta path: {target_path}")
            
            (enriched_df.write
                .format("delta")
                .mode(mode)
                .option("mergeSchema", "true") # Allow schema evolution for Bronze (new columns)
                .save(target_path))
                
            logger.info("✅ Bronze Write Successful")
            
        except AnalysisException as e:
            logger.error(f"❌ Spark Analysis Exception during write: {e}")
            raise e
        except Exception as e:
            logger.error(f"❌ unexpected error during Bronze write: {e}")
            raise e
