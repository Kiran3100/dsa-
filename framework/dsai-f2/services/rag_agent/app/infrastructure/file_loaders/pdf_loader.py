import fitz  # PyMuPDF
from app.infrastructure.file_loaders.base import FileLoader


class PDFLoader(FileLoader):

    def load(self, file_meta) -> str:
        if not file_meta.file_path:
            raise ValueError("PDF file_path is required for ingestion")

        text_chunks = []

        with fitz.open(file_meta.file_path) as doc:
            for page in doc:
                text = page.get_text()
                if text:
                    text_chunks.append(text)

        full_text = "\n".join(text_chunks)

        if not full_text.strip():
            raise ValueError(
                f"No text extracted from PDF: {file_meta.file_name}"
            )

        return full_text
