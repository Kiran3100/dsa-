"""
Core abstraction layer for Universal AI Data Framework
"""
from .base_engine import IDataEngine
from .base_connector import IBaseConnector
from .base_plugin import IBaseComponent
from .engine_factory import EngineFactory
from .pipeline_manager import PipelineChainBuilder
from .job_context import JobContext, JobType, SourceType

__all__ = [
    'IDataEngine',
    'IBaseConnector',
    'IBaseComponent',
    'EngineFactory',
    'PipelineChainBuilder',
    'JobContext',
    'JobType',
    'SourceType',
    'ConnectionFactory',  # available but loaded lazily via __getattr__
]

def __getattr__(name: str):
    """
    Lazy-load heavyweight members that pull in optional dependencies
    (requests, etc.) only when they are actually accessed.
    """
    if name == "ConnectionFactory":
        from .connection_factory import ConnectionFactory
        return ConnectionFactory
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
