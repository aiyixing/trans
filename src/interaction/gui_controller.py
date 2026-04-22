import time
from typing import Optional

from src.core.window_manager import get_window_manager
from src.utils.config_loader import get_config
from src.utils.gui_tool_wrapper import get_gui_tool
from src.utils.logger import get_logger


class GUIController:
    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if GUIController._initialized:
            return
        GUIController._initialized = True

        self.config = get_config()
        self.logger = get_logger()
        self.gui_tool = get_gui_tool()
        self.window_manager = get_window_manager()

        self.default_timeout = self.config.get("interaction.default_timeout", 30)
        self.max_attempts = self.config.get("interaction.max_attempts", 3)

    def click_button(self, window_id: int, cell: str, button: str = "left") -> bool:
        self.logger.info(f"Clicking button at cell {cell} in window {window_id}")

        if not self.window_manager.raise_window(window_id):
            self.logger.warning(f"Failed to raise window {window_id}")
            return False

        time.sleep(0.2)

        if not self.gui_tool.mouse_move_cell(cell, window_id):
            self.logger.warning(f"Failed to move mouse to cell {cell}")
            return False

        time.sleep(0.1)

        if not self.gui_tool.mouse_click(button=button, window_id=window_id):
            self.logger.warning(f"Failed to click at cell {cell}")
            return False

        self.logger.info(f"Successfully clicked button at cell {cell} in window {window_id}")
        return True

    def type_text(self, window_id: int, text: str, clear_first: bool = True) -> bool:
        self.logger.info(f"Typing text in window {window_id}")

        if not self.window_manager.raise_window(window_id):
            self.logger.warning(f"Failed to raise window {window_id}")
            return False

        time.sleep(0.2)

        if clear_first:
            if not self.gui_tool.key_press("ctrl+a", window_id):
                self.logger.warning("Failed to select all text")
            time.sleep(0.1)

        if not self.gui_tool.key_type(text, window_id):
            self.logger.warning(f"Failed to type text in window {window_id}")
            return False

        self.logger.info(f"Successfully typed text in window {window_id}")
        return True

    def press_key(self, window_id: int, key_combo: str) -> bool:
        self.logger.info(f"Pressing key combo '{key_combo}' in window {window_id}")

        if not self.window_manager.raise_window(window_id):
            self.logger.warning(f"Failed to raise window {window_id}")
            return False

        time.sleep(0.2)

        if not self.gui_tool.key_press(key_combo, window_id):
            self.logger.warning(f"Failed to press key combo '{key_combo}'")
            return False

        self.logger.info(f"Successfully pressed key combo '{key_combo}' in window {window_id}")
        return True

    def click_and_type(self, window_id: int, click_cell: str, text: str,
                       clear_first: bool = True) -> bool:
        self.logger.info(f"Clicking at {click_cell} and typing text in window {window_id}")

        if not self.click_button(window_id, click_cell):
            return False

        time.sleep(0.3)

        if not self.type_text(window_id, text, clear_first):
            return False

        return True

    def send_text_via_clipboard(self, window_id: int, text: str) -> bool:
        self.logger.info(f"Sending text via clipboard to window {window_id}")

        if not self.window_manager.raise_window(window_id):
            self.logger.warning(f"Failed to raise window {window_id}")
            return False

        if not self.gui_tool.clipboard_set(text):
            self.logger.warning("Failed to set clipboard content")
            return False

        time.sleep(0.2)

        if not self.gui_tool.key_press("ctrl+v", window_id):
            self.logger.warning("Failed to paste from clipboard")
            return False

        self.logger.info(f"Successfully sent text via clipboard to window {window_id}")
        return True

    def wait_for_response(self, window_id: int, timeout: Optional[float] = None) -> bool:
        if timeout is None:
            timeout = self.default_timeout

        self.logger.info(f"Waiting for response in window {window_id} (timeout: {timeout}s)")

        import time
        start_time = time.time()

        while time.time() - start_time < timeout:
            time.sleep(1)
            elapsed = time.time() - start_time
            self.logger.debug(f"Waiting... {elapsed:.1f}s elapsed")

        self.logger.warning(f"Timeout waiting for response in window {window_id}")
        return False

    def get_clipboard_content(self) -> str:
        content = self.gui_tool.clipboard_get()
        self.logger.debug(f"Clipboard content length: {len(content)}")
        return content

    def set_clipboard_content(self, text: str) -> bool:
        success = self.gui_tool.clipboard_set(text)
        if success:
            self.logger.debug(f"Set clipboard content: {len(text)} chars")
        else:
            self.logger.warning("Failed to set clipboard content")
        return success


def get_gui_controller() -> GUIController:
    return GUIController()
