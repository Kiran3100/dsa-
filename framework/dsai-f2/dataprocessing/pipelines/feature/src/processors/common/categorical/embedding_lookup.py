"""
Embedding Lookup — Task 3

Joins pre-trained entity embeddings (Word2Vec / Entity2Vec)
to the main DataFrame using an entity ID column as the join key.

Used for high-cardinality IDs like sku_id, product_id, user_id
where frequency encoding loses semantic meaning.

Supports loading from: Delta, Parquet, CSV

YAML config example:
    - name: "sku_embedding_lookup"
      type: "embedding_lookup"
      params:
        id_column: "sku_id"
        embedding_source_path: "D:/embeddings/sku_embeddings"
        embedding_format: "delta"
        drop_on_missing: false
"""

from pyspark.sql import DataFrame

from src.processors.base.feature_base_stage import FeatureBaseStage
from src.pipeline.feature_registry import FeatureRegistry


@FeatureRegistry.register("embedding_lookup")
class EmbeddingLookup(FeatureBaseStage):
    """
    Left-joins pre-trained embeddings to main DataFrame.
    If embedding source is not found, logs warning and skips gracefully.
    """

    def process(self, df: DataFrame) -> DataFrame:

        id_column       = self.get_param("id_column", "sku_id")
        embedding_path  = self.get_param("embedding_source_path")
        embedding_format = self.get_param("embedding_format", "delta")
        drop_on_missing  = self.get_param("drop_on_missing", False)

        if not embedding_path:
            self.log_warning(
                "EmbeddingLookup: 'embedding_source_path' not set — skipping."
            )
            return df

        if id_column not in df.columns:
            self.log_warning(
                f"EmbeddingLookup: id column '{id_column}' not in df — skipping."
            )
            return df

        self.log_info(
            f"Loading embeddings from [{embedding_format}]: {embedding_path}"
        )

        try:
            # Load embedding table
            if embedding_format == "csv":
                emb_df = (
                    self.spark.read
                    .option("header", "true")
                    .option("inferSchema", "true")
                    .csv(embedding_path)
                )
            elif embedding_format == "parquet":
                emb_df = self.spark.read.parquet(embedding_path)
            else:
                emb_df = self.spark.read.format("delta").load(embedding_path)

            emb_rows  = emb_df.count()
            emb_cols  = len(emb_df.columns)

            self.log_info(
                f"Embedding table loaded: {emb_rows} rows | "
                f"{emb_cols} cols | join key: '{id_column}'"
            )

            # Drop duplicate columns from embedding table
            # except the join key
            base_cols = set(df.columns)
            emb_only  = set(emb_df.columns)
            duplicates = (base_cols & emb_only) - {id_column}

            if duplicates:
                self.log_info(
                    f"Dropping duplicate cols from embeddings: {duplicates}"
                )
                for col in duplicates:
                    emb_df = emb_df.drop(col)

            # Left join — keep all rows even if no embedding found
            df = df.join(emb_df, on=id_column, how="left")

            self.log_info(
                f"✅ Embeddings joined. "
                f"New embedding columns: "
                f"{[c for c in emb_df.columns if c != id_column]}"
            )
            return df

        except Exception as e:
            if drop_on_missing:
                self.log_error(
                    f"EmbeddingLookup failed and drop_on_missing=True: {str(e)}"
                )
                raise
            else:
                self.log_warning(
                    f"EmbeddingLookup failed — skipping gracefully: {str(e)}"
                )
                return df