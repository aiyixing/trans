import threading
import time
from typing import Any, Dict, List, Optional

from src.utils.config_loader import get_config
from src.utils.gui_tool_wrapper import get_gui_tool
from src.utils.logger import get_logger


class ProcessMonitor:
    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if ProcessMonitor._initialized:
            return
        ProcessMonitor._initialized = True

        self.config = get_config()
        self.gui_tool = get_gui_tool()
        self.logger = get_logger()
        self.target_process = self.config.get("process_monitor.target_process", "Trae CN.exe")
        self.check_interval = self.config.get("process_monitor.check_interval", 5)
        self.window_maximize = self.config.get("process_monitor.window_maximize", True)

        self._monitored_windows: Dict[int, Dict[str, Any]] = {}
        self._monitoring = False
        self._monitor_thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()

    def get_all_windows(self) -> List[Dict[str, Any]]:
        return self.gui_tool.list_windows()

    def get_target_windows(self) -> List[Dict[str, Any]]:
        all_windows = self.get_all_windows()
        target_windows = []

        for window in all_windows:
            process_name = window.get("process", "").lower()
            target_lower = self.target_process.lower()

            if target_lower in process_name or process_name == target_lower:
                if window.get("title") or window.get("bounds"):
                    target_windows.append(window)

        self.logger.info(f"Found {len(target_windows)} target windows for {self.target_process}")
        return target_windows

    def update_monitored_windows(self):
        with self._lock:
            target_windows = self.get_target_windows()
            current_window_ids = set()

            for window in target_windows:
                window_id = window.get("id")
                if window_id is not None:
                    current_window_ids.add(window_id)
                    if window_id not in self._monitored_windows:
                        self._monitored_windows[window_id] = window
                        self.logger.info(f"New window detected: ID={window_id}, Title={window.get('title')}")

            removed_windows = set(self._monitored_windows.keys()) - current_window_ids
            for window_id in removed_windows:
                del self._monitored_windows[window_id]
                self.logger.info(f"Window removed: ID={window_id}")

    def get_monitored_windows(self) -> Dict[int, Dict[str, Any]]:
        with self._lock:
            return self._monitored_windows.copy()

    def _monitor_loop(self):
        self.logger.info("Process monitor started")
        while self._monitoring:
            try:
                self.update_monitored_windows()
                time.sleep(self.check_interval)
            except Exception as e:
                self.logger.exception(f"Error in process monitor loop: {e}")
                time.sleep(self.check_interval)
        self.logger.info("Process monitor stopped")

    def start_monitoring(self):
        if self._monitoring:
            self.logger.warning("Process monitor is already running")
            return

        self._monitoring = True
        self._monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._monitor_thread.start()
        self.logger.info("Process monitor thread started")

    def stop_monitoring(self):
        self._monitoring = False
        if self._monitor_thread:
            self._monitor_thread.join(timeout=10)
        self.logger.info("Process monitor stopped")

    def is_monitoring(self) -> bool:
        return self._monitoring


def get_process_monitor() -> ProcessMonitor:
    return ProcessMonitor()
