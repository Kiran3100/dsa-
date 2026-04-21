"""
Module for tracking job and stage execution status with duration tracking.
"""
from datetime import datetime
from typing import Dict, Any, List, Optional
from .metadata_store import MetadataStore
from ..utils.logger import get_logger

logger = get_logger("ExecutionTracker")

class ExecutionTracker:
    """
    Tracks and reports the progress of stages and jobs.
    """
    
    def __init__(self, metadata_store: MetadataStore):
        self.metadata_store = metadata_store
        # Unique ID for every run
        self.run_id = f"run-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        self.job_start_time = None
        self.stages_info = []
        self._current_stage_start = None

    def start_job(self, job_name: str) -> None:
        """Called by etl_launcher when the process starts."""
        self.job_name = job_name
        self.job_start_time = datetime.now()
        logger.info(f"🚀 Job Tracking Started: {job_name} (Run ID: {self.run_id})")

    def start_stage(self, stage_name: str) -> None:
        """Called by PipelineExecutor before running a stage."""
        self._current_stage_start = datetime.now()
        logger.info(f"⏳ Stage Started: {stage_name}")

    def end_stage(self, stage_name: str, status: str, metrics: Dict[str, Any] = None, error: str = None) -> None:
        """Called by PipelineExecutor after a stage finishes or fails."""
        end_time = datetime.now()
        duration = (end_time - self._current_stage_start).total_seconds() if self._current_stage_start else 0
        
        stage_data = {
            "stage_name": stage_name,
            "status": status,
            "start_time": self._current_stage_start.isoformat() if self._current_stage_start else None,
            "end_time": end_time.isoformat(),
            "duration_seconds": duration,
            "metrics": metrics or {}
        }
        
        if error:
            stage_data["error"] = error
            
        self.stages_info.append(stage_data)
        logger.info(f"✅ Stage {stage_name} {status} ({duration}s)")

    def end_job(self, status: str, error: str = None) -> None:
        """Final call to save everything to MetadataStore."""
        if not self.job_start_time:
            logger.warning("Job ended but start time was missing.")
            return

        end_time = datetime.now()
        total_duration = (end_time - self.job_start_time).total_seconds()
        
        job_run_data = {
            "run_id": self.run_id,
            "job_name": self.job_name,
            "status": status,
            "start_time": self.job_start_time.isoformat(),
            "end_time": end_time.isoformat(),
            "duration_seconds": total_duration,
            "stages": self.stages_info
        }
        
        if error:
            job_run_data["error"] = error
            
        # Sending final JSON to the database/store
        self.metadata_store.save_job_run(job_run_data)
        logger.info(f"🏁 Job {self.job_name} finished as {status}. Total Time: {total_duration}s")