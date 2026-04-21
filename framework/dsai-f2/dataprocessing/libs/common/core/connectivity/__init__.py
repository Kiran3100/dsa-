"""
Core abstraction layer for Universal AI Data Framework

Connection classes are lazy-loaded so that optional dependencies (requests,
JDBC drivers, etc.) are only imported when the connection type is actually used.
"""

__all__ = [
    "RESTConnection",
    "JDBCConnection",
    "S3AConnection",
    "IConnection",
]

def __getattr__(name: str):
    if name == "RESTConnection":
        from common.core.connectivity.rest_connection import RESTConnection
        return RESTConnection
    if name == "JDBCConnection":
        from common.core.connectivity.jdbc_connection import JDBCConnection
        return JDBCConnection
    if name == "S3AConnection":
        from common.core.connectivity.s3a_connection import S3AConnection
        return S3AConnection
    if name == "IConnection":
        from common.core.connectivity.base_connection import IConnection
        return IConnection
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
