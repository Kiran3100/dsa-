from lib.common.sources.interfaces.unstructured_source import UnstructuredSource
from typing import Generator, Any

class AzureBlobReader(UnstructuredSource):
    def list_files(self, path: str, pattern: str = None) -> Generator[str, None, None]:
        pass
    def read_file(self, file_path: str) -> Any:
        pass
