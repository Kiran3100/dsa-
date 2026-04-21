from abc import abstractmethod
from common.core.interfaces.base_connector import IBaseConnector
from common.core.interfaces.job_context import JobContext
from enum import Enum
from typing import Any, Dict


class ConnectionStatus(Enum):
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    ERROR = "error"


class IConnection(IBaseConnector):
    """
    Base implementation for all connection types.
    Adapts IBaseConnector to specific connection logic.
    """

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.status = ConnectionStatus.DISCONNECTED
        self._connection = None

    def get_connection(self) -> Any:
        # Wrapper for legacy connect
        if not self.is_connected():
            self.connect()
        return self._connection

    def validate_source(self) -> bool:
        return self.test_connection()

    @abstractmethod
    def connect(self) -> Any:
        """
        Implementation specific connection logic.
        Should set self._connection and self.status.
        """
        pass

    @abstractmethod
    def disconnect(self) -> None:
        pass

    @abstractmethod
    def test_connection(self) -> bool:
        pass

    def is_connected(self) -> bool:
        return self.status == ConnectionStatus.CONNECTED

    # Default implementations for read/write to satisfy interface
    # Subclasses should override if applicable
    def read(self, context: JobContext, **kwargs) -> Any:
        raise NotImplementedError("Read not implemented for this connection type")

    def write(self, data: Any, context: JobContext, **kwargs) -> None:
        raise NotImplementedError("Write not implemented for this connection type")

    def close(self) -> None:
        self.disconnect()
