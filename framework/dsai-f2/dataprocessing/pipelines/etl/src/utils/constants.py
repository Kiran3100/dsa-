"""
Global constants for the framework.
"""

# Layers
BRONZE_LAYER = "bronze"
SILVER_LAYER = "silver"

# Write Modes
WRITE_APPEND = "append"
WRITE_OVERWRITE = "overwrite"
WRITE_MERGE = "merge"

# Config Keys
CONFIG_SPARK = "spark"
CONFIG_STORAGE = "storage"
CONFIG_RETRY = "retry"
CONFIG_TELEMETRY = "telemetry"

# Job Config Keys
JOB_NAME = "job_name"
JOB_SOURCE_CONFIG = "source_config"
JOB_PIPELINE_CONFIG = "pipeline_config"
JOB_WRITE_MODE = "write_mode"
JOB_PRIMARY_KEYS = "primary_keys"

# Telemetry
METRIC_ROWS_IN = "rows_in"
METRIC_ROWS_OUT = "rows_out"
METRIC_DURATION = "duration_ms"
METRIC_STATUS = "status"

# Status
STATUS_SUCCESS = "SUCCESS"
STATUS_FAILED = "FAILED"
STATUS_RUNNING = "RUNNING"
STATUS_SKIPPED = "SKIPPED"
