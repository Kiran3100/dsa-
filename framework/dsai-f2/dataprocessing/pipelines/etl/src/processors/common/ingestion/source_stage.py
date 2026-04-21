"""
source_stage.py
---------------
Generic SourceStage — reads from any configured data source by
dispatching to the appropriate reader based on source.type in job YAML.

Supported types: jdbc, s3a, rest, kafka, mongodb, sftp, delta

Stage registry key: "SourceStage"
"""

from __future__ import annotations

import logging
import os
from typing import Any, Dict, List, Optional

from pyspark.sql import DataFrame, SparkSession

from common.core.interfaces.job_context import JobContext
from src.bootstrap.runtime_context import RuntimeContext

logger = logging.getLogger(__name__)


class SourceStage:
    """
    Reads data from the configured source and returns a DataFrame.

    Config (from job YAML → source block):
        source:
          connection: orders_db       ← key in context.connections
          type: jdbc                  ← dispatches to the right reader
          jdbc:
            table: public.orders
            load_mode: incremental
            incremental_column: updated_at
            columns: [order_id, ...]
    """

    STAGE_NAME = "SourceStage"

    def __init__(self, context: RuntimeContext) -> None:
        self.context = context
        self._source_cfg: Dict[str, Any] = (
            context.job_context.runtime_config.get("source", {})
        )

    # ── Entry point ───────────────────────────────────────────────────────────

    def execute(self, df: Optional[DataFrame] = None) -> DataFrame:
        source_type = self._source_cfg.get("type")
        conn_name = self._source_cfg.get("connection")

        if not source_type:
            raise ValueError(
                "[SourceStage] 'source.type' is required in job YAML. "
                "Supported: jdbc, s3a, rest, kafka, mongodb, sftp, delta"
            )

        logger.info(
            f"[SourceStage] Reading from source type='{source_type}' "
            f"connection='{conn_name}'"
        )

        reader_map = {
            "jdbc": self._read_jdbc,
            "s3a": self._read_s3a,
            "rest": self._read_rest,
            "kafka": self._read_kafka,
            "mongodb": self._read_mongodb,
            "sftp": self._read_sftp,
            "delta": self._read_delta,
        }

        reader = reader_map.get(source_type)
        if not reader:
            raise ValueError(
                f"[SourceStage] Unsupported source type: '{source_type}'. "
                f"Supported: {list(reader_map.keys())}"
            )

        return reader(conn_name)

    # ── Readers ───────────────────────────────────────────────────────────────

    def _read_jdbc(self, conn_name: str) -> DataFrame:
        jdbc_cfg: Dict[str, Any] = self._source_cfg.get("jdbc", {})
        table = jdbc_cfg.get("table")
        load_mode = jdbc_cfg.get("load_mode", "full")
        incremental_col = jdbc_cfg.get("incremental_column")
        columns: List[str] = jdbc_cfg.get("columns", [])

        if not table:
            raise ValueError("[SourceStage][jdbc] 'source.jdbc.table' is required.")

        jdbc_options = self.context.get_connection(conn_name).get_connection()

        if load_mode == "incremental":
            last_watermark = self._get_watermark(conn_name, table)
            if not incremental_col:
                raise ValueError(
                    "[SourceStage][jdbc] 'incremental_column' required for incremental load."
                )
            query = (
                f"(SELECT * FROM {table} "
                f"WHERE {incremental_col} > '{last_watermark}') AS t"
            )
            options = {**jdbc_options, "dbtable": query, "fetchsize": "10000"}
            logger.info(
                f"[SourceStage][jdbc] Incremental load: {table} "
                f"where {incremental_col} > {last_watermark}"
            )
        else:
            options = {**jdbc_options, "dbtable": table, "fetchsize": "10000"}
            logger.info(f"[SourceStage][jdbc] Full load: {table}")

        df = self.context.spark.read.format("jdbc").options(**options).load()

        return df.select(*columns) if columns else df

    def _read_s3a(self, conn_name: str) -> DataFrame:
        s3a_cfg: Dict[str, Any] = self._source_cfg.get("s3a", {})
        path = s3a_cfg.get("path")
        fmt = s3a_cfg.get("format", "parquet")
        extra_options: Dict[str, str] = s3a_cfg.get("options", {})

        if not path:
            raise ValueError("[SourceStage][s3a] 'source.s3a.path' is required.")

        s3_opts = self.context.get_connection(conn_name).get_connection()

        # Apply S3A credentials to Spark hadoop configuration
        hadoop_conf = self.context.spark.sparkContext._jsc.hadoopConfiguration()
        hadoop_conf.set("fs.s3a.access.key", s3_opts["access_key"])
        hadoop_conf.set("fs.s3a.secret.key", s3_opts["secret_key"])
        if s3_opts.get("endpoint"):
            hadoop_conf.set("fs.s3a.endpoint", s3_opts["endpoint"])
        # Apply any extra fs.s3a.* keys
        for key, value in s3_opts.items():
            if key.startswith("fs.s3a."):
                hadoop_conf.set(key, value)

        bucket = s3_opts["bucket"]
        full_path = f"s3a://{bucket}/{path.lstrip('/')}"

        logger.info(f"[SourceStage][s3a] Reading {fmt} from {full_path}")

        reader = self.context.spark.read.format(fmt)
        if extra_options:
            reader = reader.options(**extra_options)

        return reader.load(full_path)

    def _read_rest(self, conn_name: str) -> DataFrame:
        """
        Fetch paginated REST API data and convert to Spark DataFrame.
        Supports cursor, offset, and page-based pagination.
        """
        import json
        rest_cfg: Dict[str, Any] = self._source_cfg.get("rest", {})
        endpoint = rest_cfg.get("endpoint", "")
        method = rest_cfg.get("method", "GET").upper()
        params: Dict[str, Any] = rest_cfg.get("params", {})
        pagination_cfg: Dict[str, Any] = rest_cfg.get("pagination", {})

        session = self.context.get_connection(conn_name).get_connection()
        base_url = self.context.get_connection(conn_name).base_url
        url = f"{base_url.rstrip('/')}/{endpoint.lstrip('/')}"

        all_records: List[Dict] = []
        pagination_type = pagination_cfg.get("type")  # cursor | offset | page | None
        page_size = int(pagination_cfg.get("page_size", 500))
        current_params = dict(params)

        logger.info(f"[SourceStage][rest] Fetching {method} {url}")

        page = 1
        offset = 0
        cursor = None

        while True:
            if pagination_type == "cursor" and cursor:
                current_params[pagination_cfg["cursor_field"]] = cursor
            elif pagination_type == "offset":
                current_params["limit"] = page_size
                current_params["offset"] = offset
            elif pagination_type == "page":
                current_params["page"] = page
                current_params["page_size"] = page_size

            response = session.request(method, url, params=current_params)
            response.raise_for_status()
            data = response.json()

            # Normalize: support {data: [...]} and bare [...] responses
            records = data if isinstance(data, list) else data.get("data", data.get("results", []))
            if not records:
                break

            all_records.extend(records)
            logger.debug(
                f"[SourceStage][rest] Fetched page {page} — {len(records)} records"
            )

            # Advance pagination
            if pagination_type == "cursor":
                cursor = data.get(pagination_cfg.get("cursor_field", "next_cursor"))
                if not cursor:
                    break
            elif pagination_type in ("offset", "page"):
                if len(records) < page_size:
                    break
                offset += page_size
                page += 1
            else:
                break  # no pagination — single request

        logger.info(f"[SourceStage][rest] Total records fetched: {len(all_records)}")

        if not all_records:
            return self.context.spark.createDataFrame([], schema=None)

        return self.context.spark.createDataFrame(all_records)

    def _read_kafka(self, conn_name: str) -> DataFrame:
        kafka_cfg: Dict[str, Any] = self._source_cfg.get("kafka", {})
        topics: List[str] = kafka_cfg.get("topics", [])

        if not topics:
            raise ValueError("[SourceStage][kafka] 'source.kafka.topics' is required.")

        kafka_options = self.context.get_connection(conn_name).get_connection()
        options = {**kafka_options, "subscribe": ",".join(topics)}

        logger.info(f"[SourceStage][kafka] Subscribing to topics: {topics}")

        # Streaming DataFrame
        df = (
            self.context.spark.readStream
            .format("kafka")
            .options(**options)
            .load()
        )

        # Optionally decode value bytes → string
        value_schema = kafka_cfg.get("value_schema", "string")
        if value_schema == "string":
            from pyspark.sql.functions import col
            df = df.withColumn("value", col("value").cast("string"))

        return df

    def _read_mongodb(self, conn_name: str) -> DataFrame:
        mongo_cfg: Dict[str, Any] = self._source_cfg.get("mongodb", {})
        collection = mongo_cfg.get("collection")

        if not collection:
            raise ValueError(
                "[SourceStage][mongodb] 'source.mongodb.collection' is required."
            )

        mongo_options = self.context.get_connection(conn_name).get_connection()
        options = {**mongo_options, "spark.mongodb.read.collection": collection}

        logger.info(
            f"[SourceStage][mongodb] Reading collection: {collection}"
        )

        return self.context.spark.read.format("mongodb").options(**options).load()

    def _read_sftp(self, conn_name: str) -> DataFrame:
        """
        Download files from SFTP to local staging, then read via Spark.
        """
        sftp_cfg: Dict[str, Any] = self._source_cfg.get("sftp", {})
        remote_pattern = sftp_cfg.get("remote_pattern", "*")
        fmt = sftp_cfg.get("format", "csv")
        extra_options: Dict[str, str] = sftp_cfg.get("options", {})

        connector = self.context.get_connection(conn_name)
        sftp_client = connector.get_connection()
        remote_path = connector.remote_base_path
        local_path = connector.local_staging_path

        os.makedirs(local_path, exist_ok=True)

        # List and download matching files
        remote_files = sftp_client.listdir(remote_path)
        downloaded = []
        for fname in remote_files:
            if self._matches_pattern(fname, remote_pattern):
                local_file = os.path.join(local_path, fname)
                sftp_client.get(f"{remote_path}/{fname}", local_file)
                downloaded.append(local_file)
                logger.debug(f"[SourceStage][sftp] Downloaded: {fname}")

        if not downloaded:
            logger.warning(
                f"[SourceStage][sftp] No files matching '{remote_pattern}' "
                f"found at {remote_path}"
            )
            return self.context.spark.createDataFrame([], schema=None)

        logger.info(
            f"[SourceStage][sftp] Downloaded {len(downloaded)} file(s) to {local_path}"
        )

        reader = self.context.spark.read.format(fmt)
        if extra_options:
            reader = reader.options(**extra_options)

        return reader.load(local_path)

    def _read_delta(self, conn_name: str) -> DataFrame:
        delta_cfg: Dict[str, Any] = self._source_cfg.get("delta", {})
        table_name = delta_cfg.get("table")
        path = delta_cfg.get("path")

        delta_info = self.context.get_connection(conn_name).get_connection()

        if table_name:
            logger.info(f"[SourceStage][delta] Reading table: {table_name}")
            return self.context.spark.read.table(table_name)
        elif path:
            full_path = os.path.join(
                delta_info.get("warehouse_path", ""), path.lstrip("/")
            )
            logger.info(f"[SourceStage][delta] Reading path: {full_path}")
            return self.context.spark.read.format("delta").load(full_path)
        else:
            raise ValueError(
                "[SourceStage][delta] Either 'table' or 'path' required in source.delta config."
            )

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _get_watermark(self, conn_name: str, table: str) -> str:
        """
        Read last watermark from metadata store.
        Falls back to '1970-01-01 00:00:00' (full reload) if not found.
        Override this method to integrate with your MetadataStore.
        """
        # TODO: integrate with ExecutionTracker / MetadataStore
        return "1970-01-01 00:00:00"

    @staticmethod
    def _matches_pattern(filename: str, pattern: str) -> bool:
        import fnmatch
        return fnmatch.fnmatch(filename, pattern)