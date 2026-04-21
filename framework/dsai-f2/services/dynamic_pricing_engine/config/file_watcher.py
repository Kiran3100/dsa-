from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import time
from config.config_service import create_new_config_version
import yaml
import logging


class ConfigWatcher(FileSystemEventHandler):

    def __init__(self):
        self.last_update = 0

    def on_modified(self, event):
        if not event.src_path.endswith("config.yaml"):
            return
        now = time.time()

        if now - self.last_update < 2:
            return

        self.last_update = now

        print("🔄 YAML config updated")

        with open("config/config.yaml") as f:
            new_config = yaml.safe_load(f)

        create_new_config_version(
            new_config,
            "Updated via YAML file"
        )

def start_config_watcher():
    #logger = logging.getLogger("config")
    observer = Observer()
    event_handler = ConfigWatcher()
    observer.schedule(event_handler, path="config", recursive=False)
    observer.start()

    print("📡 Config file watcher started")
    #logger.info(f"New config version created: {version}")