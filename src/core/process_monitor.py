import threading
import time
from typing import Any, Dict, List, Optional

from src.core.window_manager import get_window_manager
from src.utils.config_loader import get_config
from src.utils.gui_tool_wrapper import get_gui_tool
from src.utils.logger import get_logger


class ProcessMonitor:
    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if ProcessMonitor._initialized:
            return
        ProcessMonitor._initialized = True

        self.config = get_config()
        self.gui_tool = get_gui_tool()
        self.logger = get_logger()
        self.window_manager = get_window_manager()
        self.target_process = self.config.get("process_monitor.target_process", "Trae CN.exe")
        self.check_interval = self.config.get("process_monitor.check_interval", 5)
        self.window_maximize = self.config.get("process_monitor.window_maximize", True)

        self._monitored_windows: Dict[int, Dict[str, Any]] = {}
        self._monitoring = False
        self._monitor_thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()

        self._print_config_summary()

    def _print_config_summary(self):
        self.logger.info("\n" + "="*70)
        self.logger.info("  进程监控器初始化完成")
        self.logger.info("="*70)
        self.logger.info(f"  目标进程: {self.target_process}")
        self.logger.info(f"  检查间隔: {self.check_interval} 秒")
        self.logger.info(f"  新窗口自动最大化: {self.window_maximize}")
        self.logger.info("="*70 + "\n")

    def get_all_windows(self) -> List[Dict[str, Any]]:
        return self.gui_tool.list_windows()

    def get_target_windows(self) -> List[Dict[str, Any]]:
        all_windows = self.get_all_windows()
        target_windows = []

        for window in all_windows:
            process_name = window.get("process", "").lower()
            target_lower = self.target_process.lower()

            if target_lower in process_name or process_name == target_lower:
                if window.get("title") or window.get("bounds"):
                    target_windows.append(window)

        self.logger.info(f"[进程监控] 找到 {len(target_windows)} 个目标窗口: {self.target_process}")
        return target_windows

    def _handle_new_window(self, window_id: int, window: Dict[str, Any]):
        window_title = window.get('title', 'Unknown')

        self.logger.info(f"\n{'='*60}")
        self.logger.info(f"  [新窗口检测] 发现新窗口: ID={window_id}")
        self.logger.info(f"  [新窗口检测] 标题: {window_title}")
        self.logger.info(f"{'='*60}")

        if self.window_maximize:
            self.logger.info(f"\n  [新窗口处理] 配置要求最大化新窗口...")
            self.logger.info(f"  [新窗口处理] 步骤 1: 激活窗口...")

            success, message = self.window_manager.maximize_window(window_id)

            if success:
                self.logger.info(f"  [新窗口处理] ✓ 窗口已成功最大化")
            else:
                self.logger.warning(f"  [新窗口处理] ⚠ 窗口最大化失败: {message}")
                self.logger.warning(f"  [新窗口处理] 但仍将继续监控此窗口")
        else:
            self.logger.info(f"\n  [新窗口处理] 配置设置为不自动最大化，跳过")

        self.logger.info(f"\n  [新窗口处理] ✓ 窗口已添加到监控列表\n")

    def update_monitored_windows(self):
        with self._lock:
            target_windows = self.get_target_windows()
            current_window_ids = set()
            new_windows_count = 0

            for window in target_windows:
                window_id = window.get("id")
                if window_id is not None:
                    current_window_ids.add(window_id)
                    if window_id not in self._monitored_windows:
                        self._monitored_windows[window_id] = window
                        self._handle_new_window(window_id, window)
                        new_windows_count += 1

            removed_windows = set(self._monitored_windows.keys()) - current_window_ids
            for window_id in removed_windows:
                window_info = self._monitored_windows.get(window_id, {})
                window_title = window_info.get('title', 'Unknown')
                del self._monitored_windows[window_id]
                self.logger.info(f"\n{'='*60}")
                self.logger.info(f"  [窗口移除] 窗口已关闭: ID={window_id}")
                self.logger.info(f"  [窗口移除] 标题: {window_title}")
                self.logger.info(f"{'='*60}\n")

            if new_windows_count > 0:
                self.logger.info(f"[进程监控] 本次检测到 {new_windows_count} 个新窗口")

    def get_monitored_windows(self) -> Dict[int, Dict[str, Any]]:
        with self._lock:
            return self._monitored_windows.copy()

    def _monitor_loop(self):
        self.logger.info("\n" + "="*70)
        self.logger.info("  进程监控线程已启动")
        self.logger.info(f"  检查间隔: {self.check_interval} 秒")
        self.logger.info(f"  目标进程: {self.target_process}")
        self.logger.info("="*70 + "\n")

        while self._monitoring:
            try:
                self.update_monitored_windows()
                time.sleep(self.check_interval)
            except Exception as e:
                self.logger.exception(f"[进程监控] 监控循环中发生错误: {e}")
                time.sleep(self.check_interval)

        self.logger.info("[进程监控] 进程监控线程已停止")

    def start_monitoring(self):
        if self._monitoring:
            self.logger.warning("[进程监控] ⚠ 进程监控已经在运行中")
            return

        self._monitoring = True
        self._monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._monitor_thread.start()

        self.logger.info("\n" + "="*70)
        self.logger.info("  ✓ 进程监控服务已启动")
        self.logger.info("="*70 + "\n")

    def stop_monitoring(self):
        self._monitoring = False
        if self._monitor_thread:
            self._monitor_thread.join(timeout=10)

        self.logger.info("\n" + "="*70)
        self.logger.info("  ✓ 进程监控服务已停止")
        self.logger.info("="*70 + "\n")

    def is_monitoring(self) -> bool:
        return self._monitoring


def get_process_monitor() -> ProcessMonitor:
    return ProcessMonitor()
