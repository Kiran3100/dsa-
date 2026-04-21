"""
Immutable job context for end-to-end tracing
"""
from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import Dict, Any, Optional
import uuid

@dataclass(frozen=True)
class JobContext:
    """
    Immutable job identity shared across the entire framework.
    This is the "golden thread" for tracing execution.
    """
    
    job_id: str
    batch_id: str
    domain_id: str
    source_id: str
    
    # Payload and Configuration
    source_metadata: Dict[str, Any] = field(default_factory=dict)
    runtime_config: Dict[str, Any] = field(default_factory=dict)
    data: Any = None  # The moving payload (DataFrame, etc.)
    telemetry: Any = None # Telemetry handle
    
    job_type: str = "batch"
    source_type: str = "jdbc"
    engine_type: str = "spark"
    execution_mode: str = "local"
    
    started_at: datetime = field(default_factory=datetime.utcnow)
    
    trace_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    parent_job_id: Optional[str] = None
    user_id: Optional[str] = None
    
    data_date: Optional[str] = None
    watermark_column: Optional[str] = None
    watermark_value: Optional[str] = None
    
    config_version: str = "v1"
    
    retry_count: int = 0
    checkpoint_enabled: bool = True
    
    def with_retry(self) -> 'JobContext':
        """Create a new context for retry with incremented count"""
        return replace(
            self,
            job_id=str(uuid.uuid4()),
            retry_count=self.retry_count + 1
        )
        
    def with_data(self, data: Any) -> 'JobContext':
        """Return a new context with updated data payload"""
        return replace(self, data=data)
    
    def get_log_prefix(self) -> str:
        """Standardized log prefix"""
        return f"[{self.job_id}][{self.domain_id}][{self.source_id}]"

class JobType:
    BATCH = "batch"
    STREAMING = "streaming"

class SourceType:
    JDBC = "jdbc"
    API = "api"
    FILE = "file"
