"""
ConnectionFactory
-----------------
Centralized factory for creating external system connections.
Supports JDBC, S3A (Ozone), Local and REST connections.
"""

from typing import Dict, Any
import yaml
import os

from common.core.connectivity.rest_connection import RESTConnection
from common.core.connectivity.jdbc_connection import JDBCConnection
from common.core.connectivity.s3a_connection import S3AConnection
from common.core.connectivity.local_connection import LocalConnection
from common.core.interfaces.base_connector import IBaseConnector


class ConnectionFactory:
    """
    Factory responsible ONLY for creating configured connection objects.
    """

    _config: Dict[str, Any] = None

    @classmethod
    def load_config(cls, config_path: str) -> None:
        """
        Load connector configuration once at startup.
        """
        if cls._config is None:
            with open(config_path, "r", encoding="utf-8") as f:
                cls._config = yaml.safe_load(f)

    @classmethod
    def create(cls, connection_name: str) -> IBaseConnector:
        """
        Create and return a configured connection instance.
        """
        if cls._config is None:
            raise RuntimeError("ConnectionFactory config not loaded")

        conn_entry = cls._config.get("connections", {}).get(connection_name)
        if not conn_entry:
            raise ValueError(f"Connection '{connection_name}' not found in config")

        conn_type = conn_entry.get("type")
        raw_config = conn_entry.get("config", {})

        resolved_config = cls._resolve_env_vars(raw_config)

        if conn_type == "rest":
            return RESTConnection(resolved_config)

        elif conn_type == "jdbc":
            return JDBCConnection(resolved_config)

        elif conn_type == "s3a":
            return S3AConnection(resolved_config)

        elif conn_type == "local":
            return LocalConnection(resolved_config)

        else:
            raise ValueError(f"Unsupported connection type: {conn_type}")

    @staticmethod
    def _resolve_env_vars(config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Replace *_env keys with actual environment variable values.
        """
        resolved = {}

        for key, value in config.items():
            if key.endswith("_env"):
                env_var = value
                resolved_key = key.replace("_env", "")
                resolved[resolved_key] = os.getenv(env_var)
                if resolved[resolved_key] is None:
                    raise EnvironmentError(f"Environment variable '{env_var}' not set")
            else:
                resolved[key] = value

        return resolved
