from app.infrastructure.file_loaders.base import FileLoader


class TextLoader(FileLoader):

    def load(self, file_meta) -> str:
        return file_meta.content or ""
    