"""
golden_writer_stage.py — Stage 24 of the Feature Pipeline
----------------------------------------------------------
WHAT IT DOES:
  Writes the final Gold feature DataFrame to Apache Ozone
  (or any Delta-compatible path) and returns the df unchanged
  so the redis_online_sink (Stage 25) can still consume it.

WHAT CHANGED vs the local version:
  OLD: Writes to D:/DSAI_Fusion_Dummy_Gold/Gold_Storage/pricing
  NEW: Writes to s3a://gold/features/pricing  (Ozone S3A)

  The write logic is IDENTICAL — Delta format, overwrite mode.
  Only the output_path changes. Spark's S3AFileSystem handles
  writing to Ozone transparently — same .write.format("delta")
  call, just with an s3a:// URI.

WHY THE CHECKPOINT:
  The price_simulator stage builds the df via NDJSON → Spark read.
  This creates a long Spark DAG (lineage chain). Before writing
  to Delta (especially on remote S3A), checkpointing breaks that
  lineage chain. This prevents:
    - DAG execution plan too large (Spark driver OOM)
    - Re-execution of expensive stages if write partially fails
  After checkpoint, Spark treats the df as a fresh materialized
  table — clean and fast to write.

DOUBLE-WRITE PREVENTION:
  feature_launcher._pipeline_has_golden_writer() detects this
  stage in the YAML and skips its own final write. Only ONE
  write happens — here in this stage.

MODES:
  overwrite  → full table replace (default, used for daily runs)
  append     → adds new rows (incremental)
  merge      → Delta MERGE upsert on entity_id (for live updates)
"""

import os
import tempfile

from pyspark.sql import DataFrame

from src.processors.base.feature_base_stage import FeatureBaseStage
from src.pipeline.feature_registry import FeatureRegistry


@FeatureRegistry.register("golden_writer_stage")
class GoldenWriterStage(FeatureBaseStage):
    """
    Writes the final Gold feature DataFrame to Delta Lake.

    Reads output path from:
      pricing_job.yaml → io.output_path

    Stage params (from pricing_feature_pipeline.yaml):
      mode             : overwrite | append | merge
      overwrite_schema : true (allows schema evolution)
      optimize_write   : true (Delta write optimization)
      partition_by     : list of partition columns (empty = no partition)
    """

    def process(self, df: DataFrame) -> DataFrame:
        """
        Checkpoints df → writes to Gold Delta → returns df unchanged.
        """
        io_config = self.context.get_config().get("io", {})

        # ── Resolve output path ─────────────────────────────────────────────
        # Priority: stage params > io.output_path from job YAML
        output_path = (
            self.get_param("output_path")
            or io_config.get("output_path")
        )

        if not output_path:
            raise ValueError(
                "[GoldenWriterStage] No output_path found. "
                "Set io.output_path in pricing_job.yaml "
                "e.g. s3a://gold/features/pricing"
            )

        mode             = self.get_param("mode")             or "overwrite"
        overwrite_schema = self.get_param("overwrite_schema") or True
        optimize_write   = self.get_param("optimize_write")   or True
        partition_by     = self.get_param("partition_by")     or []

        # ── Checkpoint to break DAG lineage ────────────────────────────────
        # Especially important when output_path is S3A — a long DAG
        # with remote I/O can cause Spark driver memory issues.
        checkpoint_dir = tempfile.mkdtemp(prefix="spark_checkpoints_")
        self.context.spark.sparkContext.setCheckpointDir(checkpoint_dir)
        self.log_info(
            f"[GoldenWriterStage] Checkpoint dir set: {checkpoint_dir}"
        )

        self.log_info(
            "[GoldenWriterStage] Checkpointing df to break DAG lineage ..."
        )
        df = df.checkpoint()
        self.log_info("[GoldenWriterStage] Checkpoint complete — DAG cleared")

        # ── Log what we are writing ─────────────────────────────────────────
        row_count = df.count()
        self.log_info(
            f"[GoldenWriterStage] Writing Gold Delta table\n"
            f"  path      : {output_path}\n"
            f"  mode      : {mode}\n"
            f"  rows      : {row_count}\n"
            f"  cols      : {len(df.columns)}\n"
            f"  columns   : {df.columns}\n"
            f"  partition : {partition_by if partition_by else 'none'}"
        )

        # ── Write to Delta Lake (S3A or local) ─────────────────────────────
        try:
            writer = (
                df.write
                .format("delta")
                .mode(mode)
                .option("overwriteSchema", str(overwrite_schema).lower())
                .option("optimizeWrite",   str(optimize_write).lower())
            )

            if partition_by:
                writer = writer.partitionBy(*partition_by)

            writer.save(output_path)

            self.log_info(
                f"[GoldenWriterStage] Gold write complete → "
                f"{output_path} | rows: {row_count} | cols: {len(df.columns)}"
            )

        except Exception as e:
            self.log_error(
                f"[GoldenWriterStage] Write failed to {output_path}: {e}"
            )
            raise

        # ── Cleanup local checkpoint dir ────────────────────────────────────
        # Note: only clean up if checkpoint is local.
        # If checkpoint_dir is also on S3A, skip cleanup.
        try:
            if checkpoint_dir.startswith("/tmp") or checkpoint_dir.startswith("C:"):
                import shutil
                shutil.rmtree(checkpoint_dir, ignore_errors=True)
        except Exception:
            pass  # Non-fatal — temp dir cleanup best effort

        # Return df UNCHANGED so redis_online_sink can consume it
        return df