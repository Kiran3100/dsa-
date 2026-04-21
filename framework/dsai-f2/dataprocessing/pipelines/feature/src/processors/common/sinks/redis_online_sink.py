"""
Redis Online Sink — Task 49 (Storage & Serving)
================================================

Pushes feature vectors to Redis for real-time online serving.
Each row is stored as a Redis Hash: key = {key_prefix}:{entity_id_value}

FIXES APPLIED:
  1. All get_param() calls use "or" fallback pattern (consistent with all processors)
  2. redis_port cast to int() — prevents type error in redis.Redis(port=...)
  3. ttl_seconds cast to int() — r.expire() requires integer seconds
  4. Added batch progress logging for large datasets
  5. Graceful skip if Redis unavailable (dev mode) — already correct, kept ✅

YAML config example:
    - name: redis_online_sink
      type: redis_online_sink

redis_online_sink:
  entity_id:       "sku_id"
  key_prefix:      "pricing"
  ttl_seconds:     86400
  feature_columns: []           # empty = use all non-entity columns
  redis_host:      "localhost"
  redis_port:      6379

KEY FORMAT: pricing:sku40141
            pricing:xsku2016
            ...etc

REDIS HASH FIELDS (per key):
  price            → "90.30"
  competitor_price → "127.92"
  inventory_level  → "276.0"
  price_diff_pct   → "0.84"
  demand_qty       → "27.14"
"""

from pyspark.sql import DataFrame

from src.processors.base.feature_base_stage import FeatureBaseStage
from src.pipeline.feature_registry import FeatureRegistry


# ── Hardcoded defaults ────────────────────────────────────────────────────────
_DEFAULT_ENTITY_ID   = "sku_id"
_DEFAULT_KEY_PREFIX  = "pricing"
_DEFAULT_TTL         = 86400    # 24 hours
_DEFAULT_REDIS_HOST  = "localhost"
_DEFAULT_REDIS_PORT  = 6379


@FeatureRegistry.register("redis_online_sink")
class RedisOnlineSink(FeatureBaseStage):
    """
    Pushes feature rows to Redis as hashes for online serving.

    Key format: {key_prefix}:{entity_id_value}
    Skips gracefully if Redis is unavailable (dev/test mode).

    YAML params (all optional — hardcoded defaults apply):
      entity_id       : entity key column     (default: sku_id)
      key_prefix      : Redis key prefix      (default: pricing)
      ttl_seconds     : key TTL in seconds    (default: 86400 = 24h)
      feature_columns : cols to push          (default: all non-entity cols)
      redis_host      : Redis host            (default: localhost)
      redis_port      : Redis port            (default: 6379)
    """

    def process(self, df: DataFrame) -> DataFrame:

        # ── Params with "or" fallback ──────────────────────────────────────────
        io_config       = self.context.get_config().get("io", {})
        entity_id       = self.get_param("entity_id")   or io_config.get("entity_id") or _DEFAULT_ENTITY_ID
        key_prefix      = self.get_param("key_prefix")  or _DEFAULT_KEY_PREFIX
        ttl_seconds     = int(self.get_param("ttl_seconds")  or _DEFAULT_TTL)
        redis_host      = self.get_param("redis_host")  or _DEFAULT_REDIS_HOST
        redis_port      = int(self.get_param("redis_port")   or _DEFAULT_REDIS_PORT)
        feature_columns = self.get_param("feature_columns")  or []

        # ── Validate entity column ─────────────────────────────────────────────
        if entity_id not in df.columns:
            self.log_warning(
                f"RedisOnlineSink: entity_id '{entity_id}' not in df columns — skipping."
            )
            return df

        # If no feature columns specified → use all non-entity columns
        if not feature_columns:
            feature_columns = [c for c in df.columns if c != entity_id]

        # Only include columns that actually exist in the df
        existing_features = [c for c in feature_columns if c in df.columns]
        missing_features  = [c for c in feature_columns if c not in df.columns]

        if missing_features:
            self.log_warning(f"  RedisOnlineSink: skipping missing columns: {missing_features}")

        self.log_info(
            f"RedisOnlineSink: pushing to Redis ..."
        )
        self.log_info(f"  host         : {redis_host}:{redis_port}")
        self.log_info(f"  key_prefix   : {key_prefix}")
        self.log_info(f"  entity_id    : {entity_id}")
        self.log_info(f"  features     : {len(existing_features)} columns")
        self.log_info(f"  ttl          : {ttl_seconds}s ({ttl_seconds // 3600}h)")

        # ── Try to connect to Redis ────────────────────────────────────────────
        try:
            import redis as redis_lib
            r = redis_lib.Redis(
                host=redis_host,
                port=redis_port,
                decode_responses=True
            )
            r.ping()
            self.log_info("  Redis connection ✅ established.")
        except Exception as conn_err:
            self.log_warning(
                f"  Redis unavailable: {str(conn_err)}"
            )
            self.log_warning(
                f"  Skipping online sink — data already written to Delta offline store."
            )
            return df

        # ── Collect and push ───────────────────────────────────────────────────
        try:
            select_cols = [entity_id] + existing_features
            rows = df.select(*select_cols).collect()
            total = len(rows)

            self.log_info(f"  Pushing {total} rows to Redis ...")

            pushed  = 0
            skipped = 0

            for i, row in enumerate(rows):
                entity_val = str(row[entity_id])
                redis_key  = f"{key_prefix}:{entity_val}"

                # Build hash map: all non-null feature values as strings
                feature_map = {
                    col: str(row[col])
                    for col in existing_features
                    if row[col] is not None
                }

                if feature_map:
                    r.hset(redis_key, mapping=feature_map)
                    r.expire(redis_key, ttl_seconds)    # int required ✅
                    pushed += 1
                else:
                    skipped += 1

                # Progress log every 500 rows
                if (i + 1) % 500 == 0:
                    self.log_info(f"  Progress: {i + 1}/{total} rows pushed ...")

            self.log_info(
                f"RedisOnlineSink ✅ Done | "
                f"{pushed} pushed | {skipped} skipped (null) | "
                f"key format: {key_prefix}:{{entity_id}}"
            )

        except Exception as e:
            self.log_error(f"RedisOnlineSink push failed: {str(e)}")
            raise

        return df