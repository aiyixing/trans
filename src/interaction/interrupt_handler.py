import subprocess
import time
from typing import Dict, List, Optional

from src.core.process_monitor import get_process_monitor
from src.interaction.gui_controller import get_gui_controller
from src.utils.config_loader import get_config
from src.utils.logger import get_logger


class InterruptHandler:
    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if InterruptHandler._initialized:
            return
        InterruptHandler._initialized = True

        self.config = get_config()
        self.logger = get_logger()
        self.gui_controller = get_gui_controller()
        self.process_monitor = get_process_monitor()

        self.target_process = self.config.get("process_monitor.target_process", "Trae CN.exe")
        self._stop_button_cell = "D6"
        self._interrupted_windows: Dict[int, float] = {}

    def set_stop_button_cell(self, cell: str):
        self._stop_button_cell = cell
        self.logger.info(f"Set stop button cell to: {cell}")

    def interrupt_task(self, window_id: int) -> Dict[str, any]:
        self.logger.info(f"Interrupting task in window {window_id}")

        result = {
            "success": False,
            "window_id": window_id,
            "method_used": None,
            "errors": []
        }

        if not self.gui_controller.window_manager.raise_window(window_id):
            error_msg = f"Failed to raise window {window_id}"
            self.logger.warning(error_msg)
            result["errors"].append(error_msg)

        time.sleep(0.2)

        if self.gui_controller.click_button(window_id, self._stop_button_cell):
            self.logger.info(f"Clicked stop button at cell {self._stop_button_cell}")
            result["method_used"] = "stop_button"
            result["success"] = True
            self._interrupted_windows[window_id] = time.time()
            return result

        error_msg = f"Failed to click stop button at cell {self._stop_button_cell}"
        self.logger.warning(error_msg)
        result["errors"].append(error_msg)

        self.logger.info(f"Trying keyboard interrupt (Escape) for window {window_id}")
        if self.gui_controller.press_key(window_id, "escape"):
            self.logger.info(f"Sent Escape key to window {window_id}")
            result["method_used"] = "escape_key"
            result["success"] = True
            self._interrupted_windows[window_id] = time.time()
            return result

        error_msg = "Failed to interrupt task with all methods"
        self.logger.error(error_msg)
        result["errors"].append(error_msg)

        return result

    def interrupt_all_tasks(self, window_ids: List[int]) -> Dict[int, Dict[str, any]]:
        self.logger.info(f"Interrupting tasks in {len(window_ids)} windows")

        results = {}
        for window_id in window_ids:
            results[window_id] = self.interrupt_task(window_id)

        success_count = sum(1 for r in results.values() if r["success"])
        self.logger.info(f"Interrupted {success_count}/{len(window_ids)} tasks successfully")

        return results

    def close_application(self, window_id: int) -> bool:
        self.logger.info(f"Closing application window {window_id}")

        if not self.gui_controller.window_manager.raise_window(window_id):
            self.logger.warning(f"Failed to raise window {window_id}")
            return False

        time.sleep(0.2)

        if self.gui_controller.press_key(window_id, "alt+f4"):
            self.logger.info(f"Sent Alt+F4 to window {window_id}")
            time.sleep(1)
            return True

        self.logger.warning(f"Failed to close window {window_id}")
        return False

    def close_all_applications(self, window_ids: List[int]) -> Dict[int, bool]:
        self.logger.info(f"Closing {len(window_ids)} application windows")

        results = {}
        for window_id in window_ids:
            results[window_id] = self.close_application(window_id)

        success_count = sum(1 for r in results.values() if r)
        self.logger.info(f"Closed {success_count}/{len(window_ids)} windows successfully")

        return results

    def kill_process(self, process_name: Optional[str] = None) -> bool:
        if process_name is None:
            process_name = self.target_process

        self.logger.info(f"Killing process: {process_name}")

        try:
            result = subprocess.run(
                ["taskkill", "/F", "/IM", process_name],
                capture_output=True,
                text=True
            )

            if result.returncode == 0:
                self.logger.info(f"Successfully killed process: {process_name}")
                return True
            else:
                self.logger.warning(f"Failed to kill process: {process_name}. Error: {result.stderr}")
                return False

        except Exception as e:
            self.logger.exception(f"Error killing process: {e}")
            return False

    def start_application(self, exe_path: str) -> bool:
        self.logger.info(f"Starting application: {exe_path}")

        try:
            subprocess.Popen([exe_path], shell=True)
            self.logger.info(f"Application started: {exe_path}")
            return True

        except Exception as e:
            self.logger.exception(f"Error starting application: {e}")
            return False

    def is_interrupted_recently(self, window_id: int, seconds: float = 60) -> bool:
        if window_id not in self._interrupted_windows:
            return False

        last_interrupt = self._interrupted_windows[window_id]
        return time.time() - last_interrupt < seconds

    def clear_interrupt_history(self, window_id: Optional[int] = None):
        if window_id is not None:
            if window_id in self._interrupted_windows:
                del self._interrupted_windows[window_id]
                self.logger.info(f"Cleared interrupt history for window {window_id}")
        else:
            self._interrupted_windows.clear()
            self.logger.info("Cleared all interrupt history")


def get_interrupt_handler() -> InterruptHandler:
    return InterruptHandler()
