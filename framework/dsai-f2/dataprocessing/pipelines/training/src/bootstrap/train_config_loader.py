import yaml
import os
from src.utils.logger import Logger

class TrainConfigLoader:
    @staticmethod
    def _deep_merge(base, override):
        """
        Recursively merges two dictionaries.
        """
        for key, value in override.items():
            if isinstance(value, dict) and key in base and isinstance(base[key], dict):
                TrainConfigLoader._deep_merge(base[key], value)
            else:
                base[key] = value
        return base

    @staticmethod
    def load_config(job_name, env):
        base_dir = "config"
        
        # 1. Load Universal Base Config (Framework Defaults)
        base_file = os.path.join(base_dir, "base_config.yaml")
        with open(base_file, 'r') as f:
            master_config = yaml.safe_load(f) or {}

        # 2. Merge Environment Config (Dev/QA/Prod Spark & Infrastructure)
        env_file = os.path.join(base_dir, "environments", f"{env}.yaml")
        if os.path.exists(env_file):
            with open(env_file, 'r') as f:
                env_config = yaml.safe_load(f) or {}
                master_config = TrainConfigLoader._deep_merge(master_config, env_config)

        # 3. Merge Job Specific Config (Input Paths & Pointers)
        job_file = os.path.join(base_dir, "jobs", f"{job_name}.yaml")
        with open(job_file, 'r') as f:
            job_config = yaml.safe_load(f) or {}
            master_config = TrainConfigLoader._deep_merge(master_config, job_config)

        # 4. Resolve & Merge Pipeline Flow (List of Processors)
        pipeline_path = master_config.get("pipeline_definition")
        if pipeline_path and os.path.exists(pipeline_path):
            with open(pipeline_path, 'r') as f:
                pipeline_config = yaml.safe_load(f) or {}
                master_config = TrainConfigLoader._deep_merge(master_config, pipeline_config)

        # 5. Resolve & Merge Model Hyperparameters (XGBoost/LGBM Params)
        model_path = master_config.get("model_definition")
        if model_path and os.path.exists(model_path):
            with open(model_path, 'r') as f:
                model_config = yaml.safe_load(f) or {}
                master_config = TrainConfigLoader._deep_merge(master_config, model_config)

        Logger.info(f"Successfully Orchestrated Master Config for {job_name}")
        return master_config