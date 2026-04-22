import os
import threading
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

from src.core.process_monitor import get_process_monitor
from src.core.scheduler import get_scheduler
from src.core.window_manager import get_window_manager
from src.utils.config_loader import get_config
from src.utils.logger import get_logger


class ScreenshotManager:
    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if ScreenshotManager._initialized:
            return
        ScreenshotManager._initialized = True

        self.config = get_config()
        self.logger = get_logger()
        self.process_monitor = get_process_monitor()
        self.window_manager = get_window_manager()
        self.scheduler = get_scheduler()

        self.storage_path = self.config.get("screenshot.storage_path", "./screenshots")
        self.max_retention_days = self.config.get("screenshot.max_retention_days", 7)
        self.file_format = self.config.get("screenshot.file_format", "png")
        self.screenshot_interval = self.config.get("scheduler.screenshot_interval", 10)

        self._screenshot_callbacks: List[Callable] = []
        self._lock = threading.Lock()
        self._last_screenshots: Dict[int, str] = {}
        self._polling_count: int = 0

        if not os.path.exists(self.storage_path):
            os.makedirs(self.storage_path, exist_ok=True)

    def register_screenshot_callback(self, callback: Callable):
        with self._lock:
            if callback not in self._screenshot_callbacks:
                self._screenshot_callbacks.append(callback)
                self.logger.info(f"Registered screenshot callback: {callback}")

    def unregister_screenshot_callback(self, callback: Callable):
        with self._lock:
            if callback in self._screenshot_callbacks:
                self._screenshot_callbacks.remove(callback)
                self.logger.info(f"Unregistered screenshot callback: {callback}")

    def _notify_screenshot_callbacks(self, window_id: int, screenshot_path: str, timestamp: datetime):
        self.logger.info(f"[回调通知] 准备通知截图回调: window_id={window_id}")

        with self._lock:
            callbacks = self._screenshot_callbacks.copy()

        callback_count = 0
        for callback in callbacks:
            try:
                callback(window_id, screenshot_path, timestamp)
                callback_count += 1
                self.logger.info(f"[回调通知] 回调执行成功: {callback}")
            except Exception as e:
                self.logger.exception(f"[回调通知] 回调执行失败: {callback}, Error: {e}")

        self.logger.info(f"[回调通知] 完成通知 {callback_count}/{len(callbacks)} 个回调")

    def get_window_screenshot_dir(self, window_id: int) -> str:
        window_dir = os.path.join(self.storage_path, str(window_id))
        if not os.path.exists(window_dir):
            os.makedirs(window_dir, exist_ok=True)
        return window_dir

    def generate_screenshot_filename(self, window_id: int, timestamp: Optional[datetime] = None) -> str:
        if timestamp is None:
            timestamp = datetime.now()
        timestamp_str = timestamp.strftime("%Y%m%d_%H%M%S_%f")
        return f"{window_id}_{timestamp_str}.{self.file_format}"

    def take_screenshot(self, window_id: int) -> Optional[str]:
        timestamp = datetime.now()
        window_dir = self.get_window_screenshot_dir(window_id)
        filename = self.generate_screenshot_filename(window_id, timestamp)
        screenshot_path = os.path.join(window_dir, filename)

        self.logger.info(f"  [截图] 开始截取窗口: ID={window_id}")
        self.logger.info(f"  [截图] 目标路径: {screenshot_path}")

        success = self.window_manager.screenshot_window(window_id, screenshot_path)

        if success and os.path.exists(screenshot_path):
            file_size = os.path.getsize(screenshot_path)
            self.logger.info(f"  [截图] 保存成功: {screenshot_path} ({file_size} 字节)")

            with self._lock:
                self._last_screenshots[window_id] = screenshot_path

            self.logger.info(f"  [截图] 准备通知回调...")
            self._notify_screenshot_callbacks(window_id, screenshot_path, timestamp)

            return screenshot_path
        else:
            self.logger.warning(f"  [截图] 保存失败: ID={window_id}")
            return None

    def _get_windows_to_screenshot(self) -> Dict[int, Dict[str, Any]]:
        self.logger.info("  [窗口获取] 尝试获取监控中的窗口...")
        monitored_windows = self.process_monitor.get_monitored_windows()

        if monitored_windows:
            self.logger.info(f"  [窗口获取] 从监控列表获取到 {len(monitored_windows)} 个窗口")
            for wid, winfo in monitored_windows.items():
                self.logger.info(f"    * ID: {wid}, Title: {winfo.get('title', 'N/A')}")
            return monitored_windows

        self.logger.info("  [窗口获取] 监控列表为空，尝试直接获取目标窗口...")
        target_windows = self.process_monitor.get_target_windows()

        if target_windows:
            result = {}
            for win in target_windows:
                window_id = win.get('id')
                if window_id is not None:
                    result[window_id] = win
            self.logger.info(f"  [窗口获取] 直接获取到 {len(result)} 个目标窗口")
            for wid, winfo in result.items():
                self.logger.info(f"    * ID: {wid}, Title: {winfo.get('title', 'N/A')}")
            return result

        self.logger.warning("  [窗口获取] 没有找到任何目标窗口!")
        return {}

    def take_screenshot_all_windows(self) -> Dict[int, Optional[str]]:
        self.logger.info("  [批量截图] 开始批量截图...")

        windows = self._get_windows_to_screenshot()

        if not windows:
            self.logger.warning("  [批量截图] 没有找到需要截图的窗口!")
            return {}

        results = {}
        success_count = 0
        fail_count = 0

        for window_id, window_info in windows.items():
            self.logger.info(f"\n  [批量截图] 处理窗口 {window_id}: {window_info.get('title', 'N/A')}")

            result = self.take_screenshot(window_id)
            results[window_id] = result

            if result:
                success_count += 1
            else:
                fail_count += 1

        self.logger.info(f"\n  [批量截图] 完成: 成功 {success_count}, 失败 {fail_count}")
        return results

    def get_last_screenshot(self, window_id: int) -> Optional[str]:
        with self._lock:
            return self._last_screenshots.get(window_id)

    def get_all_last_screenshots(self) -> Dict[int, str]:
        with self._lock:
            return self._last_screenshots.copy()

    def _scheduled_screenshot_task(self):
        self._polling_count += 1
        poll_start_time = datetime.now()

        self.logger.info("\n" + "="*70)
        self.logger.info(f"[定时轮询] 第 {self._polling_count} 次轮询开始")
        self.logger.info(f"[定时轮询] 开始时间: {poll_start_time.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]}")
        self.logger.info("="*70)

        try:
            self.logger.info("\n[定时轮询] 步骤 1: 获取当前窗口列表...")
            windows = self._get_windows_to_screenshot()

            if not windows:
                self.logger.warning("[定时轮询] 没有检测到目标窗口，跳过本次轮询")
            else:
                self.logger.info(f"\n[定时轮询] 步骤 2: 开始截图 {len(windows)} 个窗口...")
                results = self.take_screenshot_all_windows()

                self.logger.info("\n[定时轮询] 步骤 3: 截图结果汇总...")
                for wid, path in results.items():
                    if path:
                        self.logger.info(f"  ✓ 窗口 {wid}: {path}")
                    else:
                        self.logger.info(f"  ✗ 窗口 {wid}: 截图失败")

        except Exception as e:
            self.logger.exception(f"[定时轮询] 执行过程中发生错误: {e}")

        poll_end_time = datetime.now()
        poll_duration = (poll_end_time - poll_start_time).total_seconds()

        self.logger.info("\n" + "="*70)
        self.logger.info(f"[定时轮询] 第 {self._polling_count} 次轮询结束")
        self.logger.info(f"[定时轮询] 结束时间: {poll_end_time.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]}")
        self.logger.info(f"[定时轮询] 耗时: {poll_duration:.3f} 秒")
        self.logger.info("="*70 + "\n")

    def start_scheduled_screenshots(self):
        job_id = "scheduled_screenshots"

        self.logger.info("\n" + "="*70)
        self.logger.info("[定时截图] 启动定时截图任务")
        self.logger.info(f"[定时截图] 任务ID: {job_id}")
        self.logger.info(f"[定时截图] 执行间隔: {self.screenshot_interval} 秒")
        self.logger.info("="*70 + "\n")

        if self.scheduler.add_interval_job(
            job_id,
            self._scheduled_screenshot_task,
            self.screenshot_interval
        ):
            self.logger.info(f"[定时截图] 任务添加成功，将每 {self.screenshot_interval} 秒执行一次")
        else:
            self.logger.error("[定时截图] 任务添加失败!")

    def stop_scheduled_screenshots(self):
        job_id = "scheduled_screenshots"
        self.logger.info(f"[定时截图] 停止定时截图任务: {job_id}")
        self.scheduler.remove_job(job_id)
        self.logger.info("[定时截图] 任务已停止")

    def cleanup_old_screenshots(self):
        import shutil
        from datetime import timedelta

        cutoff_time = datetime.now() - timedelta(days=self.max_retention_days)
        self.logger.info(f"[清理] 清理 {self.max_retention_days} 天前的截图")

        if not os.path.exists(self.storage_path):
            self.logger.info("[清理] 截图目录不存在，跳过清理")
            return

        removed_count = 0
        for window_dir_name in os.listdir(self.storage_path):
            window_dir = os.path.join(self.storage_path, window_dir_name)
            if not os.path.isdir(window_dir):
                continue

            for filename in os.listdir(window_dir):
                file_path = os.path.join(window_dir, filename)
                try:
                    file_mtime = datetime.fromtimestamp(os.path.getmtime(file_path))
                    if file_mtime < cutoff_time:
                        os.remove(file_path)
                        removed_count += 1
                        self.logger.info(f"[清理] 移除旧截图: {file_path}")
                except Exception as e:
                    self.logger.warning(f"[清理] 检查文件失败 {file_path}: {e}")

            try:
                if not os.listdir(window_dir):
                    os.rmdir(window_dir)
                    self.logger.info(f"[清理] 移除空目录: {window_dir}")
            except Exception as e:
                self.logger.warning(f"[清理] 移除目录失败 {window_dir}: {e}")

        self.logger.info(f"[清理] 完成，共移除 {removed_count} 个文件")


def get_screenshot_manager() -> ScreenshotManager:
    return ScreenshotManager()
