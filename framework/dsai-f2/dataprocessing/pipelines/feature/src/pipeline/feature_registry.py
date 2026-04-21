import importlib
import pkgutil
from typing import Dict, Type

from src.utils.logger import Logger
from src.utils.exceptions import ProcessorRegistrationError


class FeatureRegistry:

    _registry: Dict[str, Type] = {}
    _discovered: bool = False

    @classmethod
    def register(cls, name: str):
        def decorator(subclass):
            cls._registry[name] = subclass
            Logger.info(f"✅ Registered Processor: {name}")
            return subclass
        return decorator

    @classmethod
    def get(cls, name: str):

        if not cls._discovered:
            cls.discover_processors()
            cls._discovered = True

        processor_class = cls._registry.get(name)

        if processor_class is None:
            raise ProcessorRegistrationError(
                f"No processor registered with name: '{name}'"
            )

        return processor_class

    @classmethod
    def discover_processors(cls):

        Logger.info("🔍 Auto-discovering processors...")

        package = importlib.import_module("src.processors")

        for _, module_name, _ in pkgutil.walk_packages(
            package.__path__,
            package.__name__ + "."
        ):
            try:
                importlib.import_module(module_name)
            except Exception as e:
                Logger.warning(f"⚠ Failed import: {module_name} → {e}")

        Logger.info("✅ Discovery complete.")