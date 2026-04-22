import time
from typing import Dict, Optional

from src.detection.ui_analyzer import get_ui_analyzer
from src.interaction.gui_controller import get_gui_controller
from src.utils.config_loader import get_config
from src.utils.logger import get_logger


class TaskSender:
    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if TaskSender._initialized:
            return
        TaskSender._initialized = True

        self.config = get_config()
        self.logger = get_logger()
        self.gui_controller = get_gui_controller()
        self.ui_analyzer = get_ui_analyzer()

        self.default_timeout = self.config.get("interaction.default_timeout", 30)
        self.max_attempts = self.config.get("interaction.max_attempts", 3)

        self._input_textbox_cell = "E6"
        self._send_button_cell = "F6"

    def set_input_cell(self, cell: str):
        self._input_textbox_cell = cell
        self.logger.info(f"Set input textbox cell to: {cell}")

    def set_send_button_cell(self, cell: str):
        self._send_button_cell = cell
        self.logger.info(f"Set send button cell to: {cell}")

    def send_task(self, window_id: int, task_text: str,
                  use_clipboard: bool = True) -> Dict[str, any]:
        self.logger.info(f"Sending task to window {window_id}")
        self.logger.debug(f"Task text: {task_text[:100]}{'...' if len(task_text) > 100 else ''}")

        result = {
            "success": False,
            "window_id": window_id,
            "task_text_length": len(task_text),
            "errors": []
        }

        if not self.gui_controller.window_manager.raise_window(window_id):
            error_msg = f"Failed to raise window {window_id}"
            self.logger.warning(error_msg)
            result["errors"].append(error_msg)
            return result

        time.sleep(0.3)

        if not self.gui_controller.click_button(window_id, self._input_textbox_cell):
            error_msg = f"Failed to click input textbox at cell {self._input_textbox_cell}"
            self.logger.warning(error_msg)
            result["errors"].append(error_msg)
            return result

        time.sleep(0.3)

        if use_clipboard:
            if not self.gui_controller.send_text_via_clipboard(window_id, task_text):
                error_msg = "Failed to send text via clipboard"
                self.logger.warning(error_msg)
                result["errors"].append(error_msg)

                if not self.gui_controller.type_text(window_id, task_text, clear_first=True):
                    error_msg = "Failed to type text after clipboard failure"
                    self.logger.warning(error_msg)
                    result["errors"].append(error_msg)
                    return result
        else:
            if not self.gui_controller.type_text(window_id, task_text, clear_first=True):
                error_msg = "Failed to type text"
                self.logger.warning(error_msg)
                result["errors"].append(error_msg)
                return result

        time.sleep(0.5)

        if not self.gui_controller.click_button(window_id, self._send_button_cell):
            error_msg = f"Failed to click send button at cell {self._send_button_cell}"
            self.logger.warning(error_msg)
            result["errors"].append(error_msg)
            return result

        self.ui_analyzer.update_activity_time(window_id)

        self.logger.info(f"Task sent successfully to window {window_id}")
        result["success"] = True
        result["sent_at"] = time.time()

        return result

    def send_task_with_confirmation(self, window_id: int, task_text: str,
                                      wait_for_confirmation: bool = False,
                                      timeout: Optional[float] = None) -> Dict[str, any]:
        if timeout is None:
            timeout = self.default_timeout

        result = self.send_task(window_id, task_text)

        if not result["success"]:
            return result

        if wait_for_confirmation:
            self.logger.info(f"Waiting for task confirmation in window {window_id}")

            import time
            start_time = time.time()

            while time.time() - start_time < timeout:
                confirmation = self.ui_analyzer.detect_user_confirmation_prompt(window_id)

                if confirmation:
                    self.logger.info(f"Confirmation prompt detected in window {window_id}")
                    result["confirmation_detected"] = True
                    result["confirmation_details"] = confirmation
                    return result

                time.sleep(1)

            self.logger.warning(f"Timeout waiting for confirmation in window {window_id}")
            result["confirmation_timed_out"] = True

        return result

    def send_task_to_all_windows(self, task_text: str, window_ids: list) -> Dict[int, Dict[str, any]]:
        self.logger.info(f"Sending task to {len(window_ids)} windows")

        results = {}
        for window_id in window_ids:
            results[window_id] = self.send_task(window_id, task_text)

        success_count = sum(1 for r in results.values() if r["success"])
        self.logger.info(f"Task sent to {success_count}/{len(window_ids)} windows successfully")

        return results


def get_task_sender() -> TaskSender:
    return TaskSender()
