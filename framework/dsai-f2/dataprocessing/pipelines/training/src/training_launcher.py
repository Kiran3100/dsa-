import argparse
from src.bootstrap.train_config_loader import TrainConfigLoader
from src.bootstrap.train_context import TrainContext
from src.pipeline.train_executor import TrainExecutor
from src.utils.logger import Logger

def main():
    parser = argparse.ArgumentParser(description="DSAI Training Framework Launcher")
    parser.add_argument("--job", required=True, help="Job name (YAML file name)")
    parser.add_argument("--env", required=True, default="dev", help="Environment (dev/qa/prod)")
    
    args = parser.parse_args()
    
    Logger.info(f"--- Starting Training Job: {args.job} ---")

    # 1. Load Configuration
    config = TrainConfigLoader.load_config(args.job, args.env)

    # 2. Initialize Context (Spark, MLflow, State)
    context = TrainContext(config)

    # 3. Fetch Initial Data (Example: From Delta)
    # Note: In real case, read path from config
    input_data = context.spark.read.format("delta").load(config.get("input_path"))

    # 4. Execute Pipeline
    executor = TrainExecutor(context)
    executor.run_pipeline(input_data)

    Logger.info(f"--- Job {args.job} Finished Successfully ---")

if __name__ == "__main__":
    main()