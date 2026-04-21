from dataclasses import dataclass, field
from typing import Dict, List, Optional
import os


@dataclass
class S3Config:
    access_key: Optional[str] = None
    secret_key: Optional[str] = None
    endpoint: Optional[str] = None
    path_style: bool = True
    ssl_enabled: bool = False

    @classmethod
    def from_env(cls):
        return cls(
            access_key=os.getenv("AWS_ACCESS_KEY_ID"),
            secret_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
            endpoint=os.getenv("S3_ENDPOINT", "http://localhost:9000"),
            path_style=os.getenv("S3_PATH_STYLE_ACCESS", "true").lower() == "true",
            ssl_enabled=os.getenv("S3_SSL_ENABLED", "false").lower() == "true",
        )


@dataclass
class SparkConfig:
    app_name: str = "dsai-framework-app"
    master: str = "local[*]"

    enable_delta: bool = True
    enable_kafka: bool = True
    enable_s3a: bool = True
    enable_mysql: bool = True

    s3_config: Optional[S3Config] = None
    extra_configs: Dict[str, str] = field(default_factory=dict)

    # ── Versions live in YAML, code only holds safe fallbacks ──
    maven_coordinates: Dict[str, str] = field(
        default_factory=lambda: {
            "delta":     "io.delta:delta-spark_2.12:3.1.0",
            "kafka":     "org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.0",
            "aws_bundle":"org.apache.hadoop:hadoop-aws:3.3.4",
            "mysql":     "com.mysql:mysql-connector-j:8.0.33",
        }
    )

    # ===============================
    # BUILD MAVEN PACKAGE LIST
    # ===============================

    def build_packages(self) -> str:
        """
        Builds package string from maven_coordinates + enable_* flags.
        maven_coordinates are injected from YAML by initialize().
        Code-level defaults are only used if YAML has no maven_coordinates block.
        """
        packages: List[str] = []

        if self.enable_delta and "delta" in self.maven_coordinates:
            packages.append(self.maven_coordinates["delta"])

        if self.enable_kafka and "kafka" in self.maven_coordinates:
            packages.append(self.maven_coordinates["kafka"])

        if self.enable_s3a and "aws_bundle" in self.maven_coordinates:
            packages.append(self.maven_coordinates["aws_bundle"])

        if self.enable_mysql and "mysql" in self.maven_coordinates:
            packages.append(self.maven_coordinates["mysql"])

        return ",".join(packages)

    # ===============================
    # S3 SPARK CONFIGS
    # ===============================

    def get_s3_spark_configs(self) -> Dict[str, str]:
        if not self.s3_config:
            return {}
        return {
            "spark.hadoop.fs.s3a.access.key":          self.s3_config.access_key or "",
            "spark.hadoop.fs.s3a.secret.key":          self.s3_config.secret_key or "",
            "spark.hadoop.fs.s3a.endpoint":            self.s3_config.endpoint or "",
            "spark.hadoop.fs.s3a.path.style.access":   str(self.s3_config.path_style).lower(),
            "spark.hadoop.fs.s3a.connection.ssl.enabled": str(self.s3_config.ssl_enabled).lower(),
        }

    # ===============================
    # BUILD FINAL SPARK CONFIGS
    # ===============================

    def build_spark_configs(self) -> Dict[str, str]:
        configs = {
            "spark.app.name":      self.app_name,
            "spark.master":        self.master,
            "spark.jars.packages": self.build_packages(),
        }
        configs.update(self.get_s3_spark_configs())
        configs.update(self.extra_configs)  # YAML configs always win last
        return configs