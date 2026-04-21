"""
Inbound Data Receiver Layer
This module provides the interface for external systems to push data into the framework.

Note: Uses lazy imports to avoid circular dependencies and heavy imports at module level.
"""

# Always available - lightweight models
from .models import InboundRequest, InboundResponse, InboundStatus, FileInboundRequest
from .validation import InboundValidator

# Lazy imports for heavier components
def get_data_receiver():
    """Lazy import of DataReceiver to avoid heavy dependencies"""
    from .data_receiver import DataReceiver, ReceiverConfig
    return DataReceiver, ReceiverConfig

__all__ = [
    "InboundRequest",
    "InboundResponse",
    "InboundStatus",
    "FileInboundRequest",
    "InboundValidator",
    "get_data_receiver",
]

def __getattr__(name):
    if name == "DataReceiver":
        from .data_receiver import DataReceiver
        return DataReceiver
    elif name == "ReceiverConfig":
        from .data_receiver import ReceiverConfig
        return ReceiverConfig
    raise AttributeError(f"module '{__name__}' has no attribute '{name}'")
