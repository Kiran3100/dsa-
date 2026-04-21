# src/processors/common/silver/merge/multi_table_reader_stage.py
from pyspark.sql import DataFrame

from src.processors.base.base_stage import BaseStage
from src.pipeline.stage_registry import StageRegistry


@StageRegistry.register("multi_table_reader")
class MultiTableReaderStage(BaseStage):
    """
    Reads multiple Silver Clean Delta tables and stores each as a
    named DataFrame in the runtime context (context.set_temp_df).

    Why context storage instead of returning a dict:
        The pipeline executor passes a single DataFrame between stages.
        Storing tables in context avoids changing the executor — each
        stage still returns a DataFrame, state is shared via context.

    Config (stage_params in job YAML):
    -----------------------------------
    stage_params:
      multi_table_reader:
        tables:
          orders:     s3a://silver/orders_clean
          ga4:        s3a://silver/ga4_clean
          inventory:  s3a://silver/inventory_clean
          competitor: s3a://silver/competitor_clean
          price:      s3a://silver/price_clean
          sku:        s3a://silver/sku_clean

    Returns: orders DataFrame as pipeline seed (executor needs something
             to pass forward, we return the first required table).
    """

    def execute(self, df: DataFrame = None) -> DataFrame:

        self.logger.info("========== MULTI TABLE READER STAGE STARTED ==========")

        params = (
            self.context.config
                .get("stage_params", {})
                .get("multi_table_reader", self.params)
        )

        tables: dict = params.get("tables", {})

        if not tables:
            raise ValueError(
                "MultiTableReaderStage: no tables configured. "
                "Add stage_params.multi_table_reader.tables in job YAML."
            )

        self.logger.info(f"Tables to load: {list(tables.keys())}")

        spark      = self.context.spark
        seed_df    = None
        seed_name  = None

        for name, path in tables.items():

            # ── Resolve path via connection if needed ──────────────
            resolved_path = self._resolve_path(path)

            self.logger.info(f"Loading '{name}' from: {resolved_path}")

            try:
                table_df = spark.read.format("delta").load(resolved_path)
            except Exception as e:
                raise RuntimeError(
                    f"MultiTableReaderStage: failed to load table "
                    f"'{name}' from '{resolved_path}': {e}"
                )

            row_count = table_df.count()
            col_count = len(table_df.columns)

            self.logger.info(
                f"  '{name}' → {row_count:,} rows | "
                f"{col_count} cols | "
                f"schema: {table_df.schema.simpleString()}"
            )

            # ── Store in context for downstream stages ─────────────
            self.context.set_temp_df(name, table_df)

            # ── Use first table as pipeline seed ───────────────────
            if seed_df is None:
                seed_df   = table_df
                seed_name = name

        self.logger.info(
            f"Loaded {len(tables)} table(s) into context. "
            f"Seed DataFrame: '{seed_name}'"
        )
        self.logger.info("========== MULTI TABLE READER STAGE COMPLETED ==========")

        return seed_df

    def _resolve_path(self, path: str) -> str:
        """
        If path is already a full URI (s3a://, s3://, abfss://) return as-is.
        Otherwise try to resolve via the silver_data_s3 connection.
        """
        if "://" in path:
            return path

        # Relative path — resolve via connection
        conn_name = (
            self.context.config
                .get("source", {})
                .get("connection", "silver_data_s3")
        )

        try:
            conn = self.context.get_connection(conn_name)
            if hasattr(conn, "resolve_path"):
                return conn.resolve_path(path)
            elif hasattr(conn, "base_path") and conn.base_path:
                return f"{conn.base_path.rstrip('/')}/{path.lstrip('/')}"
        except Exception:
            pass

        return path