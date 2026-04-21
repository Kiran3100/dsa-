import io
import os
import logging
from pathlib import Path

import pytesseract
from PIL import Image
from docx import Document
import fitz  # PyMuPDF
import requests


from app.config.constants import SUPPORTED_IMAGE_TYPES

logger = logging.getLogger(__name__)


def extract_text_from_url(url: str) -> tuple[str, str]:
    """Download file from URL and extract text"""
    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        contents = response.content

        # Detect type from URL or Content-Type header
        content_type = response.headers.get("Content-Type", "")
        url_lower = url.lower()

        if url_lower.endswith((".png", ".jpg", ".jpeg")) or "image" in content_type:
            image = Image.open(io.BytesIO(contents))
            return extract_text_from_image(image), "image"

        elif url_lower.endswith(".pdf") or "pdf" in content_type:
            return extract_text_from_pdf(contents), "pdf"

        elif url_lower.endswith(".docx"):
            return extract_text_from_docx(contents), "docx"

        else:
            raise ValueError(f"Unsupported file type from URL: {url}")

    except requests.RequestException as e:
        raise FileNotFoundError(f"Could not download file from URL: {e}")


def extract_text_from_image(image: Image.Image) -> str:
    try:
        text = pytesseract.image_to_string(image)
        return text.strip()
    except Exception as e:
        logger.error(f"OCR error: {e}")
        raise


def extract_text_from_pdf(contents: bytes) -> str:
    pdf_text = []
    pdf_doc = fitz.open(stream=contents, filetype="pdf")

    for page_num in range(len(pdf_doc)):
        page = pdf_doc.load_page(page_num)
        page_text = page.get_text("text")

        if not page_text.strip():
            logger.info(f"Page {page_num + 1}: Applying OCR to images")
            for img in page.get_images(full=True):
                xref = img[0]
                base_image = pdf_doc.extract_image(xref)
                image = Image.open(io.BytesIO(base_image["image"]))
                pdf_text.append(pytesseract.image_to_string(image))
        else:
            pdf_text.append(page_text)

    return "\n".join(pdf_text).strip()


def extract_text_from_docx(contents: bytes) -> str:
    doc = Document(io.BytesIO(contents))
    return "\n".join([p.text for p in doc.paragraphs]).strip()


def extract_text_from_file(file_path: str) -> tuple[str, str]:
    """
    Extract text from a file path.
    Returns: (extracted_text, file_type)
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")

    path_lower = file_path.lower()

    with open(file_path, "rb") as f:
        contents = f.read()

    if path_lower.endswith((".png", ".jpg", ".jpeg")):
        logger.info(f"Processing image: {file_path}")
        image = Image.open(io.BytesIO(contents))
        return extract_text_from_image(image), "image"

    elif path_lower.endswith(".pdf"):
        logger.info(f"Processing PDF: {file_path}")
        return extract_text_from_pdf(contents), "pdf"

    elif path_lower.endswith(".docx"):
        logger.info(f"Processing DOCX: {file_path}")
        return extract_text_from_docx(contents), "docx"

    else:
        raise ValueError(f"Unsupported file format: {file_path}")


def extract_text_from_upload(filename: str, contents: bytes) -> tuple[str, str]:
    """
    Extract text from uploaded file bytes.
    Returns: (extracted_text, file_type)
    """
    name_lower = filename.lower()

    if name_lower.endswith((".png", ".jpg", ".jpeg")):
        logger.info(f"Processing uploaded image: {filename}")
        image = Image.open(io.BytesIO(contents))
        return extract_text_from_image(image), "image"

    elif name_lower.endswith(".pdf"):
        logger.info(f"Processing uploaded PDF: {filename}")
        return extract_text_from_pdf(contents), "pdf"

    elif name_lower.endswith(".docx"):
        logger.info(f"Processing uploaded DOCX: {filename}")
        return extract_text_from_docx(contents), "docx"

    else:
        raise ValueError(f"Unsupported file format: {filename}")