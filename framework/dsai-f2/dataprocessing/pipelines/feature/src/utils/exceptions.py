class DSAIFeatureError(Exception):
    """
    Base Exception for the entire framework. 
    Every error we create will follow this parent.
    """
    pass

class ConfigNotFoundError(DSAIFeatureError):
    """
    Raised when the system looks for a YAML file 
    (like job or environment config) but cannot find it.
    """
    pass

class ProcessorRegistrationError(DSAIFeatureError):
    """
    Raised when a user tries to use a processor name in YAML 
    that hasn't been added to the @StageRegistry.
    """
    pass

class TransformationError(DSAIFeatureError):
    """
    Raised when the actual Spark code inside a 
    processor (like imputer or scaler) fails.
    """
    pass