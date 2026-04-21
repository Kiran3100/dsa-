from typing import Dict, Any, Union
from lib.common.sources.interfaces.structured_source import StructuredSource
from lib.common.sources.interfaces.unstructured_source import UnstructuredSource
from lib.common.sources.structured.jdbc.jdbc_reader import JdbcReader
from lib.common.sources.unstructured.local.local_file_reader import LocalFileReader
from lib.common.sources.unstructured.cloud_storage.s3_reader import S3Reader
from lib.common.errors.framework_exceptions import ConfigurationError

class SourceFactory:
    """
    Factory to create source instances.
    """

    @staticmethod
    def create_source(config: Dict[str, Any]) -> Union[StructuredSource, UnstructuredSource]:
        source_type = config.get("type", "").lower()
        
        if source_type == "jdbc":
            return JdbcReader(config)
        elif source_type == "local":
            return LocalFileReader()
        elif source_type == "s3":
            return S3Reader()
        # Add other types here
        else:
            raise ConfigurationError(f"Unsupported source type: {source_type}")
