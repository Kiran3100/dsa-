from typing import Dict, Any
from common.core.connectivity.base_connection import IConnection, ConnectionStatus
import logging

logger = logging.getLogger(__name__)


class JDBCConnection(IConnection):
    """
    JDBC connection wrapper for Spark-based database access.
    """

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)

        self.url = config["url"]
        self.user = config["user"]
        self.password = config["password"]
        self.driver = config.get("driver")

    def connect(self) -> Dict[str, str]:
        """
        Returns Spark JDBC options.
        Spark session is NOT created here.
        """

        try:
            self.status = ConnectionStatus.CONNECTING

            jdbc_options = {
                "url": self.url,
                "user": self.user,
                "password": self.password
            }

            if self.driver:
                jdbc_options["driver"] = self.driver

            self._connection = jdbc_options
            self.status = ConnectionStatus.CONNECTED

            logger.info("JDBC connection configured successfully")
            return jdbc_options

        except Exception as e:
            self.status = ConnectionStatus.ERROR
            logger.error(f"JDBC connection failed: {e}")
            raise

    def disconnect(self) -> None:
        self._connection = None
        self.status = ConnectionStatus.DISCONNECTED
        logger.info("JDBC connection cleared")

    def test_connection(self) -> bool:
        # Actual test happens during Spark read
        return True
