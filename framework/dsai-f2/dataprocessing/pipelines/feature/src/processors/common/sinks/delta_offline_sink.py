"""
Delta Offline Sink — Task 49 (Storage & Serving)
=================================================

Writes processed feature DataFrame to Delta Lake Gold layer.
Supports: overwrite, append modes.

FIXES APPLIED:
  1. get_param() uses "or" fallback pattern (consistent with all other processors)
     — get_param("mode", "overwrite") may fail if base class doesn't accept default arg
  2. Added .option("overwriteSchema", "true") for overwrite mode
     — Delta Lake requires this flag when overwriting with a different/same schema
  3. Added .option("mergeSchema", "true") for append mode
     — Handles schema evolution between pipeline runs
  4. Removed unused Logger import

YAML config example:
    - name: delta_offline_sink
      type: delta_offline_sink

delta_offline_sink:
  output_path: "D:/DSAI_Fusion_Dummy_Gold/Gold_Storage/pricing"
  mode: "overwrite"
  partition_by: []
  entity_id: "sku_id"
"""

from pyspark.sql import DataFrame

from src.processors.base.feature_base_stage import FeatureBaseStage
from src.pipeline.feature_registry import FeatureRegistry


# ── Hardcoded defaults ────────────────────────────────────────────────────────
_DEFAULT_OUTPUT_PATH = "D:/DSAI_Fusion_Dummy_Gold/Gold_Storage/pricing"
_DEFAULT_MODE        = "overwrite"
_DEFAULT_ENTITY_ID   = "sku_id"


@FeatureRegistry.register("delta_offline_sink")
class DeltaOfflineSink(FeatureBaseStage):
    """
    Writes feature DataFrame to Delta Lake Gold layer.

    YAML params (all optional — hardcoded defaults apply):
      output_path  : Delta write path       (default: Gold_Storage/pricing)
      mode         : write mode             (default: overwrite)
      partition_by : list of partition cols (default: [])
      entity_id    : entity key column      (default: sku_id)
    """

    def process(self, df: DataFrame) -> DataFrame:

        # ── Params with "or" fallback (consistent pattern) ────────────────────
        io_config   = self.context.get_config().get("io", {})
        output_path = self.get_param("output_path") or io_config.get("output_path") or _DEFAULT_OUTPUT_PATH
        mode        = self.get_param("mode")        or _DEFAULT_MODE
        entity_id   = self.get_param("entity_id")   or io_config.get("entity_id") or _DEFAULT_ENTITY_ID
        partition_by = self.get_param("partition_by") or []

        # Normalize mode to lowercase
        mode = mode.lower().strip()

        if not output_path:
            self.log_error("DeltaOfflineSink: 'output_path' not configured — skipping.")
            return df

        self.log_info(
            f"DeltaOfflineSink: writing to Delta Lake ..."
        )
        self.log_info(f"  path         : {output_path}")
        self.log_info(f"  mode         : {mode}")
        self.log_info(f"  partition_by : {partition_by if partition_by else 'none'}")
        self.log_info(f"  entity_id    : {entity_id}")

        try:
            row_count = df.count()

            # ── Build Delta writer ─────────────────────────────────────────────
            writer = (
                df.write
                .format("delta")
                .mode(mode)
            )

            # overwrite mode: must explicitly allow schema overwrite in Delta Lake
            if mode == "overwrite":
                writer = writer.option("overwriteSchema", "true")

            # append mode: allow schema evolution (new columns between runs)
            if mode == "append":
                writer = writer.option("mergeSchema", "true")

            # Optional partitioning
            if partition_by:
                writer = writer.partitionBy(*partition_by)

            writer.save(output_path)

            self.log_info(
                f"DeltaOfflineSink ✅ Done | "
                f"rows: {row_count} | cols: {len(df.columns)} | "
                f"path: {output_path}"
            )

        except Exception as e:
            self.log_error(f"DeltaOfflineSink failed: {str(e)}")
            raise

        return df