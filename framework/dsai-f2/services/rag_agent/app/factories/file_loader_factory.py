from app.infrastructure.file_loaders.pdf_loader import PDFLoader
from app.infrastructure.file_loaders.text_loader import TextLoader


class FileLoaderFactory:

    @staticmethod
    def create(file_type: str):
        if file_type == "pdf":
            return PDFLoader()
        return TextLoader()
