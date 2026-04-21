# src/feature_launcher.py

import sys
import os

# ✅ Ensure correct Python for Spark workers
os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable

import argparse
import yaml

# ── Path setup ─────────────────────────────────────────────
_feature_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_pipelines_root = os.path.dirname(_feature_root)
_dataprocessing_root = os.path.dirname(_pipelines_root)
_libs_path = os.path.join(_dataprocessing_root, "libs")
_common_path = os.path.join(_libs_path, "common")

os.environ["HADOOP_HOME"] = "C:/hadoop"
os.environ["PATH"] = "C:/hadoop/bin;" + os.environ.get("PATH", "")

for _p in (_feature_root, _libs_path, _dataprocessing_root, _common_path):
    if _p not in sys.path:
        sys.path.insert(0, _p)

if __package__ is None or __package__ == "":
    __package__ = "src"


# ──────────────────────────────────────────────────────────
# Load Spark defaults (SAFE)
# ──────────────────────────────────────────────────────────
def _load_spark_defaults_directly() -> dict:
    base_config_path = os.path.join(_feature_root, "config", "jobs", "base_config.yaml")

    if not os.path.exists(base_config_path):
        print(f"[Launcher] WARNING: {base_config_path} not found")
        return {}

    with open(base_config_path, "r", encoding="utf-8") as f:
        base_cfg = yaml.safe_load(f) or {}

    return base_cfg.get("spark_defaults", {})


_spark_defaults_from_base = _load_spark_defaults_directly()

# ── Imports ────────────────────────────────────────────────
from .bootstrap.feature_context import FeatureContext
from .utils.logger import Logger
from .utils.spark_builder import SparkBuilder

logger = Logger


class FeatureLauncher:

    def __init__(self):
        self.parser = argparse.ArgumentParser()
        self.parser.add_argument("--job", required=True)
        self.parser.add_argument("--env", required=True)
        self.parser.add_argument("--date", required=False)

    # ────────────────────────────────────────────────────────
    # PIPELINE LOADER (FIXED)
    # ────────────────────────────────────────────────────────
    def _load_pipeline_config(self, feature_config_root, job_config, assembled_config):

        pipeline_name = job_config.get("pipeline") or assembled_config.get("pipeline")

        logger.info(f"Pipeline requested: {pipeline_name}")

        if not pipeline_name:
            raise ValueError(
                "❌ No pipeline specified in job YAML.\n"
                "👉 Add: pipeline: pricing_feature_pipeline"
            )

        pipeline_yaml_path = os.path.join(
            feature_config_root, "pipelines", f"{pipeline_name}.yaml"
        )

        if not os.path.exists(pipeline_yaml_path):
            raise FileNotFoundError(f"Pipeline YAML not found: {pipeline_yaml_path}")

        logger.info(f"Loading pipeline config: {pipeline_yaml_path}")

        with open(pipeline_yaml_path, "r", encoding="utf-8") as f:
            pipeline_config = yaml.safe_load(f) or {}

        # ✅ ALWAYS override stages
        assembled_config["stages"] = pipeline_config.get("stages", [])

        # Merge stage params
        if "stage_params" in pipeline_config:
            merged = dict(pipeline_config["stage_params"])
            merged.update(assembled_config.get("stage_params", {}))
            assembled_config["stage_params"] = merged

        logger.info("Final stages loaded:")
        for i, s in enumerate(assembled_config.get("stages", []), 1):
            logger.info(f"  {i}. {s.get('name')} ({s.get('type')})")

        return assembled_config

    # ────────────────────────────────────────────────────────
    # MAIN RUN
    # ────────────────────────────────────────────────────────
    def run(self):
        args = self.parser.parse_args()

        try:
            logger.info(f"Launching job: {args.job}")

            context = FeatureContext(
                job_name=args.job,
                env=args.env,
                process_date=args.date
            )

            full_config = context.get_config()

            feature_config_root = full_config.get(
                "feature_config_root",
                os.path.join(_feature_root, "config"),
            )

            job_yaml_path = os.path.join(
                feature_config_root, "jobs", f"{args.job}.yaml"
            )

            job_config = {}
            if os.path.exists(job_yaml_path):
                with open(job_yaml_path, "r", encoding="utf-8") as f:
                    job_config = yaml.safe_load(f) or {}

            # ✅ Load pipeline correctly
            full_config = self._load_pipeline_config(
                feature_config_root, job_config, full_config
            )

            context._config = full_config

            # ────────────────────────────────────────────────
            # Spark Config
            # ────────────────────────────────────────────────
            spark_defaults = {
                "app_name": _spark_defaults_from_base.get("app_name", "DSAI_Feature_Job"),
                "master": _spark_defaults_from_base.get("master", "local[*]"),
                "log_level": _spark_defaults_from_base.get("log_level", "WARN"),
                "configs": dict(_spark_defaults_from_base.get("configs", {}))
            }

            # ✅ WINDOWS + PYTHON WORKER FIX
            spark_defaults["configs"].update({
                "spark.python.worker.reuse": "false",
                "spark.executorEnv.PYSPARK_PYTHON": sys.executable,
                "spark.driverEnv.PYSPARK_PYTHON": sys.executable,
                "spark.network.timeout": "600s",
                "spark.executor.heartbeatInterval": "60s"
            })

            spark = SparkBuilder.get_session(spark_defaults)
            context.set_spark(spark)

            # ────────────────────────────────────────────────
            # ✅ CRITICAL FIX: CHECKPOINT DIR
            # ────────────────────────────────────────────────
            checkpoint_path = "file:///C:/tmp/spark_checkpoints"

            os.makedirs("C:/tmp/spark_checkpoints", exist_ok=True)

            spark.sparkContext.setCheckpointDir(checkpoint_path)

            logger.info(f"✅ Checkpoint directory set: {checkpoint_path}")

            # ────────────────────────────────────────────────
            # Validate stages
            # ────────────────────────────────────────────────
            stages = full_config.get("stages", [])
            if not stages:
                raise ValueError("❌ No stages configured")

            # ────────────────────────────────────────────────
            # Execute
            # ────────────────────────────────────────────────
            from .pipeline.feature_executor import FeatureExecutor

            FeatureExecutor(context).execute(df=None)

            logger.info("✅ Job completed successfully")
            SparkBuilder.stop()

        except Exception as e:
            logger.error(f"❌ FAILURE: {str(e)}")
            raise


if __name__ == "__main__":
    FeatureLauncher().run()