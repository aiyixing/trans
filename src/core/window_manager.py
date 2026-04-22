import threading
from typing import Any, Dict, List, Optional

from src.utils.gui_tool_wrapper import get_gui_tool
from src.utils.logger import get_logger


class WindowManager:
    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if WindowManager._initialized:
            return
        WindowManager._initialized = True

        self.gui_tool = get_gui_tool()
        self.logger = get_logger()
        self._lock = threading.Lock()

    def raise_window(self, window_id: int) -> bool:
        with self._lock:
            self.logger.info(f"Raising window: ID={window_id}")
            success = self.gui_tool.raise_window(window_id)
            if success:
                self.logger.info(f"Window raised successfully: ID={window_id}")
            else:
                self.logger.warning(f"Failed to raise window: ID={window_id}")
            return success

    def maximize_window(self, window_id: int) -> bool:
        with self._lock:
            self.logger.info(f"Maximizing window: ID={window_id}")

            if not self.raise_window(window_id):
                return False

            try:
                success = self.gui_tool.key_press("win+up")
                if success:
                    self.logger.info(f"Window maximized successfully: ID={window_id}")
                else:
                    self.logger.warning(f"Failed to maximize window: ID={window_id}")
                return success
            except Exception as e:
                self.logger.exception(f"Error maximizing window: {e}")
                return False

    def maximize_all_windows(self, window_ids: List[int]) -> Dict[int, bool]:
        results = {}
        for window_id in window_ids:
            results[window_id] = self.maximize_window(window_id)
        return results

    def get_window_info(self, window_id: int) -> Optional[Dict[str, Any]]:
        all_windows = self.gui_tool.list_windows()
        for window in all_windows:
            if window.get("id") == window_id:
                return window
        return None

    def get_window_bounds(self, window_id: int) -> Optional[Dict[str, int]]:
        window_info = self.get_window_info(window_id)
        if window_info:
            return window_info.get("bounds")
        return None

    def is_window_valid(self, window_id: int) -> bool:
        return self.get_window_info(window_id) is not None

    def screenshot_window(self, window_id: int, output_path: str, grid: bool = False,
                          cell: Optional[str] = None) -> bool:
        with self._lock:
            self.logger.info(f"Taking screenshot of window: ID={window_id}, Output={output_path}")
            success = self.gui_tool.screenshot_window(window_id, output_path, grid, cell)
            if success:
                self.logger.info(f"Screenshot taken successfully: ID={window_id}")
            else:
                self.logger.warning(f"Failed to take screenshot: ID={window_id}")
            return success


def get_window_manager() -> WindowManager:
    return WindowManager()
