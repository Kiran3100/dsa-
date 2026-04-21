from ..utils.logger import get_logger

logger = get_logger("StageRegistry")

class StageRegistry:
    """
    A central registry to keep track of all available Stage/Processor classes.
    """
    _registry = {}

    @classmethod
    def register(cls, name):
        """
        Decorator to register a Stage class with a unique name.
        Usage: @StageRegistry.register("pii_masking")
        """
        def decorator(subclass):
            print(f">>> DEBUG REGISTERING: '{name}' -> {subclass.__name__}")
            if name in cls._registry:
                logger.warning(f"⚠️ Overwriting existing stage: {name}")
                print(f">>> WARNING OVERWRITING: '{name}'")
            cls._registry[name] = subclass
            logger.debug(f"Registered stage: {name} -> {subclass.__name__}")
            return subclass
        return decorator

    @classmethod
    def get_stage_class(cls, name):
        """Retrieve a class by its registered name."""
        print(f">>> DEBUG REQUESTING: '{name}'. Available keys: {list(cls._registry.keys())}")
        stage_class = cls._registry.get(name)
        if not stage_class:
            print(f">>> DEBUG ERROR: keys available were: {list(cls._registry.keys())}")
            raise ValueError(f"❌ Stage '{name}' not found in registry. "
                             f"Ensure the processor is imported and @registered.")
        return stage_class