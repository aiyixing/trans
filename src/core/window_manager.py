import os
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
            self.logger.info(f"  [激活窗口] 尝试激活窗口: ID={window_id}")
            start_time = time.time()

            success, message = self.gui_tool.raise_window(window_id)

            elapsed = time.time() - start_time

            if success:
                self.logger.info(f"  [激活窗口] ✓ 窗口激活成功 (耗时: {elapsed:.2f}秒): ID={window_id}")
            else:
                self.logger.warning(f"  [激活窗口] ✗ 窗口激活失败 (耗时: {elapsed:.2f}秒): ID={window_id}, 原因: {message}")

            return success, message

    def restore_window(self, window_id: int) -> Tuple[bool, str]:
        with self._lock:
            self.logger.info(f"  [恢复窗口] 尝试恢复窗口（从最小化）: ID={window_id}")

            raise_success, raise_msg = self.gui_tool.raise_window(window_id)
            if not raise_success:
                self.logger.warning(f"  [恢复窗口] ✗ 无法激活窗口，跳过恢复: {raise_msg}")
                return False, raise_msg

            time.sleep(0.1)

            success, message = self.gui_tool.key_press("win+down")

            if success:
                self.logger.info(f"  [恢复窗口] ✓ 窗口恢复成功: ID={window_id}")
            else:
                self.logger.warning(f"  [恢复窗口] ✗ 窗口恢复失败: ID={window_id}, 原因: {message}")

            return success, message

    def maximize_window(self, window_id: int) -> Tuple[bool, str]:
        with self._lock:
            self.logger.info(f"  [最大化窗口] 尝试最大化窗口: ID={window_id}")

            raise_success, raise_msg = self.gui_tool.raise_window(window_id)
            if not raise_success:
                self.logger.warning(f"  [最大化窗口] ✗ 无法激活窗口，跳过最大化: {raise_msg}")
                return False, raise_msg

            time.sleep(0.2)

            success, message = self.gui_tool.key_press("win+up")
            if success:
                self.logger.info(f"  [最大化窗口] ✓ 窗口最大化成功: ID={window_id}")
            else:
                self.logger.warning(f"  [最大化窗口] ✗ 窗口最大化失败: ID={window_id}, 原因: {message}")

            return success, message

    def screenshot_window(self, window_id: int, output_path: str, grid: bool = False,
                          cell: Optional[str] = None, prepare_window: bool = True,
                          maximize: bool = True, foreground: bool = False,
                          restore: bool = False) -> Tuple[bool, str]:
        with self._lock:
            window_info = self.get_window_info(window_id)
            window_title = window_info.get('title', 'Unknown') if window_info else 'Unknown'

            self.logger.info(f"\n{'='*60}")
            self.logger.info(f"  [截图流程] 开始截图窗口: ID={window_id}")
            self.logger.info(f"  [截图流程] 窗口标题: {window_title}")
            self.logger.info(f"  [截图流程] 输出路径: {output_path}")
            self.logger.info(f"{'='*60}")

            if prepare_window:
                self.logger.info(f"\n  [截图流程] 阶段 1: 准备窗口参数...")
                self.logger.info(f"  [截图流程]   - maximize: {maximize} (截图时最大化)")
                self.logger.info(f"  [截图流程]   - foreground: {foreground} (截图时带到前台)")
                self.logger.info(f"  [截图流程]   - restore: {restore} (截图时恢复)")
                self.logger.info(f"\n  [截图流程] ⚠ 使用 gui-tool 截图新参数，不需要单独调用 raise_window")
            else:
                self.logger.info(f"\n  [截图流程] 跳过窗口准备，直接截图")

            self.logger.info(f"\n  [截图流程] 阶段 2: 执行截图命令（使用新参数）...")
            self.logger.info(f"  [截图流程] 命令: gui-tool screenshot --window-id {window_id} "
                           f"{'--maximize' if maximize else ''} "
                           f"{'--foreground' if foreground else ''} "
                           f"{'--restore' if restore else ''} "
                           f"--output {output_path}")

            start_time = time.time()
            success, message = self.gui_tool.screenshot_window(
                window_id, output_path, grid, cell,
                maximize=maximize, foreground=foreground, restore=restore
            )
            elapsed = time.time() - start_time

            if success:
                if os.path.exists(output_path):
                    file_size = os.path.getsize(output_path)
                    self.logger.info(f"  [截图流程] ✓ 截图成功! (耗时: {elapsed:.2f}秒)")
                    self.logger.info(f"  [截图流程] 保存路径: {output_path}")
                    self.logger.info(f"  [截图流程] 文件大小: {file_size} 字节")
                else:
                    self.logger.warning(f"  [截图流程] ⚠ 命令返回成功但文件不存在 (耗时: {elapsed:.2f}秒)")
                    success = False
                    message = "文件不存在"
            else:
                self.logger.error(f"  [截图流程] ✗ 截图失败! (耗时: {elapsed:.2f}秒)")
                self.logger.error(f"  [截图流程] 失败原因: {message}")

            return success, message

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


def get_window_manager() -> WindowManager:
    return WindowManager()
