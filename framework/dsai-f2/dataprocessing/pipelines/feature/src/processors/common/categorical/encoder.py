"""
One-Hot Encoder — Task 3

Converts low-cardinality categorical columns into binary vectors.
Uses Spark MLlib StringIndexer → OneHotEncoder pipeline.

Reads low-cardinality columns from context.cardinality_routing
(set by CardinalityCheck) or falls back to YAML params.

YAML config example:
    - name: "categorical_encoder"
      type: "one_hot_encoder"
      params:
        columns: ["demand_bucket", "inventory_bucket", "competitor_bucket"]
        drop_original: true
"""

from pyspark.sql import DataFrame
from pyspark.ml.feature import StringIndexer, OneHotEncoder
from pyspark.ml import Pipeline

from src.processors.base.feature_base_stage import FeatureBaseStage
from src.pipeline.feature_registry import FeatureRegistry


@FeatureRegistry.register("one_hot_encoder")
class OneHotProcessor(FeatureBaseStage):
    """
    StringIndexer → OneHotEncoder for low-cardinality categorical columns.
    Output columns: {col}_ohe
    Intermediate indexed columns: {col}_idx (dropped after encoding)
    """

    def process(self, df: DataFrame) -> DataFrame:

        # Prefer cardinality routing, then YAML, then column routing
        cardinality = getattr(self.context, "cardinality_routing", {})
        columns     = (
            self.get_param("columns")
            or cardinality.get("low", [])
            or getattr(self.context, "column_routing", {}).get("categorical", [])
        )
        drop_original = self.get_param("drop_original", True)

        if not columns:
            self.log_warning("OneHotEncoder: no columns found — skipping.")
            return df

        existing = [c for c in columns if c in df.columns]

        if not existing:
            self.log_warning("OneHotEncoder: none of the columns exist — skipping.")
            return df

        self.log_info(
            f"One-Hot Encoding {len(existing)} columns: {existing}"
        )

        try:
            indexers = []
            encoders = []
            idx_cols  = []
            ohe_cols  = []

            for col in existing:
                idx_col = f"{col}_idx"
                ohe_col = f"{col}_ohe"
                idx_cols.append(idx_col)
                ohe_cols.append(ohe_col)

                indexers.append(
                    StringIndexer(
                        inputCol=col,
                        outputCol=idx_col,
                        handleInvalid="keep"  # unseen labels → extra index
                    )
                )
                encoders.append(
                    OneHotEncoder(
                        inputCol=idx_col,
                        outputCol=ohe_col,
                        handleInvalid="keep"
                    )
                )

            # Build and run pipeline
            pipeline = Pipeline(stages=indexers + encoders)
            model    = pipeline.fit(df)
            df       = model.transform(df)

            # Drop intermediate index columns
            for idx_col in idx_cols:
                df = df.drop(idx_col)

            # Optionally drop original string columns
            if drop_original:
                for col in existing:
                    df = df.drop(col)

            self.log_info(f"✅ OHE complete. New columns: {ohe_cols}")
            return df

        except Exception as e:
            self.log_error(f"OneHotEncoder failed: {str(e)}")
            raise