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
            success, message = self.gui_tool.raise_window(window_id)

            if success:
                self.logger.info(f"  [激活窗口] ✓ 窗口激活成功: ID={window_id}")
            else:
                self.logger.warning(f"  [激活窗口] ✗ 窗口激活失败: ID={window_id}, 原因: {message}")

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

    def prepare_window_for_screenshot(self, window_id: int, window_title: str = "Unknown") -> Tuple[bool, str]:
        self.logger.info(f"\n{'='*50}")
        self.logger.info(f"  [窗口准备] 准备截图: ID={window_id}, 标题={window_title}")
        self.logger.info(f"{'='*50}")

        self.logger.info(f"\n  [窗口准备] 步骤 1: 尝试激活窗口...")
        raise_success, raise_msg = self.raise_window(window_id)

        if raise_success:
            self.logger.info(f"  [窗口准备] ✓ 窗口激活成功")
            self.logger.info(f"  [窗口准备] 等待 0.3 秒确保窗口稳定...")
            time.sleep(0.3)
            return True, "窗口准备完成"

        self.logger.warning(f"  [窗口准备] ✗ 激活窗口失败: {raise_msg}")
        self.logger.info(f"  [窗口准备] 步骤 2: 尝试其他方法...")

        self.logger.info(f"  [窗口准备] 步骤 2a: 尝试最大化窗口...")
        max_success, max_msg = self.maximize_window(window_id)

        if max_success:
            self.logger.info(f"  [窗口准备] ✓ 最大化窗口成功")
            self.logger.info(f"  [窗口准备] 等待 0.3 秒确保窗口稳定...")
            time.sleep(0.3)

            self.logger.info(f"  [窗口准备] 步骤 2b: 再次激活窗口...")
            raise_success2, raise_msg2 = self.raise_window(window_id)

            if raise_success2:
                self.logger.info(f"  [窗口准备] ✓ 再次激活成功")
                return True, "窗口准备完成（最大化后激活）"
            else:
                self.logger.warning(f"  [窗口准备] ⚠ 再次激活失败，但继续尝试截图")
                return True, "最大化成功，尝试截图"

        self.logger.warning(f"  [窗口准备] ✗ 最大化窗口也失败: {max_msg}")
        self.logger.info(f"  [窗口准备] 步骤 3: 尝试恢复窗口...")

        restore_success, restore_msg = self.restore_window(window_id)

        if restore_success:
            self.logger.info(f"  [窗口准备] ✓ 恢复窗口成功")
            self.logger.info(f"  [窗口准备] 等待 0.3 秒确保窗口稳定...")
            time.sleep(0.3)

            self.logger.info(f"  [窗口准备] 步骤 3a: 再次激活窗口...")
            raise_success3, raise_msg3 = self.raise_window(window_id)

            if raise_success3:
                self.logger.info(f"  [窗口准备] ✓ 再次激活成功")
                return True, "窗口准备完成（恢复后激活）"
            else:
                self.logger.warning(f"  [窗口准备] ⚠ 再次激活失败，但继续尝试截图")
                return True, "恢复成功，尝试截图"

        self.logger.warning(f"  [窗口准备] ✗ 所有方法都失败了")
        self.logger.warning(f"  [窗口准备] ⚠ 但仍将尝试直接截图...")
        return True, "所有准备方法失败，尝试直接截图"

    def screenshot_window(self, window_id: int, output_path: str, grid: bool = False,
                          cell: Optional[str] = None, prepare_window: bool = True) -> Tuple[bool, str]:
        with self._lock:
            window_info = self.get_window_info(window_id)
            window_title = window_info.get('title', 'Unknown') if window_info else 'Unknown'

            self.logger.info(f"\n{'='*60}")
            self.logger.info(f"  [截图流程] 开始截图窗口: ID={window_id}")
            self.logger.info(f"  [截图流程] 窗口标题: {window_title}")
            self.logger.info(f"  [截图流程] 输出路径: {output_path}")
            self.logger.info(f"{'='*60}")

            if prepare_window:
                self.logger.info(f"\n  [截图流程] 阶段 1: 准备窗口...")
                prepare_success, prepare_msg = self.prepare_window_for_screenshot(window_id, window_title)
                self.logger.info(f"  [截图流程] 窗口准备结果: {prepare_msg}")

            self.logger.info(f"\n  [截图流程] 阶段 2: 执行截图命令...")
            success, message = self.gui_tool.screenshot_window(window_id, output_path, grid, cell)

            if success:
                if os.path.exists(output_path):
                    file_size = os.path.getsize(output_path)
                    self.logger.info(f"  [截图流程] ✓ 截图成功!")
                    self.logger.info(f"  [截图流程] 保存路径: {output_path}")
                    self.logger.info(f"  [截图流程] 文件大小: {file_size} 字节")
                else:
                    self.logger.warning(f"  [截图流程] ⚠ 命令返回成功但文件不存在")
                    success = False
                    message = "文件不存在"
            else:
                self.logger.error(f"  [截图流程] ✗ 截图失败!")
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
