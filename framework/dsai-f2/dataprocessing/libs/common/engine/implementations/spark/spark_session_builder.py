from pyspark.sql import SparkSession
from pyspark import SparkConf
import os
import sys
import logging
from typing import Optional

os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

from common.config.engine.spark_config import SparkConfig

logger = logging.getLogger(__name__)


class SparkSessionFactory:
    """
    Factory for creating and managing Spark Sessions.
    Handles dependencies (Delta, Kafka, S3A), configuration, and lifecycle.
    """

    _session: Optional[SparkSession] = None

    @classmethod
    def get_session(cls, config: SparkConfig = None) -> SparkSession:
        """
        Get existing session or create a new one based on configuration.
        """
        # Windows-specific Hack: Prevent Network/NativeIO crashes
        if os.name == 'nt':
            # Force localhost to avoid BlockManagerId executor NPE on Windows
            os.environ['SPARK_LOCAL_IP'] = '127.0.0.1'
            os.environ['SPARK_LOCAL_HOSTNAME'] = 'localhost'

            # Point to the real hadoop dir containing winutils.exe
            # So 5 directories up brings us to dataprocessing/
            import pathlib
            base_dir = pathlib.Path(__file__).resolve().parents[5]
            hadoop_dir = base_dir / "hadoop"
            
            os.environ['HADOOP_HOME'] = str(hadoop_dir)
            
            # Prepend to path so Hadoop/Spark finds winutils.exe and hadoop.dll
            bin_dir = hadoop_dir / "bin"
            os.environ['PATH'] = str(bin_dir) + os.pathsep + os.environ.get('PATH', '')
            
            if not bin_dir.exists():
                logger.warning(f"Expected Hadoop bin dir doesn't exist: {bin_dir}. Native Windows IO will fail.")

            os.makedirs(bin_dir, exist_ok=True)

        # Reuse session
        if cls._session and not cls._session.sparkContext._jsc.sc().isStopped():
            logger.info("Reusing existing Spark Session")
            return cls._session

        if config is None:
            logger.warning("No Spark configuration provided. Using defaults.")
            config = SparkConfig()

        cls._session = cls._build_session(config)

        return cls._session

    @staticmethod
    def _build_session(config: SparkConfig) -> SparkSession:

        logger.info(f"Initializing Spark Session: {config.app_name} on {config.master}")

        spark_conf = SparkConf()
        spark_conf.setAppName(config.app_name)
        spark_conf.setMaster(config.master)

        spark_conf.set("spark.driver.host", "127.0.0.1")
        spark_conf.set("spark.driver.bindAddress", "127.0.0.1")
        
        # 2. Package Management dependencies
        full_packages = config.build_packages()
        if full_packages:
            logger.info(f"Injecting Spark Packages: {full_packages}")
            spark_conf.set("spark.jars.packages", full_packages)
            
        # 3. Delta Lake Specific Handling
        if config.enable_delta:
            logger.info("Enabling Delta Lake Extensions")

            spark_conf.set("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
            spark_conf.set("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
            spark_conf.set("spark.databricks.delta.schema.autoMerge.enabled", "true")
            spark_conf.set("spark.sql.shuffle.partitions", "8")
            
        # 4. S3A Configuration Handling
        if config.enable_s3a and config.s3_config:

            s3 = config.s3_config

            logger.info(f"Configuring S3A endpoint: {s3.endpoint}")

            spark_conf.set(
                "spark.hadoop.fs.s3a.impl",
                "org.apache.hadoop.fs.s3a.S3AFileSystem"
            )

            if s3.endpoint:
                spark_conf.set("spark.hadoop.fs.s3a.endpoint", s3.endpoint)

            spark_conf.set(
                "spark.hadoop.fs.s3a.path.style.access",
                str(s3.path_style).lower()
            )

            spark_conf.set(
                "spark.hadoop.fs.s3a.connection.ssl.enabled",
                str(s3.ssl_enabled).lower()
            )

            if s3.access_key and s3.secret_key:

                spark_conf.set(
                    "spark.hadoop.fs.s3a.access.key",
                    s3.access_key
                )

                spark_conf.set(
                    "spark.hadoop.fs.s3a.secret.key",
                    s3.secret_key
                )

            spark_conf.set("spark.hadoop.fs.s3a.fast.upload", "true")
            spark_conf.set("spark.hadoop.fs.s3a.committer.name", "directory")
            spark_conf.set("spark.hadoop.fs.s3a.committer.staging.conflict-mode", "replace")
            # CRITICAL FOR OZONE: Disable multi-object delete, as Ozone S3 Gateway struggles with it causing Delta writes to hang
            spark_conf.set("spark.hadoop.fs.s3a.multiobjectdelete.enable", "false")
            spark_conf.set("spark.hadoop.fs.s3a.change.detection.mode", "none")
            spark_conf.set("spark.hadoop.fs.s3a.change.detection.version.required", "false")
        # 5. User additional overrides
        for key, value in config.extra_configs.items():
            spark_conf.set(key, value)

        # ---------------------------------------------------------
        # Create Session
        # ---------------------------------------------------------

        builder = SparkSession.builder.config(conf=spark_conf)

        session = builder.getOrCreate()

        logger.info(f"Spark Session Created: {session.version}")

        return session

    @classmethod
    def stop_session(cls):

        if cls._session:

            cls._session.stop()

            cls._session = None

            logger.info("Spark Session Stopped")