"""
Logging utility module with structured JSON logging support.
"""
import logging
import json
import sys
from datetime import datetime
from typing import Dict, Any, Optional

class JsonFormatter(logging.Formatter):
    """
    Formatter to output logs as JSON.
    """
    def format(self, record: logging.LogRecord) -> str:
        log_data = {
            "timestamp": datetime.fromtimestamp(record.created).isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
            "logger": record.name,
            "module": record.module
        }
        
        # Add extra fields if they exist
        if hasattr(record, "job_name"):
            log_data["job_name"] = record.job_name
        if hasattr(record, "stage_name"):
            log_data["stage_name"] = record.stage_name
        if hasattr(record, "metrics"):
            log_data["metrics"] = record.metrics
            
        return json.dumps(log_data)

def get_logger(name: str, level: str = "INFO") -> logging.Logger:
    """
    Get a configured logger instance.
    """
    logger = logging.getLogger(name)
    
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(JsonFormatter())
        logger.addHandler(handler)
        
    logger.setLevel(level)
    return logger

class StructuredLogger:
    """
    Wrapper to easily add structured context to logs.
    """
    def __init__(self, logger: logging.Logger, context: Dict[str, Any] = None):
        self.logger = logger
        self.context = context or {}

    def _log(self, level: int, msg: str, extra: Dict[str, Any] = None):
        combined_extra = {**self.context, **(extra or {})}
        self.logger.log(level, msg, extra=combined_extra)

    def info(self, msg: str, **kwargs):
        self._log(logging.INFO, msg, extra=kwargs)

    def error(self, msg: str, **kwargs):
        self._log(logging.ERROR, msg, extra=kwargs)

    def warning(self, msg: str, **kwargs):
        self._log(logging.WARNING, msg, extra=kwargs)
        
    def debug(self, msg: str, **kwargs):
        self._log(logging.DEBUG, msg, extra=kwargs)
