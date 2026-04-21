"""
Module for persistent storage of metadata with Scalable File-per-run logic.
"""
import json
import os
import glob
from typing import Dict, Any, List, Optional
from ..utils.logger import get_logger

logger = get_logger("MetadataStore")

class MetadataStore:
    """
    Handles storage of job execution metadata. 
    Saves each run as a separate file for scalability.
    """
    
    def __init__(self, storage_root: str = "logs/metadata"):
        # We use a proper folder instead of a single file
        self.storage_root = storage_root
        os.makedirs(self.storage_root, exist_ok=True)

    def save_job_run(self, job_run_data: Dict[str, Any]) -> None:
        """
        Save metadata for a specific job run in its own file.
        """
        run_id = job_run_data.get("run_id", "unknown_run")
        job_name = job_run_data.get("job_name", "unknown_job")
        
        # Format: logs/metadata/jobname_runid.json
        file_path = os.path.join(self.storage_root, f"{job_name}_{run_id}.json")
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        
        try:
            with open(file_path, 'w') as f:
                json.dump(job_run_data, f, indent=2)
            logger.info(f"💾 Job metadata persisted to {file_path}")
        except Exception as e:
            logger.error(f"❌ Failed to save run metadata: {e}")

    def get_last_successful_run(self, job_name: str) -> Optional[Dict[str, Any]]:
        """
        Retrieves the most recent successful run for a job by scanning the files.
        """
        # Find all JSON files for this specific job
        search_pattern = os.path.join(self.storage_root, f"{job_name}_*.json")
        files = glob.glob(search_pattern)
        
        successful_runs = []
        
        for file in files:
            try:
                with open(file, 'r') as f:
                    data = json.load(f)
                    if data.get("status") == "SUCCESS":
                        successful_runs.append(data)
            except Exception as e:
                logger.warning(f"Could not read metadata file {file}: {e}")

        if not successful_runs:
            return None
            
        # Sort by end_time to get the latest
        return sorted(successful_runs, key=lambda x: x.get("end_time", ""), reverse=True)[0]