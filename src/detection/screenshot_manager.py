import os
import threading
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

from src.core.process_monitor import get_process_monitor
from src.core.scheduler import get_scheduler
from src.core.window_manager import get_window_manager
from src.utils.config_loader import get_config
from src.utils.logger import get_logger


class ScreenshotManager:
    def __init__(self):
        self.config = get_config()
        self.logger = get_logger()
        self.process_monitor = get_process_monitor()
        self.window_manager = get_window_manager()
        self.scheduler = get_scheduler()

        self.storage_path = self.config.get("screenshot.storage_path", "./screenshots")
        self.max_retention_days = self.config.get("screenshot.max_retention_days", 7)
        self.file_format = self.config.get("screenshot.file_format", "png")
        self.screenshot_interval = self.config.get("scheduler.screenshot_interval", 10)

        self._screenshot_callbacks: List[Callable] = []
        self._lock = threading.Lock()
        self._last_screenshots: Dict[int, str] = {}

        if not os.path.exists(self.storage_path):
            os.makedirs(self.storage_path, exist_ok=True)

    def register_screenshot_callback(self, callback: Callable):
        with self._lock:
            if callback not in self._screenshot_callbacks:
                self._screenshot_callbacks.append(callback)
                self.logger.info(f"Registered screenshot callback: {callback}")

    def unregister_screenshot_callback(self, callback: Callable):
        with self._lock:
            if callback in self._screenshot_callbacks:
                self._screenshot_callbacks.remove(callback)
                self.logger.info(f"Unregistered screenshot callback: {callback}")

    def _notify_screenshot_callbacks(self, window_id: int, screenshot_path: str, timestamp: datetime):
        with self._lock:
            callbacks = self._screenshot_callbacks.copy()

        for callback in callbacks:
            try:
                callback(window_id, screenshot_path, timestamp)
            except Exception as e:
                self.logger.exception(f"Error in screenshot callback: {e}")

    def get_window_screenshot_dir(self, window_id: int) -> str:
        window_dir = os.path.join(self.storage_path, str(window_id))
        if not os.path.exists(window_dir):
            os.makedirs(window_dir, exist_ok=True)
        return window_dir

    def generate_screenshot_filename(self, window_id: int, timestamp: Optional[datetime] = None) -> str:
        if timestamp is None:
            timestamp = datetime.now()
        timestamp_str = timestamp.strftime("%Y%m%d_%H%M%S_%f")
        return f"{window_id}_{timestamp_str}.{self.file_format}"

    def take_screenshot(self, window_id: int) -> Optional[str]:
        timestamp = datetime.now()
        window_dir = self.get_window_screenshot_dir(window_id)
        filename = self.generate_screenshot_filename(window_id, timestamp)
        screenshot_path = os.path.join(window_dir, filename)

        self.logger.info(f"Taking screenshot for window: ID={window_id}, Path={screenshot_path}")

        success = self.window_manager.screenshot_window(window_id, screenshot_path)

        if success and os.path.exists(screenshot_path):
            self.logger.info(f"Screenshot saved successfully: {screenshot_path}")
            with self._lock:
                self._last_screenshots[window_id] = screenshot_path
            self._notify_screenshot_callbacks(window_id, screenshot_path, timestamp)
            return screenshot_path
        else:
            self.logger.warning(f"Failed to take screenshot for window: ID={window_id}")
            return None

    def take_screenshot_all_windows(self) -> Dict[int, Optional[str]]:
        results = {}
        monitored_windows = self.process_monitor.get_monitored_windows()

        for window_id in monitored_windows.keys():
            results[window_id] = self.take_screenshot(window_id)

        return results

    def get_last_screenshot(self, window_id: int) -> Optional[str]:
        with self._lock:
            return self._last_screenshots.get(window_id)

    def get_all_last_screenshots(self) -> Dict[int, str]:
        with self._lock:
            return self._last_screenshots.copy()

    def _scheduled_screenshot_task(self):
        self.logger.debug("Executing scheduled screenshot task")
        self.take_screenshot_all_windows()

    def start_scheduled_screenshots(self):
        job_id = "scheduled_screenshots"
        if self.scheduler.add_interval_job(
            job_id,
            self._scheduled_screenshot_task,
            self.screenshot_interval
        ):
            self.logger.info(f"Started scheduled screenshots with interval: {self.screenshot_interval}s")

    def stop_scheduled_screenshots(self):
        job_id = "scheduled_screenshots"
        self.scheduler.remove_job(job_id)
        self.logger.info("Stopped scheduled screenshots")

    def cleanup_old_screenshots(self):
        import shutil
        from datetime import timedelta

        cutoff_time = datetime.now() - timedelta(days=self.max_retention_days)
        self.logger.info(f"Cleaning up screenshots older than {self.max_retention_days} days")

        if not os.path.exists(self.storage_path):
            return

        for window_dir_name in os.listdir(self.storage_path):
            window_dir = os.path.join(self.storage_path, window_dir_name)
            if not os.path.isdir(window_dir):
                continue

            for filename in os.listdir(window_dir):
                file_path = os.path.join(window_dir, filename)
                try:
                    file_mtime = datetime.fromtimestamp(os.path.getmtime(file_path))
                    if file_mtime < cutoff_time:
                        os.remove(file_path)
                        self.logger.debug(f"Removed old screenshot: {file_path}")
                except Exception as e:
                    self.logger.warning(f"Error checking file {file_path}: {e}")

            try:
                if not os.listdir(window_dir):
                    os.rmdir(window_dir)
                    self.logger.debug(f"Removed empty directory: {window_dir}")
            except Exception as e:
                self.logger.warning(f"Error removing directory {window_dir}: {e}")


def get_screenshot_manager() -> ScreenshotManager:
    return ScreenshotManager()
