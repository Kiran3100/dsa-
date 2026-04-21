"""
RuntimeContext: The "Single Source of Truth" for the entire ETL application.
Engine-driven (SparkEngine, FlinkEngine, etc.)
"""

from typing import Dict, Any
from ..utils.logger import get_logger

from common.core.interfaces.base_engine import IDataEngine
from common.core.interfaces.job_context import JobContext
from common.core.interfaces.connection_factory import ConnectionFactory
from common.core.interfaces.base_connector import IBaseConnector

logger = get_logger("RuntimeContext")


class RuntimeContext:
    """
    Holds the Engine abstraction and merged configuration.
    Traverses through the pipeline to provide context to each stage.
    """

    def __init__(self, job_context: JobContext, engine: IDataEngine):
        self.job_context = job_context
        self.engine = engine
        self.config = job_context.runtime_config

        # Metadata extracted from ConfigLoader's 'run_metadata'
        self.metadata = self.config.get("run_metadata", {})
        self.job_name = self.metadata.get("job_name", "unknown_job")
        self.env = self.metadata.get("env", "dev")

        # Connection container
        self.connections: Dict[str, IBaseConnector] = {}

        logger.info(f"RuntimeContext initialized for Job: {self.job_name} ({self.env})")

        # Initialize connections
        self._initialize_connections()

    # ------------------------------------------------------------------
    # Connection Initialization
    # ------------------------------------------------------------------

    def _initialize_connections(self):
        """
        Initializes all connections defined in job configuration.
        """

        connection_config_path = self.config.get("connections_config")

        if not connection_config_path:
            logger.warning("No connections_config defined in job configuration.")
            return

        logger.info(f"Loading connection configuration: {connection_config_path}")

        # Load connection YAML
        ConnectionFactory.load_config(connection_config_path)

        connection_names_config = self.config.get("connections", [])
        
        if isinstance(connection_names_config, dict):
            connection_names = list(connection_names_config.values())
        else:
            connection_names = connection_names_config

        for name in connection_names:
            logger.info(f"Initializing connection: {name}")

            conn = ConnectionFactory.create(name)

            conn.connect()

            self.connections[name] = conn

        logger.info(f"Initialized {len(self.connections)} connections")

    # ------------------------------------------------------------------
    # Connection Access
    # ------------------------------------------------------------------

    def get_connection(self, name: str) -> IBaseConnector:
        """
        Returns initialized connection.
        """

        if name not in self.connections:
            raise ValueError(f"Connection '{name}' not initialized")

        return self.connections[name]

    # ------------------------------------------------------------------
    # Engine Access
    # ------------------------------------------------------------------

    @property
    def data_engine(self) -> IDataEngine:
        """Returns the active data engine (SparkEngine, etc.)."""
        return self.engine

    @property
    def spark(self) -> Any:
        """Helper to get SparkSession from the underlying engine directly."""
        return getattr(self.engine, "_session", None)

    # ------------------------------------------------------------------
    # Config Access
    # ------------------------------------------------------------------

    def get_config(self) -> Dict[str, Any]:
        """Returns the complete merged configuration dictionary."""
        return self.config

    def get_source_details(self) -> Dict[str, Any]:
        """
        Returns connection details (JDBC/S3) fetched from config/sources/.
        """
        return self.config.get("source_details", {})

    def get_job_param(self, key: str, default: Any = None) -> Any:
        """
        Helper to get specific parameters from the job's YAML.
        """
        return self.config.get(key, default)