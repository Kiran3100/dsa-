"""
Inbound Data Models
Models for external systems to push data into the framework
"""

from dataclasses import dataclass, field
from typing import Any, Dict, Optional, List
from datetime import datetime
from enum import Enum
import uuid


class InboundStatus(str, Enum):
    """Status of inbound data processing"""
    RECEIVED = "received"
    VALIDATED = "validated"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    REJECTED = "rejected"


@dataclass
class InboundRequest:
    """
    Request model for external systems to push data into the framework.
    This is the contract that external APIs must follow.
    """
    
    # Required fields
    domain_id: str  
    source_id: str  
    data_type: str  
    format: str     
    payload: Any    
    
    # Optional metadata
    batch_id: Optional[str] = None
    job_type: str = "batch"
    source_type: str = "api"
    
    # Data lineage
    source_timestamp: Optional[datetime] = None
    data_date: Optional[str] = None
    
    # Additional metadata
    metadata: Dict[str, Any] = field(default_factory=dict)
    headers: Dict[str, str] = field(default_factory=dict)
    
    # Processing hints
    priority: int = 5  
    async_processing: bool = True
    
    # Validation
    schema_version: Optional[str] = None
    checksum: Optional[str] = None
    
    def __post_init__(self):
        """Auto-generate batch_id if not provided"""
        if not self.batch_id:
            self.batch_id = f"batch_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"
        
        if not self.source_timestamp:
            self.source_timestamp = datetime.utcnow()


@dataclass
class InboundResponse:
    """
    Response returned to external systems after data submission
    """
    
    # Status
    status: InboundStatus
    message: str
    
    # Tracking
    request_id: str
    job_id: Optional[str] = None
    trace_id: Optional[str] = None
    
    # Timestamps
    received_at: datetime = field(default_factory=datetime.utcnow)
    processed_at: Optional[datetime] = None
    
    # Validation results
    validation_errors: List[str] = field(default_factory=list)
    validation_warnings: List[str] = field(default_factory=list)
    
    # Additional info
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def is_success(self) -> bool:
        """Check if the request was successful"""
        return self.status in [InboundStatus.RECEIVED, InboundStatus.VALIDATED, InboundStatus.PROCESSING, InboundStatus.COMPLETED]
    
    @property
    def is_error(self) -> bool:
        """Check if there was an error"""
        return self.status in [InboundStatus.FAILED, InboundStatus.REJECTED]


@dataclass
class FileInboundRequest(InboundRequest):
    """
    Extended request for file-based data submissions
    """
    
    file_name: Optional[str] = None
    file_size: Optional[int] = None
    file_path: Optional[str] = None
    mime_type: Optional[str] = None
    encoding: str = "utf-8"
    
    # For chunked uploads
    chunk_index: Optional[int] = None
    total_chunks: Optional[int] = None
    upload_id: Optional[str] = None
