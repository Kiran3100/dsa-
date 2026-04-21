from lib.common.sources.interfaces.unstructured_source import UnstructuredSource
import os
from typing import Generator, Any

class LocalFileReader(UnstructuredSource):
    def list_files(self, path: str, pattern: str = None) -> Generator[str, None, None]:
        for root, _, files in os.walk(path):
            for file in files:
                if pattern and not file.endswith(pattern):
                    continue
                yield os.path.join(root, file)

    def read_file(self, file_path: str) -> Any:
        with open(file_path, 'rb') as f:
            return f.read()
