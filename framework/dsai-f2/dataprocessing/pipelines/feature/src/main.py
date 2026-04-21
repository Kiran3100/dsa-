import sys
import os

# Add src to PYTHONPATH so imports work correctly
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.feature_launcher import FeatureLauncher
from src.utils.logger import get_logger

logger = get_logger("Main")

def main():
    """
    Standard Wrapper for Spark-Submit jobs.
    Usage: spark-submit main.py --job customer_behavior_job --env dev
    """
    try:
        launcher = FeatureLauncher()
        launcher.run()
    except Exception as e:
        logger.error(f"Application failed: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()