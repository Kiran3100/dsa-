"""
ETL Framework Launcher
----------------------
Purpose: Entry point to trigger Spark jobs using dynamic configurations.
Usage: python etl_launcher.py --env dev --job client_a/orders_silver_job
"""

import argparse
import sys
sys.setrecursionlimit(10000)

import importlib
import os
import traceback
from dotenv import load_dotenv
from pathlib import Path

# Load .env from framework root
env_path = Path(__file__).resolve().parents[3] / ".env"
load_dotenv(env_path)
# ── Path bootstrap ────────────────────────────────────────────────────────────
# When run as `python src/etl_launcher.py`, Python has no parent-package context.
# We detect that, inject both the etl/ root (so `src.*` resolves) and
# the libs/ root (so `common.*` resolves), then set __package__ = "src"
# so that relative imports like `from .bootstrap...` work correctly.
# This block is a no-op when run via `python -m src.etl_launcher`.
if __package__ is None or __package__ == "":
    # etl/ directory  (parent of src/)
    _etl_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    # dataprocessing/ directory  (parent of pipelines/ and libs/)
    _dataprocessing_root = os.path.dirname(os.path.dirname(_etl_root))
    # libs/ directory  → exposes the `common` package
    _libs_path = os.path.join(_dataprocessing_root, "libs")

    for _p in (_etl_root, _libs_path):
        if _p not in sys.path:
            sys.path.insert(0, _p)

    __package__ = "src"

from .bootstrap.config_loader import ConfigLoader          # noqa: E402
from .bootstrap.runtime_context import RuntimeContext      # noqa: E402
from .orchestration.execution_tracker import ExecutionTracker  # noqa: E402
from .orchestration.metadata_store import MetadataStore    # noqa: E402
from .pipeline.pipeline_builder import PipelineBuilder     # noqa: E402
from .utils.logger import get_logger                       # noqa: E402
from common.core.interfaces.job_context import JobContext  # noqa: E402
from common.engine.implementations.spark.spark_engine import SparkEngine
from common.core.utils.config_loader import ConfigLoader as CommonConfigLoader

# Initialize Logger
logger = get_logger("ETL_Launcher")

# =============================================================
# Replace your existing load_processors() in etl_launcher.py
# with this version.
#
# The key change: failed imports now log at ERROR level (not debug),
# so you can see exactly which file failed and why when a stage
# doesn't register.
# =============================================================

def load_processors():
    """
    Dynamically discovers and imports all processors (Generic & Custom).
    This ensures all Stage classes are registered in the StageRegistry
    before the PipelineBuilder starts.
    """
    base_path       = os.path.dirname(__file__)           # src/
    processors_path = os.path.join(base_path, "processors")

    logger.info("Discovering and registering processors...")

    failed_imports  = []
    success_imports = []

    for root, _, files in os.walk(processors_path):
        for file in files:
            if file.endswith(".py") and not file.startswith("__"):
                rel_path    = os.path.relpath(os.path.join(root, file), base_path)
                module_name = "src." + rel_path.replace(os.path.sep, ".").replace(".py", "")

                try:
                    importlib.import_module(module_name)
                    success_imports.append(module_name)
                    logger.debug(f"Registered: {module_name}")
                except Exception as e:
                    # Log at ERROR level so you always see failures
                    logger.error(
                        f"IMPORT FAILED: {module_name}\n"
                        f"  Error: {type(e).__name__}: {e}"
                    )
                    failed_imports.append((module_name, str(e)))

    logger.info(f"Processor discovery complete: "
                f"{len(success_imports)} loaded, "
                f"{len(failed_imports)} failed.")

    if failed_imports:
        logger.error("Failed imports (stages in these files will NOT be available):")
        for module, err in failed_imports:
            logger.error(f"  - {module}: {err}")

def main():
    # 1. Parse Command Line Arguments
    parser = argparse.ArgumentParser(description="Spark ETL Framework Launcher")
    
    parser.add_argument("--env", 
                        required=True, 
                        choices=['dev', 'qa', 'prod'], 
                        help="Target environment (dev, qa, or prod)")
    
    parser.add_argument("--job", 
                        required=True, 
                        dest="job_path",
                        help="Relative path to the job YAML file (e.g., 'ecommerce/order_job')")

    args = parser.parse_args()
    
    # Normalize job key (strip extension if provided by mistake)
    job_key = args.job_path.replace(".yaml", "").replace(".yml", "")
    
    
    logger.info("="*60)
    logger.info(f"STARTING JOB: {job_key} | ENV: {args.env.upper()}")
    logger.info("="*60)

    try:
        # 2. Dynamic Registration
        # Loads all processors so they register themselves with the framework
        load_processors()

        # 3. Build Full Configuration
        # Merges Base + Env + Source + Pipeline + Job (with Overrides)
        logger.info("Loading and merging configurations...")
        config_loader = ConfigLoader() 
        full_config = config_loader.load_config(args.env, job_key)
        print(full_config,"full config ")

        job_context = JobContext(
            job_id=full_config["run_metadata"].get("job_id", job_key),
            batch_id="batch_001",
            domain_id=full_config.get("domain", "default"),
            source_id=full_config.get("source", {}).get("config_name", "unknown"),
            runtime_config=full_config,
        )

        logger.info(f"Job Context: {job_context}")

        # 4. Initialize Spark Session
        # Configured based on the merged environment and job requirements
        
        logger.info("Initializing Spark Engine...")
        spark_config_path = CommonConfigLoader.get_spark_config_path()
        logger.info(f"Spark config path: {spark_config_path}")
        engine = SparkEngine(config_path=spark_config_path)
        engine.initialize()

        # 5. Create Runtime Context
        # Container for SparkSession and Configuration to pass through stages
        runtime_context = RuntimeContext(
        job_context=job_context,
        engine=engine
        )

        # 6. Initialize Execution Tracking & Metadata
        # Tracks start/end times and job status in the MetadataStore
        metadata_store = MetadataStore()
        execution_tracker = ExecutionTracker(metadata_store)
        execution_tracker.start_job(job_key)

        # 7. Construct the Pipeline
        # PipelineBuilder handles the StageRegistry and applies 'stage_overrides'
        logger.info(f"Building pipeline for pattern: {full_config.get('pipeline_name')}")
        builder = PipelineBuilder(runtime_context, execution_tracker)
        executor, stages = builder.build()

        # 8. Execute Pipeline Stages
        # Orchestrator loops through the stages and passes the DataFrame
        logger.info(f"Executing {len(stages)} stages...")
        executor.execute(stages)

        # 9. Finalize
        execution_tracker.end_job("SUCCESS")
        logger.info("Job Completed Successfully.")

    except Exception as e:
        logger.error("Job Failed with Error: {str(e)}")
        logger.error(traceback.format_exc())
        
        if 'execution_tracker' in locals():
            execution_tracker.end_job("FAILED", error=str(e))
        
        sys.exit(1)

if __name__ == "__main__":
    main()