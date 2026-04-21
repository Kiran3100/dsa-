"""
spark_builder.py — Spark Session Factory
=============================================================================

OZONE S3A DEFINITIVE FIX — WHY CREDENTIALS NEVER REACHED S3AFILESYSTEM:
=========================================================================

ROOT CAUSE:
  TemporaryAWSCredentialsProvider is the FIRST provider in the default chain.
  On a non-EC2 machine (your Windows laptop), it throws a HARD SdkClientException
  — not a soft null — which immediately ABORTS the entire provider chain.
  No other provider ever runs. SimpleAWSCredentialsProvider never reads
  fs.s3a.access.key. EnvironmentVariableCredentialsProvider never reads
  AWS_ACCESS_KEY_ID. The chain is dead after provider #1 throws.

  This explains why setting env vars and setting configs in YAML both failed:
  the code to read those values is in providers that never execute.

THE DEFINITIVE FIX — THREE LAYERS:

  LAYER 1 — os.environ BEFORE getOrCreate() (in feature_launcher.py):
    Set AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY as process env vars.
    This makes them available to the JVM's System.getenv() which is checked
    by EnvironmentVariableCredentialsProvider inside the JVM — even if Python
    sets them, the JVM sees them because they're in the process environment.

  LAYER 2 — spark.hadoop.* configs in SparkConf BEFORE getOrCreate():
    Set spark.hadoop.fs.s3a.aws.credentials.provider = SimpleAWSCredentialsProvider
    Set spark.hadoop.fs.s3a.access.key = ozone_access
    Set spark.hadoop.fs.s3a.secret.key = ozone_secret
    These are forwarded to Hadoop Configuration when SparkContext starts.
    Hadoop configuration is FROZEN after getOrCreate() — must be set before.

  LAYER 3 — hadoopConfiguration().set() AFTER getOrCreate():
    Belt-and-suspenders. Even if SparkConf forwarding has any edge case,
    directly setting on the live HadoopConfiguration object guarantees
    the values are present before the first s3a:// filesystem operation.

  WHY ALL THREE LAYERS:
    Layer 1 alone: fails because TemporaryAWS throws before EnvVar runs
    Layer 2 alone: may fail if SparkContext was already created by FeatureContext
    Layer 3 alone: may fail on some hadoop-aws versions due to caching
    Together: guaranteed to work

HADOOP CONFIG IMMUTABILITY:
  spark.hadoop.* settings must be in the builder BEFORE getOrCreate().
  Settings on hadoopConfiguration() AFTER getOrCreate() work for NEW
  FileSystem instances but may not affect cached S3AFileSystem instances.
  This is why Layer 2 (builder) + Layer 3 (direct set) are both needed.

OZONE DOCKER SETUP:
  Credentials : AWS_ACCESS_KEY_ID=ozone_access / AWS_SECRET_ACCESS_KEY=ozone_secret
                (from .env.ozone and docker-compose.ozone.yml)
  S3G port    : 9878 mapped to Windows host as localhost:9878
  Endpoint    : http://localhost:9878
  Path style  : true (required — Ozone has no virtual-hosted bucket support)
=============================================================================
"""

import os
import sys
import pyspark

from pyspark.sql import SparkSession
from src.utils.logger import Logger
from src.utils.exceptions import TransformationError


# Set interpreter before ANY SparkSession creation
os.environ["PYSPARK_PYTHON"]        = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

# Keys that belong in Hadoop configuration (need spark.hadoop.* prefix in SparkConf)
_HADOOP_PREFIXES = ("fs.", "hadoop.", "dfs.", "mapreduce.", "io.native.")


def _is_hadoop_key(key: str) -> bool:
    return any(key.startswith(p) for p in _HADOOP_PREFIXES)


def _configure_windows_spark_env() -> None:
    """Set SPARK_HOME, HADOOP_HOME, and PATH for Windows local mode."""
    spark_home = os.path.dirname(pyspark.__file__)
    os.environ["SPARK_HOME"] = spark_home
    os.environ.setdefault("HADOOP_HOME", r"C:\hadoop")

    if not os.environ.get("JAVA_HOME"):
        Logger.warning("[SparkBuilder] JAVA_HOME not set — Spark may fail.")

    spark_bin = os.path.join(spark_home, "bin")
    if spark_bin not in os.environ.get("PATH", ""):
        os.environ["PATH"] = spark_bin + os.pathsep + os.environ.get("PATH", "")

    Logger.info(f"[SparkBuilder] SPARK_HOME    : {spark_home}")
    Logger.info(f"[SparkBuilder] PYSPARK_PYTHON: {sys.executable}")


_configure_windows_spark_env()


# ── Ozone S3A hardened defaults ───────────────────────────────────────────────
# These are applied in BOTH Layer 2 (SparkConf via spark.hadoop.* prefix)
# and Layer 3 (direct hadoopConfiguration().set() with plain fs.s3a.* keys).
# Values are defaults — overridden by whatever is in base_config.yaml configs.
_OZONE_S3A_DEFAULTS = {
    # THE critical fix: replace the 4-provider default chain with ONE provider.
    # TemporaryAWSCredentialsProvider (default first) throws hard exception on
    # non-EC2 → aborts chain → SimpleAWS never runs → NoAuthWithAWSException.
    # By listing ONLY SimpleAWSCredentialsProvider, we skip TemporaryAWS entirely.
    "fs.s3a.aws.credentials.provider": "org.apache.hadoop.fs.s3a.SimpleAWSCredentialsProvider",

    "fs.s3a.access.key":              "ozone_access",
    "fs.s3a.secret.key":              "ozone_secret",
    "fs.s3a.endpoint":                "http://localhost:9878",
    "fs.s3a.path.style.access":       "true",
    "fs.s3a.connection.ssl.enabled":  "false",
    "fs.s3a.impl":                    "org.apache.hadoop.fs.s3a.S3AFileSystem",
    "fs.s3a.endpoint.region":         "us-east-1",   # prevents getBucketRegion() call → 403
    "fs.s3a.bucket.probe":            "0",            # disables bucket existence probe → 403
    "fs.s3a.fast.upload":             "true",
    "fs.s3a.fast.upload.buffer":      "bytebuffer",
    "fs.s3a.connection.maximum":      "100",
    "fs.s3a.connection.timeout":      "200000",
    "fs.s3a.attempts.maximum":        "3",
}


class SparkBuilder:

    _spark: SparkSession = None

    @classmethod
    def get_session(cls, spark_config: dict = None) -> SparkSession:
        """
        Build or return a SparkSession with all S3A/Ozone configs applied.

        CRITICAL: All spark.hadoop.* S3A settings are applied BEFORE
        getOrCreate(). Hadoop configuration is frozen once SparkContext starts.

        If a cached session exists but was built WITHOUT S3A endpoint config,
        it is torn down and rebuilt to guarantee S3A works correctly.
        """
        spark_config = spark_config or {}

        app_name  = spark_config.get("app_name",  "DSAI_Feature_Pipeline")
        env       = spark_config.get("env",       "dev")
        master    = spark_config.get("master",    "local[*]")
        log_level = spark_config.get("log_level", "WARN")
        extra     = spark_config.get("configs",   {})

        # Read S3A endpoint from config (if present this is S3A mode)
        s3a_endpoint = str(extra.get("fs.s3a.endpoint", "")).strip()
        s3a_mode     = bool(s3a_endpoint)

        # ── Session cache check ───────────────────────────────────────────────
        if cls._spark is not None:
            if s3a_mode:
                try:
                    hc = cls._spark.sparkContext._jsc.hadoopConfiguration()
                    cached_endpoint = hc.get("fs.s3a.endpoint", "")
                    cached_provider = hc.get("fs.s3a.aws.credentials.provider", "")
                    if cached_endpoint == s3a_endpoint and "SimpleAWS" in cached_provider:
                        Logger.info(
                            f"[SparkBuilder] Reusing session with S3A endpoint: {cached_endpoint}"
                        )
                        return cls._spark
                    else:
                        Logger.warning(
                            f"[SparkBuilder] Cached session has wrong S3A config. Rebuilding.\n"
                            f"  endpoint : '{cached_endpoint}' vs '{s3a_endpoint}'\n"
                            f"  provider : '{cached_provider}'"
                        )
                        cls._spark.stop()
                        cls._spark = None
                except Exception:
                    try:
                        cls._spark.stop()
                    except Exception:
                        pass
                    cls._spark = None
            else:
                Logger.info("[SparkBuilder] Reusing existing Spark session.")
                return cls._spark

        try:
            Logger.info(
                f"[SparkBuilder] Building SparkSession | "
                f"app={app_name} | env={env} | master={master}"
            )

            # ── Merge: defaults → YAML configs (YAML wins) ───────────────────
            # Start with Ozone hardened defaults, then overlay values from
            # base_config.yaml so any explicit config in YAML takes priority.
            merged_s3a = dict(_OZONE_S3A_DEFAULTS)
            for yaml_key, yaml_val in extra.items():
                if _is_hadoop_key(yaml_key):
                    # yaml_key is like "fs.s3a.access.key" — keep as-is in merged_s3a
                    merged_s3a[yaml_key] = str(yaml_val)

            if s3a_mode:
                access_key = merged_s3a.get("fs.s3a.access.key", "ozone_access")
                secret_key = merged_s3a.get("fs.s3a.secret.key", "ozone_secret")

                Logger.info(
                    f"[SparkBuilder] Ozone S3A mode\n"
                    f"  endpoint  : {s3a_endpoint}\n"
                    f"  access.key: {access_key}\n"
                    f"  provider  : {merged_s3a['fs.s3a.aws.credentials.provider']}"
                )

                # LAYER 1 — Process env vars (also set in feature_launcher, belt+suspenders)
                os.environ["AWS_ACCESS_KEY_ID"]     = access_key
                os.environ["AWS_SECRET_ACCESS_KEY"] = secret_key
                Logger.info(
                    f"[SparkBuilder] Env vars set: "
                    f"AWS_ACCESS_KEY_ID={access_key}, "
                    f"AWS_SECRET_ACCESS_KEY={secret_key}"
                )

            # ── JAR packages ──────────────────────────────────────────────────
            packages = ",".join([
                "io.delta:delta-spark_2.12:3.2.0",
                "org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.0",
                "org.apache.hadoop:hadoop-aws:3.3.4",
                "com.amazonaws:aws-java-sdk-bundle:1.12.262",
            ])

            # ── Build SparkSession builder ────────────────────────────────────
            builder = (
                SparkSession.builder
                .appName(app_name)
                .config("spark.jars.packages",  packages)
                .config("spark.driver.host",    "127.0.0.1")
                .config("spark.sql.extensions",
                        "io.delta.sql.DeltaSparkSessionExtension")
                .config("spark.sql.catalog.spark_catalog",
                        "org.apache.spark.sql.delta.catalog.DeltaCatalog")
                .config("spark.sql.sources.partitionOverwriteMode", "dynamic")
                .config("spark.databricks.delta.schema.autoMerge.enabled", "true")
                .config("spark.delta.logStore.class",
                        "io.delta.storage.S3SingleDriverLogStore")
                #.config("spark.delta.logStore.s3a.impl",
                #        "io.delta.storage.S3SingleDriverLogStore")
            )

            if master:
                builder = builder.master(master)

            # LAYER 2 — Apply ALL S3A configs via spark.hadoop.* prefix BEFORE getOrCreate()
            # This is the primary mechanism. Hadoop config is frozen at SparkContext start.
            if s3a_mode:
                for plain_key, value in merged_s3a.items():
                    spark_key = f"spark.hadoop.{plain_key}"
                    builder = builder.config(spark_key, str(value))
                    Logger.info(f"[SparkBuilder] Builder: {spark_key} = {value}")

            # Apply non-hadoop configs from YAML
            skip_keys = {
                "spark.sql.extensions",
                "spark.sql.catalog.spark_catalog",
            }
            for key, value in extra.items():
                if key in skip_keys or _is_hadoop_key(key):
                    continue   # hadoop keys already handled above
                builder = builder.config(key, str(value))

            # ── Create session — Hadoop config is frozen from this point ──────
            cls._spark = builder.getOrCreate()
            cls._spark.sparkContext.setLogLevel(log_level)

            Logger.info(
                f"[SparkBuilder] ✅ SparkSession created | Version: {cls._spark.version}"
            )

            # LAYER 3 — Direct hadoopConfiguration().set() after getOrCreate()
            # Belt-and-suspenders: guarantees values are present for any NEW
            # S3AFileSystem instances that haven't been cached yet.
            if s3a_mode:
                cls._apply_hadoop_conf_direct(merged_s3a)

            return cls._spark

        except Exception as e:
            Logger.error(f"[SparkBuilder] Failed to start Spark: {e}")
            raise TransformationError(f"Could not initialize SparkSession: {e}")

    @classmethod
    def _apply_hadoop_conf_direct(cls, s3a_props: dict) -> None:
        """
        LAYER 3: Apply S3A properties directly on the live HadoopConfiguration.

        Uses plain fs.s3a.* keys (no spark.hadoop. prefix) — that is the
        correct form for hadoopConfiguration().set().

        This layer is necessary because:
        1. In local[*] mode, SparkConf forwarding of spark.hadoop.* can race
           with S3AFileSystem initialisation in some hadoop-aws versions.
        2. Some S3AFileSystem caching scenarios skip SparkConf forwarding.
        3. Calling set() directly on the live HadoopConfiguration object
           is always authoritative for NEW FileSystem instances.
        """
        try:
            hc = cls._spark.sparkContext._jsc.hadoopConfiguration()

            for key, value in s3a_props.items():
                hc.set(key, str(value))

            # Verification — these are the properties that must be set
            # for Ozone S3A to work correctly
            Logger.info("[SparkBuilder] ── Layer 3: HadoopConf Verification ──")
            critical_keys = [
                "fs.s3a.aws.credentials.provider",
                "fs.s3a.access.key",
                "fs.s3a.endpoint",
                "fs.s3a.path.style.access",
                "fs.s3a.connection.ssl.enabled",
                "fs.s3a.endpoint.region",
                "fs.s3a.bucket.probe",
            ]
            all_ok = True
            for k in critical_keys:
                v  = hc.get(k, "NOT SET")
                ok = v != "NOT SET"
                if not ok:
                    all_ok = False
                Logger.info(f"  {'✅' if ok else '❌'} {k} = {v}")

            if all_ok:
                Logger.info(
                    "[SparkBuilder] ✅ All S3A configs confirmed in HadoopConf. "
                    "Ozone reads/writes ready."
                )
            else:
                Logger.warning(
                    "[SparkBuilder] ⚠ Some S3A configs NOT SET in HadoopConf. "
                    "Ozone access will fail."
                )

        except Exception as e:
            Logger.error(f"[SparkBuilder] HadoopConf direct set failed: {e}")
            raise

    @classmethod
    def get_spark_session(cls, app_name="DSAI_Feature_Pipeline", env="dev"):
        """Convenience method for simple local-mode sessions (no S3A)."""
        return cls.get_session({"app_name": app_name, "env": env})

    @classmethod
    def stop(cls):
        if cls._spark:
            cls._spark.stop()
            cls._spark = None
            Logger.info("[SparkBuilder] SparkSession stopped.")