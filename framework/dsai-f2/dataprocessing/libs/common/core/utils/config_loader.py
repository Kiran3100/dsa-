import yaml
import os
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

# ── Anchor: config_loader.py lives at common/core/utils/config_loader.py
# Go up 3 levels → common/core/utils/ → common/core/ → common/
COMMON_DIR = os.path.abspath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "../..")
)

class ConfigLoader:
    """
    Utility class to load and parse YAML configurations.
    Supports environment variable substitution for secrets.
    """

    @staticmethod
    def load_yaml(file_path: str) -> Dict[str, Any]:
        """
        Loads a YAML file and returns a dictionary.
        Accepts both absolute paths and paths relative to common/.

        Args:
            file_path: Absolute or common/-relative path to the YAML file.

        Returns:
            Dict containing configuration.
        """
        # Auto-resolve relative paths against COMMON_DIR
        if not os.path.isabs(file_path):
            resolved_path = os.path.join(COMMON_DIR, file_path)
            logger.debug(f"Relative path '{file_path}' resolved to '{resolved_path}'")
        else:
            resolved_path = file_path

        if not os.path.exists(resolved_path):
            raise FileNotFoundError(
                f"Configuration file not found: {resolved_path}\n"
                f"  COMMON_DIR: {COMMON_DIR}\n"
                f"  Original path passed: {file_path}\n"
                f"  CWD: {os.getcwd()}"
            )

        try:
            with open(resolved_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
                logger.debug(f"Successfully loaded config from: {resolved_path}")
                return config or {}
        except yaml.YAMLError as e:
            logger.error(f"Error parsing YAML file {resolved_path}: {e}")
            raise

    @staticmethod
    def resolve_path(relative_to_common: str) -> str:
        """
        Resolves a path relative to the common/ directory to an absolute path.

        Args:
            relative_to_common: Path relative to common/ directory.
                e.g. "config/engine/spark_config.yml"

        Returns:
            Absolute path string.

        Raises:
            FileNotFoundError: If the resolved path does not exist.
        """
        full_path = os.path.join(COMMON_DIR, relative_to_common)
        if not os.path.exists(full_path):
            raise FileNotFoundError(
                f"File not found: {full_path}\n"
                f"  COMMON_DIR: {COMMON_DIR}\n"
                f"  Relative path: {relative_to_common}"
            )
        return full_path

    @staticmethod
    def get_spark_config(config_dir: Optional[str] = None) -> Dict[str, Any]:
        """
        Loads spark config from standard location.
        If config_dir is not provided, resolves from COMMON_DIR automatically.

        Args:
            config_dir: Optional base directory. Defaults to COMMON_DIR/config.

        Returns:
            Dict containing spark configuration.
        """
        if config_dir:
            config_path = os.path.join(config_dir, "engine", "spark_config.yml")
        else:
            # Standard location: common/config/engine/spark_config.yml
            config_path = os.path.join(COMMON_DIR, "config", "engine", "spark_config.yml")

        logger.info(f"Loading spark config from: {config_path}")
        return ConfigLoader.load_yaml(config_path)

    @staticmethod
    def get_spark_config_path(config_dir: Optional[str] = None) -> str:
        """
        Returns the absolute path to spark_config.yml without loading it.
        Useful for passing to SparkEngine(config_path=...).

        Args:
            config_dir: Optional base directory. Defaults to COMMON_DIR/config.

        Returns:
            Absolute path string to spark_config.yml.
        """
        if config_dir:
            config_path = os.path.join(config_dir, "engine", "spark_config.yml")
        else:
            config_path = os.path.join(COMMON_DIR, "config", "engine", "spark_config.yml")

        if not os.path.exists(config_path):
            raise FileNotFoundError(
                f"spark_config.yml not found at: {config_path}\n"
                f"  COMMON_DIR: {COMMON_DIR}"
            )

        return config_path