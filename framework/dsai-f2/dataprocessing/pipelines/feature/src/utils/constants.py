class FrameworkConstants:
    """
    Global constants to avoid hardcoding strings throughout the framework.
    """
    # Environment names
    ENV_DEV = "dev"
    ENV_PROD = "prod"
    ENV_QA = "qa"

    # Default Column Names for Feature Engineering
    PRIMARY_KEY = "sku_id"
    TIMESTAMP_COL = "event_timestamp"
    
    # Path Patterns (Where YAMLs live)
    CONFIG_BASE_PATH = "config/"
    JOBS_PATH = "config/jobs/"
    
    # Error Policies
    POLICY_STOP = "stop_job"
    POLICY_SKIP = "skip_and_log"