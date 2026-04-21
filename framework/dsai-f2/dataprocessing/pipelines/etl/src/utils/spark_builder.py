"""
Module for building SparkSession with proper Delta Lake support.
"""

from typing import Dict, Any
from pyspark.sql import SparkSession
from .logger import get_logger

logger = get_logger(__name__)


class SparkBuilder:
    """
    Builder for creating and configuring SparkSession.
    Handles Spark configs and required packages (Delta, Kafka, etc.).
    """

    @staticmethod
    def build(config: Dict[str, Any]) -> SparkSession:
        """
        Build and return a SparkSession.
        """

        spark_conf = config.get("spark", {})

        app_name = spark_conf.get("app_name", "DS_AI_Pipeline")
        master = spark_conf.get("master", "local[*]")

        logger.info(
            f"Initializing SparkSession with master={master}, app_name={app_name}"
        )

        builder = (
            SparkSession.builder
            .appName(app_name)
            .master(master)
        )

        # ---------------------------------------------------
        # Delta Lake Support (MANDATORY)
        # ---------------------------------------------------

        builder = builder.config(
            "spark.sql.extensions",
            "io.delta.sql.DeltaSparkSessionExtension"
        )

        builder = builder.config(
            "spark.sql.catalog.spark_catalog",
            "org.apache.spark.sql.delta.catalog.DeltaCatalog"
        )

        # ---------------------------------------------------
        # Required Spark Packages
        # ---------------------------------------------------

        packages = spark_conf.get("packages", [])

        # Remove any delta-core package (avoid conflicts)
        packages = [p for p in packages if "delta-core" not in p]

        # Always enforce correct Delta package
        delta_pkg = "io.delta:delta-spark_2.12:3.2.0"

        if delta_pkg not in packages:
            packages.append(delta_pkg)

        # Deduplicate packages
        packages = list(dict.fromkeys(packages))

        if packages:
            pkg_str = ",".join(packages)
            logger.info(f"Using Spark packages: {pkg_str}")

            builder = builder.config(
                "spark.jars.packages",
                pkg_str
            )

        # ---------------------------------------------------
        # Apply extra configs from YAML
        # ---------------------------------------------------

        extra_configs = spark_conf.get("configs", {})

        for key, value in extra_configs.items():
            builder = builder.config(key, value)

        # ---------------------------------------------------
        # Create session
        # ---------------------------------------------------

        spark = builder.getOrCreate()

        logger.info(f"SparkSession created successfully. Version={spark.version}")

        return spark