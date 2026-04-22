import time
import threading
from typing import Any, Dict, List, Optional, Tuple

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

    def raise_window(self, window_id: int) -> Tuple[bool, str]:
        with self._lock:
            self.logger.info(f"[窗口管理] 激活窗口: ID={window_id}")
            success, message = self.gui_tool.raise_window(window_id)

            if success:
                self.logger.info(f"[窗口管理] 窗口激活成功: ID={window_id}")
            else:
                self.logger.warning(f"[窗口管理] 窗口激活失败: ID={window_id}, 原因: {message}")

            return success, message

    def restore_window(self, window_id: int) -> Tuple[bool, str]:
        with self._lock:
            self.logger.info(f"[窗口管理] 恢复窗口（从最小化）: ID={window_id}")

            raise_success, raise_msg = self.gui_tool.raise_window(window_id)
            if not raise_success:
                self.logger.warning(f"[窗口管理] 无法激活窗口，跳过恢复: {raise_msg}")
                return False, raise_msg

            time.sleep(0.1)

            success, message = self.gui_tool.key_press("win+down")

            if success:
                self.logger.info(f"[窗口管理] 窗口恢复成功: ID={window_id}")
            else:
                self.logger.warning(f"[窗口管理] 窗口恢复失败: ID={window_id}, 原因: {message}")

            return success, message

    def maximize_window(self, window_id: int) -> Tuple[bool, str]:
        with self._lock:
            self.logger.info(f"[窗口管理] 最大化窗口: ID={window_id}")

            raise_success, raise_msg = self.gui_tool.raise_window(window_id)
            if not raise_success:
                self.logger.warning(f"[窗口管理] 无法激活窗口，跳过最大化: {raise_msg}")
                return False, raise_msg

            time.sleep(0.2)

            success, message = self.gui_tool.key_press("win+up")
            if success:
                self.logger.info(f"[窗口管理] 窗口最大化成功: ID={window_id}")
            else:
                self.logger.warning(f"[窗口管理] 窗口最大化失败: ID={window_id}, 原因: {message}")

            return success, message

    def prepare_window_for_screenshot(self, window_id: int, maximize: bool = True) -> Tuple[bool, str]:
        with self._lock:
            self.logger.info(f"\n  [窗口准备] 准备窗口截图: ID={window_id}")
            self.logger.info(f"  [窗口准备] 是否最大化: {maximize}")

            raise_success, raise_msg = self.gui_tool.raise_window(window_id)

            if not raise_success:
                self.logger.warning(f"  [窗口准备] ⚠ 无法激活窗口: {raise_msg}")
                self.logger.warning(f"  [窗口准备] 尝试继续截图...")
                return True, f"激活窗口失败但继续: {raise_msg}"

            self.logger.info(f"  [窗口准备] ✓ 窗口已激活，等待 0.3 秒...")
            time.sleep(0.3)

            if maximize:
                self.logger.info(f"  [窗口准备] 尝试最大化窗口...")
                max_success, max_msg = self.gui_tool.key_press("win+up")

                if max_success:
                    self.logger.info(f"  [窗口准备] ✓ 窗口已最大化")
                else:
                    self.logger.warning(f"  [窗口准备] ⚠ 最大化失败: {max_msg}，但继续截图...")

                time.sleep(0.2)

            self.logger.info(f"  [窗口准备] ✓ 窗口准备完成，可以截图")
            return True, "窗口准备完成"

    def maximize_all_windows(self, window_ids: List[int]) -> Dict[int, Dict[str, Any]]:
        self.logger.info(f"[窗口管理] 最大化 {len(window_ids)} 个窗口...")

        results = {}
        success_count = 0
        fail_count = 0

        for window_id in window_ids:
            self.logger.info(f"\n[窗口管理] 处理窗口 {window_id}")
            success, message = self.maximize_window(window_id)

            results[window_id] = {
                "success": success,
                "message": message
            }

            if success:
                success_count += 1
            else:
                fail_count += 1

        self.logger.info(f"\n[窗口管理] 最大化完成: 成功 {success_count}, 失败 {fail_count}")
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
                          cell: Optional[str] = None, raise_first: bool = True,
                          maximize: bool = True) -> Tuple[bool, str]:
        with self._lock:
            self.logger.info(f"\n  [截图] 准备截图窗口: ID={window_id}")

            if raise_first:
                self.logger.info(f"  [截图] 步骤 1: 准备窗口（激活+最大化）...")
                prepare_success, prepare_msg = self.prepare_window_for_screenshot(window_id, maximize)

                if not prepare_success:
                    self.logger.warning(f"  [截图] ⚠ 窗口准备失败: {prepare_msg}")
                else:
                    self.logger.info(f"  [截图] ✓ 窗口准备完成")

            self.logger.info(f"  [截图] 步骤 2: 执行截图命令...")
            success, message = self.gui_tool.screenshot_window(window_id, output_path, grid, cell)

            if success:
                self.logger.info(f"  [截图] ✓ 截图成功: ID={window_id}")
            else:
                self.logger.error(f"  [截图] ✗ 截图失败: ID={window_id}, 原因: {message}")

            return success, message


def get_window_manager() -> WindowManager:
    return WindowManager()
