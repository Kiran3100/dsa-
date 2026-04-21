from pyspark.sql import DataFrame

from src.processors.base.feature_base_stage import FeatureBaseStage
from src.pipeline.feature_registry import FeatureRegistry


@FeatureRegistry.register("silver_reader_stage")
class SilverReaderStage(FeatureBaseStage):

    def process(self, df: DataFrame = None) -> DataFrame:

        io_config = self.context.get_config().get("io", {})
        input_path = io_config.get("input_path")
        input_format = io_config.get("input_format", "delta")

        if not input_path:
            raise ValueError(
                "[SilverReader] io.input_path is not set in pricing_job.yaml"
            )

        self.log_info(
            f"[SilverReader] 📥 Reading primary source [{input_format}] from: {input_path}"
        )

        # ✅ SAFE READ WITH ERROR VISIBILITY
        try:
            df = self._read_source(input_path, input_format)
        except Exception as e:
            self.log_error(
                f"[SilverReader] ❌ FAILED to read primary source: {input_path} | Error: {e}"
            )
            raise

        # ✅ HARD VALIDATION (CRITICAL)
        if df is None:
            raise ValueError(
                "[SilverReader] ❌ DataFrame is None after read — check path/config"
            )

        # ✅ LIGHT ACTION (NOT FULL SCAN)
        try:
            sample_count = df.limit(1).count()
        except Exception as e:
            raise ValueError(
                f"[SilverReader] ❌ Spark failed to read data (Delta issue likely): {e}"
            )

        if sample_count == 0:
            raise ValueError(
                f"[SilverReader] ❌ DataFrame is EMPTY: {input_path}"
            )

        self.log_info(
            f"[SilverReader] ✅ Primary source loaded | cols: {len(df.columns)}"
        )

        # ─────────────────────────────────────────
        # JOIN SOURCES
        # ─────────────────────────────────────────
        join_sources = io_config.get("join_sources", {})

        for source_name, source_config in join_sources.items():
            path = source_config.get("path")
            fmt = source_config.get("format", "delta")
            join_key = source_config.get("join_key", "sku_id")
            join_type = source_config.get("join_type", "left")

            if not path:
                self.log_warning(
                    f"[SilverReader] join_source [{source_name}] missing path — skipping"
                )
                continue

            self.log_info(
                f"[SilverReader] 🔗 Joining [{source_name}] | path: {path}"
            )

            try:
                join_df = self._read_source(path, fmt)

                if join_df is None:
                    self.log_warning(
                        f"[SilverReader] join_df None for {source_name} — skipping"
                    )
                    continue

                # Drop duplicate columns
                dup_cols = [
                    c for c in join_df.columns
                    if c in df.columns and c != join_key
                ]

                for col in dup_cols:
                    join_df = join_df.drop(col)

                df = df.join(join_df, on=join_key, how=join_type)

                self.log_info(
                    f"[SilverReader] ✅ Joined [{source_name}] | cols: {len(df.columns)}"
                )

            except Exception as e:
                self.log_warning(
                    f"[SilverReader] ❌ Failed join [{source_name}]: {e}"
                )

        # ─────────────────────────────────────────
        # CACHE
        # ─────────────────────────────────────────
        df = df.cache()

        self.log_info(
            f"[SilverReader] ✅ Final DataFrame ready | cols: {len(df.columns)}"
        )

        df.printSchema()

        return df

    # ─────────────────────────────────────────
    # READ HELPER
    # ─────────────────────────────────────────
    def _read_source(self, path: str, fmt: str) -> DataFrame:

        fmt = (fmt or "delta").lower().strip()

        if fmt == "delta":
            return (
                self.context.spark.read
                .format("delta")
                .load(path)
            )

        elif fmt == "parquet":
            return self.context.spark.read.parquet(path)

        elif fmt == "csv":
            return (
                self.context.spark.read
                .option("header", "true")
                .option("inferSchema", "true")
                .csv(path)
            )

        elif fmt == "json":
            return (
                self.context.spark.read
                .option("multiLine", "false")
                .json(path)
            )

        else:
            raise ValueError(
                f"[SilverReader] Unsupported format: {fmt}"
            )