import json
import subprocess
import time
from typing import Any, Dict, List, Optional, Tuple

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
        self.default_timeout = 1
        self.long_timeout = 3

    def _run_command(self, command: List[str], timeout: Optional[int] = None) -> Dict[str, Any]:
        if timeout is None:
            timeout = self.default_timeout

        command_str = ' '.join(command)
        start_time = time.time()

        self.logger.debug(f"[GUI-Tool] 执行命令: {command_str} (超时: {timeout}秒)")

        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=timeout
            )

            elapsed = time.time() - start_time
            self.logger.debug(f"[GUI-Tool] 命令执行耗时: {elapsed:.3f}秒")

            if result.returncode == 0:
                output = result.stdout.strip()
                self.logger.debug(f"[GUI-Tool] 命令成功: {output[:200] if len(output) > 200 else output}")
                return json.loads(result.stdout)
            else:
                error_msg = result.stderr.strip() if result.stderr else f"返回码: {result.returncode}"
                stdout_msg = result.stdout.strip() if result.stdout else ""
                full_error = f"{error_msg} | stdout: {stdout_msg}"
                self.logger.error(f"[GUI-Tool] 命令失败: {full_error}")
                return {"status": "error", "message": error_msg, "stdout": stdout_msg}

        except subprocess.TimeoutExpired:
            elapsed = time.time() - start_time
            self.logger.error(f"[GUI-Tool] 命令超时 ({elapsed:.1f}秒): {command_str}")
            return {"status": "error", "message": f"命令超时 ({timeout}秒)", "timeout": True}

        except Exception as e:
            elapsed = time.time() - start_time
            self.logger.exception(f"[GUI-Tool] 执行命令异常 ({elapsed:.1f}秒): {e}")
            return {"status": "error", "message": str(e), "exception": type(e).__name__}

    def list_windows(self) -> List[Dict[str, Any]]:
        command = ["gui-tool", "windows", "list"]
        result = self._run_command(command, timeout=1)

        if result.get("status") == "success":
            windows = result.get("windows", [])
            self.logger.info(f"[GUI-Tool] 列出 {len(windows)} 个窗口")
            return windows
        return []

    def raise_window(self, window_id: int) -> Tuple[bool, str]:
        self.logger.info(f"[GUI-Tool] 激活窗口: ID={window_id}")
        command = ["gui-tool", "windows", "raise", str(window_id)]
        result = self._run_command(command, timeout=1)

        success = result.get("status") == "success"
        message = result.get("message", "成功" if success else "未知错误")

        if result.get("timeout"):
            message = f"命令超时: {message}"

        if success:
            self.logger.info(f"[GUI-Tool] 窗口激活成功: ID={window_id}")
        else:
            self.logger.warning(f"[GUI-Tool] 窗口激活失败: ID={window_id}, 原因: {message}")

        return success, message

    def screenshot_full(self, output_path: str) -> Tuple[bool, str]:
        self.logger.info(f"[GUI-Tool] 全屏截图: {output_path}")
        command = ["gui-tool", "screenshot", "--output", output_path]
        result = self._run_command(command, timeout=3)

        success = result.get("status") == "success"
        message = result.get("message", "成功" if success else "未知错误")

        if success:
            self.logger.info(f"[GUI-Tool] 全屏截图成功: {output_path}")
        else:
            self.logger.warning(f"[GUI-Tool] 全屏截图失败: {message}")

        return success, message

    def screenshot_window(self, window_id: int, output_path: str, grid: bool = False,
                          cell: Optional[str] = None, maximize: bool = False,
                          restore: bool = False, foreground: bool = False) -> Tuple[bool, str]:
        self.logger.info(f"[GUI-Tool] 窗口截图: ID={window_id}, 输出={output_path}")

        command = ["gui-tool", "screenshot", "--window-id", str(window_id), "--output", output_path]

        if restore:
            command.append("--restore")
            self.logger.info(f"[GUI-Tool] 截图前恢复窗口 (--restore)")

        if maximize:
            command.append("--maximize")
            self.logger.info(f"[GUI-Tool] 截图前最大化窗口 (--maximize)")

        if foreground:
            command.append("--foreground")
            self.logger.info(f"[GUI-Tool] 截图前将窗口带到前台 (--foreground)")

        if grid:
            command.append("--grid")
            self.logger.info(f"[GUI-Tool] 使用网格模式截图")

        if cell:
            command.extend(["--cell", cell])
            self.logger.info(f"[GUI-Tool] 截图单元格: {cell}")

        result = self._run_command(command, timeout=5)

        success = result.get("status") == "success"
        message = result.get("message", "成功" if success else "未知错误")

        if result.get("timeout"):
            message = f"命令超时: {message}"

        if success:
            self.logger.info(f"[GUI-Tool] 窗口截图成功: ID={window_id}")
        else:
            self.logger.error(f"[GUI-Tool] 窗口截图失败: ID={window_id}, 原因: {message}")

        return success, message

    def mouse_click(self, button: str = "left", window_id: Optional[int] = None) -> Tuple[bool, str]:
        desc = f"鼠标点击 ({button})"
        if window_id:
            desc += f" 窗口 {window_id}"

        self.logger.info(f"[GUI-Tool] {desc}")
        command = ["gui-tool", "mouse", "click", "--button", button]

        if window_id:
            command.extend(["--window-id", str(window_id)])

        result = self._run_command(command, timeout=1)

        success = result.get("status") == "success"
        message = result.get("message", "成功" if success else "未知错误")

        if success:
            self.logger.info(f"[GUI-Tool] {desc} 成功")
        else:
            self.logger.warning(f"[GUI-Tool] {desc} 失败: {message}")

        return success, message

    def mouse_move(self, x: int, y: int, window_id: Optional[int] = None) -> Tuple[bool, str]:
        desc = f"鼠标移动到 ({x}, {y})"
        if window_id:
            desc += f" (窗口 {window_id})"

        self.logger.info(f"[GUI-Tool] {desc}")
        command = ["gui-tool", "mouse", "move", str(x), str(y)]

        if window_id:
            command.extend(["--window-id", str(window_id)])

        result = self._run_command(command, timeout=1)

        success = result.get("status") == "success"
        message = result.get("message", "成功" if success else "未知错误")

        if success:
            self.logger.info(f"[GUI-Tool] {desc} 成功")
        else:
            self.logger.warning(f"[GUI-Tool] {desc} 失败: {message}")

        return success, message

    def mouse_move_cell(self, cell: str, window_id: int) -> Tuple[bool, str]:
        self.logger.info(f"[GUI-Tool] 鼠标移动到单元格 {cell} (窗口 {window_id})")
        command = ["gui-tool", "mouse", "move", "--cell", cell, "--window-id", str(window_id)]
        result = self._run_command(command, timeout=1)

        success = result.get("status") == "success"
        message = result.get("message", "成功" if success else "未知错误")

        if success:
            self.logger.info(f"[GUI-Tool] 鼠标移动到单元格 {cell} 成功")
        else:
            self.logger.warning(f"[GUI-Tool] 鼠标移动到单元格 {cell} 失败: {message}")

        return success, message

    def key_type(self, text: str, window_id: Optional[int] = None) -> Tuple[bool, str]:
        desc = f"输入文本 (长度: {len(text)})"
        if window_id:
            desc += f" (窗口 {window_id})"

        self.logger.info(f"[GUI-Tool] {desc}")
        command = ["gui-tool", "key", "type", text]

        if window_id:
            command.extend(["--window-id", str(window_id)])

        result = self._run_command(command, timeout=3)

        success = result.get("status") == "success"
        message = result.get("message", "成功" if success else "未知错误")

        if success:
            self.logger.info(f"[GUI-Tool] {desc} 成功")
        else:
            self.logger.warning(f"[GUI-Tool] {desc} 失败: {message}")

        return success, message

    def key_press(self, key_combo: str, window_id: Optional[int] = None) -> Tuple[bool, str]:
        desc = f"按键组合: {key_combo}"
        if window_id:
            desc += f" (窗口 {window_id})"

        self.logger.info(f"[GUI-Tool] {desc}")
        command = ["gui-tool", "key", "press", key_combo]

        if window_id:
            command.extend(["--window-id", str(window_id)])

        result = self._run_command(command, timeout=1)

        success = result.get("status") == "success"
        message = result.get("message", "成功" if success else "未知错误")

        if success:
            self.logger.info(f"[GUI-Tool] {desc} 成功")
        else:
            self.logger.warning(f"[GUI-Tool] {desc} 失败: {message}")

        return success, message

    def clipboard_get(self) -> str:
        self.logger.info(f"[GUI-Tool] 获取剪贴板内容")
        command = ["gui-tool", "clipboard", "get"]
        result = self._run_command(command, timeout=1)

        if result.get("status") == "success":
            content = result.get("content", "")
            self.logger.info(f"[GUI-Tool] 剪贴板内容长度: {len(content)}")
            return content
        return ""

    def clipboard_set(self, text: str) -> Tuple[bool, str]:
        self.logger.info(f"[GUI-Tool] 设置剪贴板内容 (长度: {len(text)})")
        command = ["gui-tool", "clipboard", "set", text]
        result = self._run_command(command, timeout=1)

        success = result.get("status") == "success"
        message = result.get("message", "成功" if success else "未知错误")

        if success:
            self.logger.info(f"[GUI-Tool] 设置剪贴板成功")
        else:
            self.logger.warning(f"[GUI-Tool] 设置剪贴板失败: {message}")

        return success, message

    def get_version(self) -> str:
        command = ["gui-tool", "version"]
        result = self._run_command(command, timeout=1)

        if result.get("status") == "success":
            version = result.get("version", "")
            self.logger.info(f"[GUI-Tool] 版本: {version}")
            return version
        return ""


def get_gui_tool() -> GUIToolWrapper:
    return GUIToolWrapper()
