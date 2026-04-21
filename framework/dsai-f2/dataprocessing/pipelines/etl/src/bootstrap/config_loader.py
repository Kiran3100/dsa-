import yaml
import os
from ..utils.logger import get_logger

logger = get_logger("ConfigLoader")

class ConfigLoader:
    def __init__(self, config_root="config"):
        """
        Initializes the loader with the root path of the configuration folder.
        """
        # Get the absolute path to the project root to ensure config is always found
        base_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
        self.config_root = os.path.join(base_dir, config_root)

    def _load_yaml(self, path):
        """Helper to read a YAML file and return a dictionary."""
        if not os.path.exists(path):
            logger.warning(f"⚠️ Configuration file not found: {path}")
            return {}
        with open(path, 'r') as stream:
            try:
                data = yaml.safe_load(stream)
                return data if data is not None else {}
            except yaml.YAMLError as exc:
                logger.error(f"❌ Error parsing YAML file {path}: {exc}")
                raise

    def _deep_merge(self, dict1, dict2):
        """
        Recursively merges dict2 into dict1.
        Keys in dict2 will override keys in dict1.
        """
        for key, value in dict2.items():
            if isinstance(value, dict) and key in dict1 and isinstance(dict1[key], dict):
                self._deep_merge(dict1[key], value)
            else:
                dict1[key] = value
        return dict1

    def load_config(self, env, job_key):
        """
        Assembles the final configuration dictionary by merging all layers.
        """
        logger.info(f"Assembling configuration layers for Job: {job_key} [{env}]")

        # 1. Start with Base Config (Global Defaults)
        base_path = os.path.join(self.config_root, "base_config.yaml")
        full_config = self._load_yaml(base_path)

        # 2. Merge Environment Config (dev, qa, prod)
        env_path = os.path.join(self.config_root, "environments", f"{env}.yaml")
        env_config = self._load_yaml(env_path)
        full_config = self._deep_merge(full_config, env_config)

        # 3. Load Job Config (This contains references to Pipeline and Source)
        job_file_path = os.path.join(self.config_root, "jobs", f"{job_key}.yaml")
        job_config = self._load_yaml(job_file_path)
        if not job_config:
            raise FileNotFoundError(f"Critical Error: Job configuration not found at {job_file_path}")

        # 4. Fetch and Merge Pipeline Pattern (e.g., structured_silver_pipeline)
        pipeline_info = job_config.get("pipeline")
        if pipeline_info and isinstance(pipeline_info, str):
            pipeline_path = os.path.join(self.config_root, "pipelines", f"{pipeline_info}.yaml")
            logger.debug(f"Loading Pipeline Pattern: {pipeline_info}")
            pipeline_config = self._load_yaml(pipeline_path)
            # Merge pipeline into full_config BEFORE merging job_config
            full_config = self._deep_merge(full_config, pipeline_config)

        # 5. Fetch and Merge Source Details (e.g., jdbc/mysql_erp)
        source_info = job_config.get("source", {})
        source_config_name = source_info.get("config_name")
        source_type = source_info.get("type")
        
        if source_config_name and source_type:
            source_path = os.path.join(self.config_root, "sources", source_type, f"{source_config_name}.yaml")
            logger.debug(f"Loading Source Connection: {source_type}/{source_config_name}")
            source_details = self._load_yaml(source_path)
            # Store source connection details in a dedicated key
            full_config['source_details'] = source_details

        # 6. FINAL MERGE: Job Config (Highest Priority)
        # This ensures job-level 'stage_overrides' and parameters win.
        full_config = self._deep_merge(full_config, job_config)
        
        # 7. Inject Run-time Metadata
        full_config['run_metadata'] = {
            'env': env,
            'job_path': job_key,
            'job_name': job_key.split('/')[-1],
            'pipeline_pattern': pipeline_info if isinstance(pipeline_info, str) else 'custom_pipeline'
        }

        logger.info(f"Configuration successfully assembled for {job_key}")
        return full_config