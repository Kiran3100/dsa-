"""
Custom exceptions for the framework.
"""

class FrameworkException(Exception):
    """Base class for framework exceptions."""
    pass

class ConfigurationException(FrameworkException):
    """Raised when there is a configuration error."""
    pass

class StageExecutionException(FrameworkException):
    """Raised when a stage fails to execute."""
    pass

class DataSourceException(FrameworkException):
    """Raised when data source interaction fails."""
    pass

class DataValidationException(FrameworkException):
    """Raised when data validation fails."""
    pass
