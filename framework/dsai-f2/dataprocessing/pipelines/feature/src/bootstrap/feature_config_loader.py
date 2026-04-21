import yaml
import os

from src.utils.logger import Logger
from src.utils.exceptions import ConfigNotFoundError


class FeatureConfigLoader:
    """
    Enterprise Configuration Loader

    Supports dual config roots:
        1. feature/config  (feature-specific configs)
        2. etl/config      (shared environment configs)

    Merge Order (Low → High Priority):
        Base
        → Environment
        → Store
        → Pipeline Template
        → Job Overrides
    """

    # -----------------------------------------------------
    # Resolve Config Roots
    # -----------------------------------------------------
    @staticmethod
    def _resolve_config_roots():
        """
        Determine both feature and etl config directories dynamically.
        """

        current_dir = os.path.dirname(os.path.abspath(__file__))

        # Navigate to pipelines/
        pipelines_root = os.path.abspath(
            os.path.join(current_dir, "..", "..", "..")
        )

        feature_config_root = os.path.join(pipelines_root, "feature", "config")
        etl_config_root = os.path.join(pipelines_root, "etl", "config")

        Logger.info(f"Feature config root: {feature_config_root}")
        Logger.info(f"ETL config root: {etl_config_root}")

        return [feature_config_root, etl_config_root]

    # -----------------------------------------------------
    # YAML Loader (Search Multiple Roots)
    # -----------------------------------------------------
    @classmethod
    def load_yaml(cls, relative_path: str) -> dict:
        """
        Search config file across all config roots.
        """

        for root in cls._resolve_config_roots():
            file_path = os.path.join(root, relative_path)

            if os.path.exists(file_path):
                Logger.info(f"Loading config: {file_path}")

                with open(file_path, "r", encoding="utf-8") as stream:
                    try:
                        return yaml.safe_load(stream) or {}
                    except yaml.YAMLError as exc:
                        Logger.error(f"Error parsing YAML file {file_path}: {exc}")
                        raise

        Logger.error(f"❌ Config file not found in any config root: {relative_path}")
        raise ConfigNotFoundError(f"Missing config: {relative_path}")

    # -----------------------------------------------------
    # Deep Merge
    # -----------------------------------------------------
    @staticmethod
    def _deep_merge(base: dict, override: dict) -> dict:
        for key, value in override.items():
            if isinstance(value, dict) and isinstance(base.get(key), dict):
                base[key] = FeatureConfigLoader._deep_merge(
                    base.get(key, {}), value
                )
            else:
                base[key] = value
        return base

    # -----------------------------------------------------
    # Master Config Builder
    # -----------------------------------------------------
    @classmethod
    def get_full_config(cls, job_name: str, env: str = "dev") -> dict:

        Logger.info(f"Loading configuration | Job: {job_name} | Env: {env}")

        # 1️⃣ Base Config
        master_config = cls.load_yaml("base_config.yaml")

        # 2️⃣ Environment Config
        env_cfg = cls.load_yaml(f"environments/{env}.yaml")
        master_config = cls._deep_merge(master_config, env_cfg)

        # 3️⃣ Store Config
        store_cfg = cls.load_yaml("store_configs/offline_store.yaml")
        master_config = cls._deep_merge(master_config, store_cfg)

        # 4️⃣ Job Config
        job_cfg = cls.load_yaml(f"jobs/{job_name}.yaml")

        # 5️⃣ Pipeline Template
        pipe_name = job_cfg.get("pipeline_template", "daily_feature_sync")
        pipe_cfg = cls.load_yaml(f"pipelines/{pipe_name}.yaml")

        master_config = cls._deep_merge(master_config, pipe_cfg)
        master_config = cls._deep_merge(master_config, job_cfg)

        Logger.info(f"✅ Successfully assembled configuration for {job_name}")

        return master_config