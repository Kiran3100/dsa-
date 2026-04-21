"""
Vision/OCR Service
- Supports file upload and file path extraction
- Handles images, PDFs, and DOCX files
- Returns extracted text for Flink processing
"""
from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
import pytesseract
from PIL import Image
import io
from docx import Document
import fitz  # PyMuPDF
import logging
from pathlib import Path
import os

# ============ LOGGING SETUP ============
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - Vision - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI(title="Vision OCR Service")

# ============ PYDANTIC MODELS ============

class FlinkEvent(BaseModel):
    """Standard Flink Event model matching your system"""
    correlation_id: str
    user_id: str
    raw_query: str
    user_roles: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    file_path: Optional[str] = None  # Added for vision service


class VisionRequest(BaseModel):
    """Request model for file path extraction"""
    correlation_id: str
    user_id: str
    raw_query: str
    user_roles: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)
    file_path: str  # Required for path-based extraction


class VisionResponse(BaseModel):
    """Response model with extracted text"""
    correlation_id: str
    extracted_text: str
    file_name: str
    file_type: str
    char_count: int
    success: bool = True
    error: Optional[str] = None


# ============ HELPER FUNCTIONS ============

def extract_text_from_image(image: Image.Image) -> str:
    """Extract text from PIL Image using Tesseract OCR"""
    try:
        text = pytesseract.image_to_string(image)
        return text.strip()
    except Exception as e:
        logger.error(f"OCR error: {e}")
        raise


def extract_text_from_pdf(contents: bytes) -> str:
    """Extract text from PDF (with OCR fallback for images)"""
    pdf_text = []
    pdf_doc = fitz.open(stream=contents, filetype="pdf")
    
    for page_num in range(len(pdf_doc)):
        page = pdf_doc.load_page(page_num)
        page_text = page.get_text("text")
        
        if not page_text.strip():  # Text is image-based
            logger.info(f"Page {page_num + 1}: Applying OCR to images")
            for img_index, img in enumerate(page.get_images(full=True)):
                xref = img[0]
                base_image = pdf_doc.extract_image(xref)
                image_bytes = base_image["image"]
                image = Image.open(io.BytesIO(image_bytes))
                ocr_text = pytesseract.image_to_string(image)
                pdf_text.append(ocr_text)
        else:
            pdf_text.append(page_text)
    
    return "\n".join(pdf_text).strip()


def extract_text_from_docx(contents: bytes) -> str:
    """Extract text from DOCX file"""
    doc = Document(io.BytesIO(contents))
    doc_text = [p.text for p in doc.paragraphs]
    return "\n".join(doc_text).strip()


def extract_text_from_file(file_path: str) -> tuple[str, str]:
    """
    Extract text from file path
    Returns: (extracted_text, file_type)
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")
    
    file_path_lower = file_path.lower()
    
    # Read file contents
    with open(file_path, 'rb') as f:
        contents = f.read()
    
    # -------------------------------
    # 1️⃣ Image files (jpg/png/jpeg)
    # -------------------------------
    if file_path_lower.endswith((".png", ".jpg", ".jpeg")):
        logger.info(f"Processing image: {file_path}")
        image = Image.open(io.BytesIO(contents))
        text = extract_text_from_image(image)
        return text, "image"
    
    # -------------------------------
    # 2️⃣ PDF files
    # -------------------------------
    elif file_path_lower.endswith(".pdf"):
        logger.info(f"Processing PDF: {file_path}")
        text = extract_text_from_pdf(contents)
        return text, "pdf"
    
    # -------------------------------
    # 3️⃣ DOCX files
    # -------------------------------
    elif file_path_lower.endswith(".docx"):
        logger.info(f"Processing DOCX: {file_path}")
        text = extract_text_from_docx(contents)
        return text, "docx"
    
    else:
        raise ValueError(f"Unsupported file format: {file_path}")


# ============ API ENDPOINTS ============

@app.post("/extract-text")
async def extract_text_upload(file: UploadFile = File(...)):
    """
    Original endpoint: Extract text from uploaded file
    Supports: images (jpg/png/jpeg), PDF, DOCX
    """
    try:
        filename = file.filename.lower()
        contents = await file.read()
        text = ""
        file_type = ""

        # -------------------------------
        # 1️⃣ Image files (jpg/png/jpeg)
        # -------------------------------
        if filename.endswith((".png", ".jpg", ".jpeg")):
            logger.info(f"Processing uploaded image: {file.filename}")
            image = Image.open(io.BytesIO(contents))
            text = extract_text_from_image(image)
            file_type = "image"

        # -------------------------------
        # 2️⃣ PDF files
        # -------------------------------
        elif filename.endswith(".pdf"):
            logger.info(f"Processing uploaded PDF: {file.filename}")
            text = extract_text_from_pdf(contents)
            file_type = "pdf"

        # -------------------------------
        # 3️⃣ DOCX files
        # -------------------------------
        elif filename.endswith(".docx"):
            logger.info(f"Processing uploaded DOCX: {file.filename}")
            text = extract_text_from_docx(contents)
            file_type = "docx"

        else:
            return JSONResponse(
                {"error": "Unsupported file format. Please upload image, PDF, or DOCX."},
                status_code=400
            )

        logger.info(f"✅ Extracted {len(text)} characters from {file.filename}")
        
        return {
            "filename": file.filename,
            "extracted_text": text,
            "file_type": file_type,
            "char_count": len(text)
        }

    except Exception as e:
        logger.error(f"❌ Error processing upload: {e}")
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/extract-from-file", response_model=VisionResponse)
async def extract_text_from_path(request: VisionRequest):
    """
    New endpoint for Flink integration: Extract text from file path
    Accepts FlinkEvent-like payload with file_path
    """
    try:
        logger.info("="*70)
        logger.info(f"🔍 Vision extraction request")
        logger.info(f"📨 Correlation ID: {request.correlation_id}")
        logger.info(f"📁 File path: {request.file_path}")
        
        if not request.file_path:
            raise HTTPException(status_code=400, detail="file_path is required")
        
        # Extract text from file path
        extracted_text, file_type = extract_text_from_file(request.file_path)
        
        # Get file name
        file_name = Path(request.file_path).name
        
        logger.info(f"✅ Extracted {len(extracted_text)} characters")
        logger.info(f"📄 File type: {file_type}")
        logger.info("="*70)
        
        return VisionResponse(
            correlation_id=request.correlation_id,
            extracted_text=extracted_text,
            file_name=file_name,
            file_type=file_type,
            char_count=len(extracted_text),
            success=True
        )
    
    except FileNotFoundError as e:
        logger.error(f"❌ File not found: {e}")
        return VisionResponse(
            correlation_id=request.correlation_id,
            extracted_text="",
            file_name="",
            file_type="",
            char_count=0,
            success=False,
            error=f"File not found: {str(e)}"
        )
    
    except ValueError as e:
        logger.error(f"❌ Unsupported format: {e}")
        return VisionResponse(
            correlation_id=request.correlation_id,
            extracted_text="",
            file_name="",
            file_type="",
            char_count=0,
            success=False,
            error=str(e)
        )
    
    except Exception as e:
        logger.error(f"❌ Processing error: {e}")
        import traceback
        logger.error(traceback.format_exc())
        
        return VisionResponse(
            correlation_id=request.correlation_id,
            extracted_text="",
            file_name="",
            file_type="",
            char_count=0,
            success=False,
            error=str(e)
        )


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "vision-ocr"}


# ============ MAIN ============
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8007)