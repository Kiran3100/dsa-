import time
from src.utils.logger import Logger

class ExecutionTracker:
    """
    Tracks job performance metrics: Start/End time, Row counts, and Duration.
    """
    def __init__(self):
        self.stats = {}

    def start_stage(self, stage_name):
        Logger.info(f"Tracking started for: {stage_name}")
        self.stats[stage_name] = {
            "start_time": time.time(),
            "input_rows": 0
        }

    def end_stage(self, stage_name, row_count=0):
        if stage_name in self.stats:
            duration = time.time() - self.stats[stage_name]["start_time"]
            self.stats[stage_name]["duration_sec"] = round(duration, 2)
            self.stats[stage_name]["output_rows"] = row_count
            Logger.info(f"Stage {stage_name} finished in {duration}s. Rows: {row_count}")

    def get_summary(self):
        return self.stats