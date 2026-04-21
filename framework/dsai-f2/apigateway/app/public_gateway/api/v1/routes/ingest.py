"""
Public ingest routes — SQLAlchemy ORM.
"""
import json
from typing import List, Optional

from fastapi import APIRouter, UploadFile, Form, Request, Depends
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.auth.dependencies import validate_public_request
from app.public_gateway.api.v1.services.ingest_service import process_ingest

router = APIRouter()


@router.post("/process")
async def process_input(
    request:  Request,
    payload:  str                        = Form(...),
    files:    Optional[List[UploadFile]] = Form(None),
    identity: dict                       = Depends(validate_public_request),
    db:       Session                    = Depends(get_db),
):
    """
    Main public ingest endpoint.
    - validate_public_request: validates tenant + user + API key from payload
    - db: SQLAlchemy session injected via Depends
    - Uploads files, publishes to Kafka, waits for Flink response

    Postman — Body → form-data:
        payload  (Text) → JSON string
        files    (File) → file 1
        files    (File) → file 2  (repeat key for multiple files)
    """
    parsed_payload = json.loads(payload)
    return await process_ingest(
        request  = request,
        payload  = parsed_payload,
        identity = identity,
        db       = db,
        files    = files,
    )


@router.post("/query")
async def query_only(
    request:  Request,
    payload:  str     = Form(...),
    identity: dict    = Depends(validate_public_request),
    db:       Session = Depends(get_db),
):
    """Text-only query — no file upload."""
    parsed_payload = json.loads(payload)
    return await process_ingest(
        request  = request,
        payload  = parsed_payload,
        identity = identity,
        db       = db,
        files    = None,
    )