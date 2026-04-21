from abc import ABC, abstractmethod


class FileLoader(ABC):

    @abstractmethod
    def load(self, file_meta) -> str:
        pass
