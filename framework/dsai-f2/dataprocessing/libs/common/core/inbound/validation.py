"""
Inbound Data Validation
Validates data received from external systems
"""

from typing import List, Dict, Any, Optional
import logging
from .models import InboundRequest, InboundStatus

logger = logging.getLogger(__name__)


class ValidationError(Exception):
    """Raised when validation fails"""
    pass


class InboundValidator:
    """
    Validates inbound data requests from external systems
    """
    
    VALID_DATA_TYPES = ["structured", "unstructured", "binary", "text", "image"]
    VALID_JOB_TYPES = ["batch", "streaming"]
    VALID_SOURCE_TYPES = ["api", "file", "jdbc"]
    
    def __init__(self, strict_mode: bool = True):
        """
        Args:
            strict_mode: If True, reject requests with any validation errors
        """
        self.strict_mode = strict_mode
    
    def validate(self, request: InboundRequest) -> tuple[bool, List[str], List[str]]:
        """
        Validate an inbound request
        
        Returns:
            (is_valid, errors, warnings)
        """
        errors = []
        warnings = []
        
        # Required field validation
        if not request.domain_id or not request.domain_id.strip():
            errors.append("domain_id is required and cannot be empty")
        
        if not request.source_id or not request.source_id.strip():
            errors.append("source_id is required and cannot be empty")
        
        if not request.data_type:
            errors.append("data_type is required")
        elif request.data_type not in self.VALID_DATA_TYPES:
            errors.append(f"Invalid data_type: {request.data_type}. Must be one of {self.VALID_DATA_TYPES}")
        
        if not request.format:
            errors.append("format is required")
        
        if request.payload is None:
            errors.append("payload cannot be None")
        
        # Type validation
        if request.job_type not in self.VALID_JOB_TYPES:
            errors.append(f"Invalid job_type: {request.job_type}. Must be one of {self.VALID_JOB_TYPES}")
        
        if request.source_type not in self.VALID_SOURCE_TYPES:
            errors.append(f"Invalid source_type: {request.source_type}. Must be one of {self.VALID_SOURCE_TYPES}")
        
        # Priority validation
        if not (1 <= request.priority <= 10):
            warnings.append(f"Priority {request.priority} is out of range [1-10]. Using default.")
        
        # Format-specific validation
        if request.data_type == "structured" and request.format not in ["json", "csv", "parquet", "avro"]:
            warnings.append(f"Format '{request.format}' is unusual for structured data")
        
        # Checksum validation
        if request.checksum and not self._validate_checksum(request):
            errors.append("Checksum validation failed")
        
        is_valid = len(errors) == 0 if self.strict_mode else True
        
        if errors:
            logger.warning(f"Validation errors for {request.source_id}: {errors}")
        if warnings:
            logger.info(f"Validation warnings for {request.source_id}: {warnings}")
        
        return is_valid, errors, warnings
    
    def _validate_checksum(self, request: InboundRequest) -> bool:
        """
        Validate checksum if provided
        TODO: Implement actual checksum validation
        """
        # Placeholder for checksum validation logic
        return True
    
    def validate_or_raise(self, request: InboundRequest) -> None:
        """
        Validate and raise exception if validation fails
        
        Raises:
            ValidationError: If validation fails
        """
        is_valid, errors, warnings = self.validate(request)
        
        if not is_valid:
            error_msg = f"Validation failed: {'; '.join(errors)}"
            raise ValidationError(error_msg)
