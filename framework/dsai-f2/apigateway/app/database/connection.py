"""
Configuration loader for database settings from YAML.
Supports multiple environments and database types.
"""
import yaml
import os
import re
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine.url import URL
from sqlalchemy.orm import sessionmaker, Session
from typing import Generator, Dict, Any
from app.utils.logger import get_logger
from app.config.settings import get_settings

# Load .env file to make environment variables available to os.getenv()
load_dotenv()

logger = get_logger(__name__)
settings = get_settings()


def _replace_env_variables(config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Replace environment variable placeholders in config
    Supports ${VAR_NAME} syntax
    
    Args:
        config: Configuration dictionary
    
    Returns:
        Configuration with replaced environment variables
    """
    def replace_value(value):
        if isinstance(value, str):
            # Replace ${VAR_NAME} with environment variable value
            pattern = r'\$\{([^}]+)\}'
            
            def replacer(match):
                var_name = match.group(1)
                env_value = os.getenv(var_name)
                if env_value is None:
                    raise ValueError(f"Environment variable '{var_name}' not found")
                return env_value
            
            return re.sub(pattern, replacer, value)
        elif isinstance(value, dict):
            return {k: replace_value(v) for k, v in value.items()}
        elif isinstance(value, list):
            return [replace_value(v) for v in value]
        else:
            return value
    
    return replace_value(config)


def load_config(env: str = None) -> Dict[str, Any]:
    """
    Load configuration from config.yml and replace environment variables
    
    Args:
        env: Environment name (e.g., 'development', 'staging', 'production')
             If None, uses settings.APP_ENV from .env
    
    Returns:
        Dictionary containing database configuration with environment variables replaced
    """
    if env is None:
        env = settings.APP_ENV
    
    config_path = Path(__file__).parent.parent / "config" / "config.yml"
    
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")
    
    with open(config_path, "r") as file:
        full_config = yaml.safe_load(file)
    
    if env not in full_config:
        raise ValueError(f"Environment '{env}' not found in config.yml")
    
    config = full_config.get(env)
    
    # Replace environment variable placeholders
    config = _replace_env_variables(config)
    
    logger.info(f"Loaded configuration for environment: {env}")
    
    return config


class DatabaseConnection:
    """
    Database connection manager using SQLAlchemy.
    Reads configuration from config.yml based on APP_ENV in .env
    """

    def __init__(self, env: str = None):
        """
        Initialize database connection
        
        Args:
            env: Environment name from config.yml (optional, uses settings.APP_ENV if None)
        
        Pool configuration is loaded from environment variables:
            DB_POOL_SIZE: Database connection pool size (default: 10)
            DB_MAX_OVERFLOW: Max overflow connections (default: 20)
            DB_POOL_TIMEOUT: Pool timeout in seconds (default: 30)
            DB_POOL_RECYCLE: Recycle connections after N seconds (default: 1800)
        """
        self.env = env or settings.APP_ENV
        self.config = load_config(self.env)
        self.db_settings = self.config["database"]
        
        # Read pool configuration from environment variables
        pool_size = int(os.getenv("DB_POOL_SIZE", "10"))
        max_overflow = int(os.getenv("DB_MAX_OVERFLOW", "20"))
        pool_timeout = int(os.getenv("DB_POOL_TIMEOUT", "30"))
        pool_recycle = int(os.getenv("DB_POOL_RECYCLE", "1800"))
        
        # Build SQLAlchemy URL
        self.database_url = self._build_database_url()
        
        # Create engine
        self._engine = create_engine(
            self.database_url,
            pool_size    = pool_size,
            max_overflow = max_overflow,
            pool_timeout = pool_timeout,
            pool_recycle = pool_recycle,
            echo         = settings.DEBUG,
        )
        
        self._session_factory = sessionmaker(
            bind       = self._engine,
            autocommit = False,
            autoflush  = False,
        )
        
        logger.info(f"Database connection ready for {self.env}: {self.database_url}")

    def _build_database_url(self) -> URL:
        """
        Build SQLAlchemy URL from config dictionary
        
        Returns:
            SQLAlchemy URL object
        """
        settings = self.db_settings
        
        # Handle SQLite separately (file-based, no host/port)
        if settings["drivername"] == "sqlite":
            return URL.create(
                drivername=settings["drivername"],
                database=settings["database"]
            )
        
        # Build URL for other databases
        url = URL.create(
            drivername=settings["drivername"],
            username=settings.get("username"),
            password=settings.get("password"),
            host=settings.get("host"),
            port=settings.get("port"),
            database=settings.get("database"),
        )
        
        # Add query parameters if present (e.g., SQL Server driver)
        if "query" in settings:
            url = url.update_query_string(
                **{k: v for k, v in settings["query"].items()}
            )
        
        return url

    def get_engine(self):
        """Get SQLAlchemy engine"""
        return self._engine

    def get_session_factory(self):
        """Get session factory"""
        return self._session_factory

    def get_db(self) -> Generator[Session, None, None]:
        """
        Get database session (for FastAPI Depends)
        
        Yields:
            SQLAlchemy Session
        """
        db = self._session_factory()
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()


# ── Singleton ──
_instance: DatabaseConnection | None = None

def get_database(env: str = None) -> DatabaseConnection:
    """
    Get or create database connection singleton
    
    Args:
        env: Environment name (optional, uses APP_ENV if not provided)
    
    Returns:
        DatabaseConnection instance
    """
    global _instance
    if _instance is None:
        _instance = DatabaseConnection(env=env)
    return _instance


def get_db() -> Generator[Session, None, None]:
    """FastAPI Depends() shortcut for database session"""
    yield from get_database().get_db()