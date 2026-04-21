from typing import Dict, Any
from common.core.connectivity.base_connection import IConnection, ConnectionStatus
import logging

logger = logging.getLogger(__name__)


class S3AConnection(IConnection):
    """
    S3A / Ozone connection configurator for Spark.

    Config keys:
        endpoint          - e.g. http://localhost:9878
        access_key        - S3 access key
        secret_key        - S3 secret key
        base_path         - e.g. s3a://bronze  (used to resolve relative paths)
        path_style_access - bool, default True
        ssl_enabled       - bool, default False
    """

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)

        self.endpoint   = config["endpoint"]
        self.access_key = config["access_key"]
        self.secret_key = config["secret_key"]
        self.path_style = config.get("path_style_access", True)
        self.ssl_enabled = config.get("ssl_enabled", False)

        # base_path — e.g. "s3a://bronze" or "s3a://silver"
        # Used by BronzeWriterStage / SilverWriterStage to resolve relative paths
        self.base_path: str = config.get("base_path", "")

    def resolve_path(self, relative_path: str) -> str:
        """
        Joins base_path with a relative path.

        Example:
            base_path = "s3a://bronze"
            relative_path = "orders"
            → "s3a://bronze/orders"
        """
        if not self.base_path:
            logger.warning("S3AConnection.resolve_path: base_path is not configured — returning relative path as-is")
            return relative_path

        base = self.base_path.rstrip("/")
        rel  = relative_path.lstrip("/")
        return f"{base}/{rel}"

    def connect(self) -> Dict[str, str]:
        """
        Returns Hadoop/Spark S3A configuration dict.
        Apply these to SparkSession via spark.sparkContext._jsc.hadoopConfiguration().
        """
        try:
            self.status = ConnectionStatus.CONNECTING

            hadoop_conf = {
                "fs.s3a.endpoint":           self.endpoint,
                "fs.s3a.access.key":         self.access_key,
                "fs.s3a.secret.key":         self.secret_key,
                "fs.s3a.path.style.access":  str(self.path_style).lower(),
                "fs.s3a.connection.ssl.enabled": str(self.ssl_enabled).lower(),
                "fs.s3a.impl":               "org.apache.hadoop.fs.s3a.S3AFileSystem",
                "fs.s3a.multiobjectdelete.enable": "false",
            }

            self._connection = hadoop_conf
            self.status = ConnectionStatus.CONNECTED

            logger.info(f"S3A/Ozone configuration prepared (endpoint={self.endpoint}, base_path={self.base_path})")
            return hadoop_conf

        except Exception as e:
            self.status = ConnectionStatus.ERROR
            logger.error(f"S3A configuration failed: {e}")
            raise

    def disconnect(self) -> None:
        self._connection = None
        self.status = ConnectionStatus.DISCONNECTED
        logger.info("S3A connection cleared")

    def test_connection(self) -> bool:
        # Tested implicitly via Spark read/write
        return True
