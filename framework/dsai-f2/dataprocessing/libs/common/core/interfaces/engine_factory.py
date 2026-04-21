"""
Factory for instantiating compute engines
"""
from typing import Dict, Any, Type
from common.core.interfaces.base_engine import IDataEngine


class EngineFactory:
    """
    Factory pattern for engine creation.
    Supports registration of new engine types at runtime.
    """
    
    _registry: Dict[str, Type[IDataEngine]] = {}
    
    @classmethod
    def register(cls, engine_type: str, engine_class: Type[IDataEngine]) -> None:
        """
        Register a new engine type.
        
        Args:
            engine_type: Identifier for the engine (e.g., 'spark', 'ray')
            engine_class: Class implementing IDataEngine
        """
        if engine_type in cls._registry:
            raise ValueError(f"Engine type '{engine_type}' already registered")
        cls._registry[engine_type] = engine_class
    
    @classmethod
    def create(cls, engine_type: str, config: Dict[str, Any]) -> IDataEngine:
        """
        Create an engine instance.
        
        Args:
            engine_type: Type of engine to create
            config: Engine configuration
            
        Returns:
            Initialized engine instance
            
        Raises:
            ValueError: If engine type not registered
        """
        if engine_type not in cls._registry:
            raise ValueError(
                f"Unknown engine type: {engine_type}. "
                f"Available: {list(cls._registry.keys())}"
            )
        
        engine = cls._registry[engine_type](config)
        engine.initialize()
        return engine
    
    @classmethod
    def list_engines(cls) -> list:
        """
        List all registered engine types.
        
        Returns:
            List of engine type names
        """
        return list(cls._registry.keys())
    
    @classmethod
    def unregister(cls, engine_type: str) -> None:
        """
        Remove an engine from registry (mainly for testing).
        
        Args:
            engine_type: Engine type to remove
        """
        if engine_type in cls._registry:
            del cls._registry[engine_type]