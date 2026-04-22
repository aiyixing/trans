import json
import subprocess
from typing import Any, Dict, List, Optional

from src.utils.logger import get_logger


class GUIToolWrapper:
    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if GUIToolWrapper._initialized:
            return
        GUIToolWrapper._initialized = True

        self.logger = get_logger()

    def _run_command(self, command: List[str]) -> Dict[str, Any]:
        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                encoding="utf-8"
            )

            if result.returncode == 0:
                return json.loads(result.stdout)
            else:
                error_msg = result.stderr.strip() if result.stderr else "Unknown error"
                self.logger.error(f"GUI-tool command failed: {error_msg}")
                return {"status": "error", "message": error_msg}

        except Exception as e:
            self.logger.exception(f"Error running GUI-tool command: {e}")
            return {"status": "error", "message": str(e)}

    def list_windows(self) -> List[Dict[str, Any]]:
        command = ["gui-tool", "windows", "list"]
        result = self._run_command(command)

        if result.get("status") == "success":
            return result.get("windows", [])
        return []

    def raise_window(self, window_id: int) -> bool:
        command = ["gui-tool", "windows", "raise", str(window_id)]
        result = self._run_command(command)
        return result.get("status") == "success"

    def screenshot_full(self, output_path: str) -> bool:
        command = ["gui-tool", "screenshot", "--output", output_path]
        result = self._run_command(command)
        return result.get("status") == "success"

    def screenshot_window(self, window_id: int, output_path: str, grid: bool = False,
                          cell: Optional[str] = None) -> bool:
        command = ["gui-tool", "screenshot", "--window-id", str(window_id), "--output", output_path]

        if grid:
            command.append("--grid")

        if cell:
            command.extend(["--cell", cell])

        result = self._run_command(command)
        return result.get("status") == "success"

    def mouse_click(self, button: str = "left", window_id: Optional[int] = None) -> bool:
        command = ["gui-tool", "mouse", "click", "--button", button]

        if window_id:
            command.extend(["--window-id", str(window_id)])

        result = self._run_command(command)
        return result.get("status") == "success"

    def mouse_move(self, x: int, y: int, window_id: Optional[int] = None) -> bool:
        command = ["gui-tool", "mouse", "move", str(x), str(y)]

        if window_id:
            command.extend(["--window-id", str(window_id)])

        result = self._run_command(command)
        return result.get("status") == "success"

    def mouse_move_cell(self, cell: str, window_id: int) -> bool:
        command = ["gui-tool", "mouse", "move", "--cell", cell, "--window-id", str(window_id)]
        result = self._run_command(command)
        return result.get("status") == "success"

    def key_type(self, text: str, window_id: Optional[int] = None) -> bool:
        command = ["gui-tool", "key", "type", text]

        if window_id:
            command.extend(["--window-id", str(window_id)])

        result = self._run_command(command)
        return result.get("status") == "success"

    def key_press(self, key_combo: str, window_id: Optional[int] = None) -> bool:
        command = ["gui-tool", "key", "press", key_combo]

        if window_id:
            command.extend(["--window-id", str(window_id)])

        result = self._run_command(command)
        return result.get("status") == "success"

    def clipboard_get(self) -> str:
        command = ["gui-tool", "clipboard", "get"]
        result = self._run_command(command)

        if result.get("status") == "success":
            return result.get("content", "")
        return ""

    def clipboard_set(self, text: str) -> bool:
        command = ["gui-tool", "clipboard", "set", text]
        result = self._run_command(command)
        return result.get("status") == "success"

    def get_version(self) -> str:
        command = ["gui-tool", "version"]
        result = self._run_command(command)

        if result.get("status") == "success":
            return result.get("version", "")
        return ""


def get_gui_tool() -> GUIToolWrapper:
    return GUIToolWrapper()
