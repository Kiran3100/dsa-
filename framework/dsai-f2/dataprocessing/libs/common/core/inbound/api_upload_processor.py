"""
ApiUploadProcessor
------------------
FastAPI-based inbound interface for direct file or JSON uploads.
Acts as the REST Gateway for the DataReceiver.
"""

from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks, Form, Body
from typing import Optional, Dict, Any
import uvicorn
import shutil
import os
import tempfile
from datetime import datetime

from common.core.inbound.data_receiver import DataReceiver, ReceiverConfig
from common.core.inbound.models import InboundRequest, FileInboundRequest, InboundResponse, InboundStatus
import logging

logger = logging.getLogger(__name__)

class ApiUploadProcessor:
    """
    Exposes DataReceiver via REST endpoints (FastAPI).
    """

    def __init__(self, config: Optional[ReceiverConfig] = None):
        self.receiver = DataReceiver(config)
        self.app = FastAPI(title="dsai Ingestion Gateway", version="1.0")
        self._setup_routes()

    def _setup_routes(self):
        """Register API routes"""
        self.app.post("/ingest/json", response_model=InboundResponse)(self.ingest_json)
        self.app.post("/ingest/file", response_model=InboundResponse)(self.ingest_file)
        self.app.get("/health")(self.health_check)

    async def ingest_json(self, request: InboundRequest, background_tasks: BackgroundTasks) -> InboundResponse:
        """
        Endpoint for pushing structured JSON data.
        """
        try:
            # Delegate to DataReceiver
            # We can use background_tasks if we want async processing at the API layer
            # but DataReceiver already supports async/queueing via config.
            # sent to recieve to process
            response = self.receiver.receive(request)
            
            if response.is_error:
                raise HTTPException(status_code=400, detail=response.message)
            
            return response
            
        except Exception as e:
            logger.error(f"JSON ingestion error: {e}")
            raise HTTPException(status_code=500, detail=str(e))

    async def ingest_file(
        self, 
        file: UploadFile = File(...),
        domain_id: str = Form(...),
        source_id: str = Form(...),
        data_type: str = Form(...),
        format: str = Form(...),
        batch_id: Optional[str] = Form(None),
        metadata: Optional[str] = Form(None) # JSON string for metadata if needed
    ) -> InboundResponse:
        """
        Endpoint for uploading files.
        """
        temp_file_path = None
        try:
            # 1. Save file temporarily
            # In a real production scenario, might stream directly to object storage
            suffix = os.path.splitext(file.filename)[1]
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                shutil.copyfileobj(file.file, tmp)
                temp_file_path = tmp.name

            # 2. Construct Request
            # Note: We set payload to the file path to satisfy InboundRequest validation (payload cannot be None)
            file_request = FileInboundRequest(
                domain_id=domain_id,
                source_id=source_id,
                data_type=data_type,
                format=format,
                payload=temp_file_path, 
                batch_id=batch_id,
                file_name=file.filename,
                file_size=os.path.getsize(temp_file_path),
                file_path=temp_file_path,
                mime_type=file.content_type
            )

            # 3. Delegate to DataReceiver
            response = self.receiver.receive_file(file_request)

            if response.is_error:
                # Cleanup if rejected
                if os.path.exists(temp_file_path):
                    os.remove(temp_file_path)
                raise HTTPException(status_code=400, detail=response.message)

            return response

        except Exception as e:
            # Cleanup on error
            if temp_file_path and os.path.exists(temp_file_path):
                os.remove(temp_file_path)
            logger.error(f"File ingestion error: {e}")
            raise HTTPException(status_code=500, detail=str(e))

    async def health_check(self):
        return {"status": "ok", "timestamp": datetime.utcnow()}

    def run(self, host="0.0.0.0", port=8000):
        """Run the API server"""
        uvicorn.run(self.app, host=host, port=port)

# Entry point for testing
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    processor = ApiUploadProcessor()
    processor.run()
