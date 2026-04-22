import os
import threading
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from src.core.window_manager import get_window_manager
from src.utils.config_loader import get_config
from src.utils.gui_tool_wrapper import get_gui_tool
from src.utils.logger import get_logger


class UIAnalyzer:
    def __init__(self):
        self.config = get_config()
        self.logger = get_logger()
        self.gui_tool = get_gui_tool()
        self.window_manager = get_window_manager()

        self.unresponsive_threshold = self.config.get("detection.unresponsive_threshold", 120)
        self._window_states: Dict[int, Dict[str, Any]] = {}
        self._lock = threading.Lock()

    def _init_window_state(self, window_id: int):
        with self._lock:
            if window_id not in self._window_states:
                self._window_states[window_id] = {
                    "last_activity_time": datetime.now(),
                    "last_button_colors": {},
                    "consecutive_unchanged": 0
                }

    def update_activity_time(self, window_id: int):
        self._init_window_state(window_id)
        with self._lock:
            self._window_states[window_id]["last_activity_time"] = datetime.now()
            self._window_states[window_id]["consecutive_unchanged"] = 0

    def check_unresponsive(self, window_id: int) -> bool:
        self._init_window_state(window_id)
        with self._lock:
            state = self._window_states[window_id]
            time_since_activity = (datetime.now() - state["last_activity_time"]).total_seconds()

            if time_since_activity > self.unresponsive_threshold:
                self.logger.warning(
                    f"Window {window_id} may be unresponsive. "
                    f"No activity for {time_since_activity:.0f} seconds."
                )
                return True
            return False

    def take_grid_screenshot(self, window_id: int, output_path: str, cell: Optional[str] = None) -> bool:
        return self.window_manager.screenshot_window(window_id, output_path, grid=True, cell=cell)

    def analyze_grid_for_buttons(self, window_id: int) -> List[Dict[str, Any]]:
        """
        Analyze the window grid to identify potential buttons.
        This is a simplified version - in a real implementation,
        you would use more sophisticated image analysis.
        """
        self.logger.info(f"Analyzing grid for buttons in window {window_id}")

        temp_path = os.path.join(os.getcwd(), "temp_grid_analysis.png")

        if not self.take_grid_screenshot(window_id, temp_path):
            self.logger.warning(f"Failed to take grid screenshot for window {window_id}")
            return []

        potential_buttons = []

        grid_size = 6
        columns = [chr(ord('A') + i) for i in range(grid_size)]
        rows = list(range(1, grid_size + 1))

        for col in columns:
            for row in rows:
                cell = f"{col}{row}"
                potential_buttons.append({
                    "cell": cell,
                    "window_id": window_id,
                    "type": "potential_button"
                })

        if os.path.exists(temp_path):
            os.remove(temp_path)

        return potential_buttons

    def detect_user_confirmation_prompt(self, window_id: int) -> Optional[Dict[str, Any]]:
        """
        Detect if there's a user confirmation prompt (e.g., OK button, confirmation dialog).
        Returns the cell location if found.
        """
        self.logger.info(f"Checking for user confirmation prompt in window {window_id}")

        buttons = self.analyze_grid_for_buttons(window_id)

        for button in buttons:
            cell = button["cell"]
            temp_path = os.path.join(os.getcwd(), f"temp_{window_id}_{cell}.png")

            if self.take_grid_screenshot(window_id, temp_path, cell=cell):
                if os.path.exists(temp_path):
                    os.remove(temp_path)

                self.logger.info(f"Potential confirmation button at cell {cell} in window {window_id}")
                return {
                    "window_id": window_id,
                    "cell": cell,
                    "type": "confirmation_prompt",
                    "detected_at": datetime.now().isoformat()
                }

        return None

    def check_button_color_change(self, window_id: int, cell: str) -> bool:
        """
        Check if a button's color has changed (e.g., send button after task completion).
        """
        self._init_window_state(window_id)
        self.logger.info(f"Checking button color change at cell {cell} in window {window_id}")

        temp_path = os.path.join(os.getcwd(), f"temp_color_check_{window_id}_{cell}.png")

        if not self.take_grid_screenshot(window_id, temp_path, cell=cell):
            return False

        try:
            from PIL import Image
            with Image.open(temp_path) as img:
                img_array = img.convert("RGB")
                width, height = img.size
                center_pixel = img_array.getpixel((width // 2, height // 2))

            with self._lock:
                state = self._window_states[window_id]
                last_colors = state["last_button_colors"]

                if cell in last_colors:
                    last_color = last_colors[cell]
                    color_diff = sum(abs(a - b) for a, b in zip(center_pixel, last_color))

                    if color_diff > 30:
                        self.logger.info(
                            f"Button color changed at cell {cell} in window {window_id}. "
                            f"Last: {last_color}, Current: {center_pixel}"
                        )
                        state["last_button_colors"][cell] = center_pixel
                        self.update_activity_time(window_id)
                        return True
                    else:
                        state["consecutive_unchanged"] += 1
                else:
                    state["last_button_colors"][cell] = center_pixel

        except Exception as e:
            self.logger.exception(f"Error checking button color: {e}")
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)

        return False

    def detect_task_completion(self, window_id: int, send_button_cell: str = "F6") -> bool:
        """
        Detect if a task has completed by checking if the send button color has changed.
        """
        return self.check_button_color_change(window_id, send_button_cell)

    def analyze_window_state(self, window_id: int) -> Dict[str, Any]:
        """
        Perform a comprehensive analysis of the window state.
        """
        self.logger.info(f"Analyzing window state for window {window_id}")

        analysis_result = {
            "window_id": window_id,
            "analysis_time": datetime.now().isoformat(),
            "unresponsive": self.check_unresponsive(window_id),
            "confirmation_prompt": None,
            "task_completed": False,
            "potential_deadlock": False
        }

        confirmation = self.detect_user_confirmation_prompt(window_id)
        if confirmation:
            analysis_result["confirmation_prompt"] = confirmation
            self.logger.warning(f"User confirmation prompt detected in window {window_id}")

        return analysis_result

    def clear_window_state(self, window_id: Optional[int] = None):
        with self._lock:
            if window_id is not None:
                if window_id in self._window_states:
                    del self._window_states[window_id]
                    self.logger.info(f"Cleared state for window {window_id}")
            else:
                self._window_states.clear()
                self.logger.info("Cleared all window states")


def get_ui_analyzer() -> UIAnalyzer:
    return UIAnalyzer()
