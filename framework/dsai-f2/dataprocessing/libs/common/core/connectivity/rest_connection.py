"""
Minimal REST API Connection
Supports basic, bearer, and api_key authentication
"""

from typing import Dict, Any, Optional
import logging
import requests

from common.core.connectivity.base_connection import IConnection, ConnectionStatus

logger = logging.getLogger(__name__)


class RESTConnection(IConnection):
    """
    REST connection wrapper using requests.Session
    """

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)

        # Base config
        self.base_url = config.get("base_url", "").rstrip("/")
        self.auth_type = config.get("auth_type", "none")

        # Auth credentials
        self.username = config.get("username")
        self.password = config.get("password")
        self.api_key = config.get("api_key")
        self.api_key_header = config.get("api_key_header", "X-API-Key")
        self.token = config.get("token")

        # Request config
        self.headers = config.get("headers", {})
        self.timeout = config.get("timeout", 30)

        self._session: Optional[requests.Session] = None


    def connect(self) -> requests.Session:
        try:
            self.status = ConnectionStatus.CONNECTING
            logger.info(f"Connecting to REST API: {self.base_url}")

            session = requests.Session()
            session.headers.update(self.headers)

            # Configure authentication
            if self.auth_type == "basic":
                session.auth = (self.username, self.password)

            elif self.auth_type == "bearer":
                session.headers["Authorization"] = f"Bearer {self.token}"

            elif self.auth_type == "api_key":
                session.headers[self.api_key_header] = self.api_key

            self._session = session
            self._connection = session
            self.status = ConnectionStatus.CONNECTED

            logger.info("REST connection established")
            return session

        except Exception as e:
            self.status = ConnectionStatus.ERROR
            logger.error(f"REST connection failed: {e}")
            raise

    def disconnect(self) -> None:
        if self._session:
            self._session.close()

        self._session = None
        self._connection = None
        self.status = ConnectionStatus.DISCONNECTED
        logger.info("REST connection closed")

    def test_connection(self) -> bool:
        if not self._session:
            return False

        try:
            response = self._session.get(self.base_url, timeout=5)
            return response.status_code < 500
        except Exception:
            return False

    # -------------------------------
    # HTTP methods
    # -------------------------------

    def _build_url(self, endpoint: str) -> str:
        return f"{self.base_url}/{endpoint.lstrip('/')}"

    def get(self, endpoint: str, params: Dict[str, Any] = None) -> Any:
        if not self.is_connected():
            raise RuntimeError("REST connection not established")

        url = self._build_url(endpoint)
        response = self._session.get(url, params=params, timeout=self.timeout)
        response.raise_for_status()
        return response.json()

    def post(self, endpoint: str, json: Dict[str, Any] = None) -> Any:
        if not self.is_connected():
            raise RuntimeError("REST connection not established")

        url = self._build_url(endpoint)
        response = self._session.post(url, json=json, timeout=self.timeout)
        response.raise_for_status()
        return response.json()
