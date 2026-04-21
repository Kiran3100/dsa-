"""
Data Receiver - Core Framework Interface
This is the main entry point for external systems to push data into the framework.
"""

from typing import Dict, Any, Optional, Callable
from dataclasses import dataclass, field
import logging
import uuid
from datetime import datetime

from .models import InboundRequest, InboundResponse, InboundStatus, FileInboundRequest
from .validation import InboundValidator, ValidationError
# Import directly to avoid connection_factory dependency chain
from common.core.interfaces.job_context import JobContext, JobType, SourceType
from common.core.interfaces.data_envelope import DataEnvelope

logger = logging.getLogger(__name__)


@dataclass
class ReceiverConfig:
    """Configuration for the DataReceiver"""
    
    # Validation
    strict_validation: bool = True
    enable_checksum: bool = False
    
    # Processing
    auto_process: bool = True
    async_by_default: bool = True
    
    # Storage
    enable_persistence: bool = True
    storage_path: Optional[str] = None
    
    # Callbacks
    on_receive: Optional[Callable] = None
    on_validate: Optional[Callable] = None
    on_process: Optional[Callable] = None
    on_error: Optional[Callable] = None
    
    # Limits
    max_payload_size: int = 100 * 1024 * 1024  # 100MB default
    
    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)


class DataReceiver:
    """
    Main interface for external systems to push data into the framework.
    
    Usage Example:
        # Initialize receiver
        receiver = DataReceiver(config)
        
        # External API pushes data
        request = InboundRequest(
            domain_id="sales",
            source_id="external_crm",
            data_type="structured",
            format="json",
            payload={"customer_id": 123, "amount": 500}
        )
        
        # Framework receives and processes
        response = receiver.receive(request)
    """
    
    def __init__(self, config: Optional[ReceiverConfig] = None):
        """
        Initialize the data receiver
        
        Args:
            config: Configuration for the receiver
        """
        self.config = config or ReceiverConfig()
        self.validator = InboundValidator(strict_mode=self.config.strict_validation)
        
        logger.info("DataReceiver initialized")
    
    def receive(self, request: InboundRequest) -> InboundResponse:
        """
        Main entry point for receiving data from external systems.
        
        Args:
            request: The inbound data request
            
        Returns:
            InboundResponse with status and tracking information
        """
        request_id = str(uuid.uuid4())
        
        logger.info(f"[{request_id}] Receiving data from {request.source_id} for domain {request.domain_id}")
        
        try:
            # Step 1: Validate the request
            response = self._validate_request(request, request_id)
            if response.is_error:
                return response
            
            # Step 2: Create job context
            job_context = self._create_job_context(request)
            
            # Step 3: Create data envelope
            data_envelope = self._create_data_envelope(request)
            
            # Step 4: Process or queue for processing
            if self.config.auto_process:
                response = self._process_data(request, job_context, data_envelope, request_id)
            else:
                response = self._queue_data(request, job_context, data_envelope, request_id)
            
            # Callback
            if self.config.on_receive:
                self.config.on_receive(request, response)
            
            logger.info(f"[{request_id}] Data received successfully. Job ID: {response.job_id}")
            return response
            
        except ValidationError as e:
            logger.error(f"[{request_id}] Validation error: {e}")
            return self._create_error_response(
                request_id=request_id,
                status=InboundStatus.REJECTED,
                message=str(e),
                errors=[str(e)]
            )
        
        except Exception as e:
            logger.exception(f"[{request_id}] Unexpected error receiving data: {e}")
            
            if self.config.on_error:
                self.config.on_error(request, e)
            
            return self._create_error_response(
                request_id=request_id,
                status=InboundStatus.FAILED,
                message=f"Internal error: {str(e)}",
                errors=[str(e)]
            )
    
    def receive_file(self, file_request: FileInboundRequest) -> InboundResponse:
        """
        Specialized method for receiving file-based data
        
        Args:
            file_request: File-specific inbound request
            
        Returns:
            InboundResponse
        """
        logger.info(f"Receiving file: {file_request.file_name} from {file_request.source_id}")
        
        # Additional file-specific validation
        if file_request.file_size and file_request.file_size > self.config.max_payload_size:
            return self._create_error_response(
                request_id=str(uuid.uuid4()),
                status=InboundStatus.REJECTED,
                message=f"File size {file_request.file_size} exceeds maximum {self.config.max_payload_size}",
                errors=["File too large"]
            )
        
        # Use standard receive flow
        return self.receive(file_request)
    
    def _validate_request(self, request: InboundRequest, request_id: str) -> InboundResponse:
        """Validate the inbound request"""
        
        is_valid, errors, warnings = self.validator.validate(request)
        
        if self.config.on_validate:
            self.config.on_validate(request, is_valid, errors, warnings)
        
        if not is_valid:
            return self._create_error_response(
                request_id=request_id,
                status=InboundStatus.REJECTED,
                message="Validation failed",
                errors=errors,
                warnings=warnings
            )
        
        return InboundResponse(
            status=InboundStatus.VALIDATED,
            message="Validation successful",
            request_id=request_id,
            validation_warnings=warnings
        )
    
    def _create_job_context(self, request: InboundRequest) -> JobContext:
        """Create a JobContext from the inbound request"""
        
        return JobContext(
            job_id=str(uuid.uuid4()),
            batch_id=request.batch_id,
            domain_id=request.domain_id,
            source_id=request.source_id,
            job_type=request.job_type,
            source_type=request.source_type,
            engine_type="auto", 
            execution_mode="async" if request.async_processing else "sync",
            data_date=request.data_date,
            trace_id=str(uuid.uuid4()),
        )
    
    def _create_data_envelope(self, request: InboundRequest) -> DataEnvelope:
        """Create a DataEnvelope from the inbound request"""
        
        return DataEnvelope(
            payload=request.payload,
            data_type=request.data_type,
            format=request.format
        )
    
    def _process_data(
        self, 
        request: InboundRequest, 
        job_context: JobContext, 
        data_envelope: DataEnvelope,
        request_id: str
    ) -> InboundResponse:
        """
        Process the data immediately
        TODO: Integrate with pipeline manager
        """
        
        logger.info(f"[{request_id}] Processing data for job {job_context.job_id}")
        
        # Placeholder for actual processing logic
        # This would typically:
        # 1. Route to appropriate pipeline based on domain_id and data_type
        # 2. Execute transformations
        # 3. Store results
        
        if self.config.on_process:
            self.config.on_process(request, job_context, data_envelope)
        
        return InboundResponse(
            status=InboundStatus.PROCESSING,
            message="Data accepted and processing started",
            request_id=request_id,
            job_id=job_context.job_id,
            trace_id=job_context.trace_id,
            metadata={
                "domain_id": request.domain_id,
                "source_id": request.source_id,
                "batch_id": request.batch_id,
            }
        )
    
    def _queue_data(
        self, 
        request: InboundRequest, 
        job_context: JobContext, 
        data_envelope: DataEnvelope,
        request_id: str
    ) -> InboundResponse:
        """
        Queue the data for later processing
        TODO: Integrate with message queue
        """
        
        logger.info(f"[{request_id}] Queueing data for job {job_context.job_id}")
        
        return InboundResponse(
            status=InboundStatus.RECEIVED,
            message="Data queued for processing",
            request_id=request_id,
            job_id=job_context.job_id,
            trace_id=job_context.trace_id,
            metadata={
                "queued": True,
                "priority": request.priority,
            }
        )
    
    def _create_error_response(
        self,
        request_id: str,
        status: InboundStatus,
        message: str,
        errors: list = None,
        warnings: list = None
    ) -> InboundResponse:
        """Create an error response"""
        
        return InboundResponse(
            status=status,
            message=message,
            request_id=request_id,
            validation_errors=errors or [],
            validation_warnings=warnings or [],
        )
