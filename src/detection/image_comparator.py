import os
import threading
from datetime import datetime
from typing import Dict, List, Optional, Tuple

from PIL import Image
import numpy as np

from src.utils.config_loader import get_config
from src.utils.logger import get_logger


class ImageComparator:
    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if ImageComparator._initialized:
            return
        ImageComparator._initialized = True

        self.config = get_config()
        self.logger = get_logger()
        self.ui_change_threshold = self.config.get("detection.ui_change_threshold", 0.95)
        self.deadlock_threshold = self.config.get("detection.deadlock_threshold", 300)

        self._window_history: Dict[int, List[Tuple[str, datetime]]] = {}
        self._lock = threading.Lock()

    def load_image(self, image_path: str) -> Optional[np.ndarray]:
        try:
            with Image.open(image_path) as img:
                img_array = np.array(img.convert("RGB"))
            return img_array
        except Exception as e:
            self.logger.exception(f"Error loading image {image_path}: {e}")
            return None

    def calculate_similarity(self, img1_path: str, img2_path: str) -> float:
        self.logger.info(f"\n  [图像对比] 开始计算相似度...")
        self.logger.info(f"  [图像对比] 图片1: {img1_path}")
        self.logger.info(f"  [图像对比] 图片2: {img2_path}")

        img1 = self.load_image(img1_path)
        img2 = self.load_image(img2_path)

        if img1 is None or img2 is None:
            self.logger.warning("  [图像对比] 图片加载失败，相似度设为 0.0")
            return 0.0

        self.logger.info(f"  [图像对比] 图片1形状: {img1.shape}")
        self.logger.info(f"  [图像对比] 图片2形状: {img2.shape}")

        if img1.shape != img2.shape:
            self.logger.warning(f"  [图像对比] 图片形状不同，相似度设为 0.0")
            return 0.0

        mse = np.mean((img1 - img2) ** 2)
        self.logger.info(f"  [图像对比] 均方误差 (MSE): {mse:.6f}")

        if mse == 0:
            self.logger.info("  [图像对比] 图片完全相同，相似度为 1.0")
            return 1.0

        max_pixel = 255.0
        similarity = 1.0 - (mse / (max_pixel ** 2))

        self.logger.info(f"  [图像对比] 计算相似度: {similarity:.6f}")
        self.logger.info(f"  [图像对比] 阈值: {self.ui_change_threshold}")

        if similarity < self.ui_change_threshold:
            self.logger.info(f"  [图像对比] 结论: 检测到UI变化 (相似度 {similarity:.4f} < 阈值 {self.ui_change_threshold})")
        else:
            self.logger.info(f"  [图像对比] 结论: 无显著变化 (相似度 {similarity:.4f} >= 阈值 {self.ui_change_threshold})")

        return float(similarity)

    def has_significant_change(self, img1_path: str, img2_path: str) -> bool:
        similarity = self.calculate_similarity(img1_path, img2_path)
        return similarity < self.ui_change_threshold

    def add_to_history(self, window_id: int, screenshot_path: str):
        self.logger.info(f"  [历史记录] 添加截图到窗口 {window_id} 的历史记录")

        with self._lock:
            if window_id not in self._window_history:
                self._window_history[window_id] = []
                self.logger.info(f"  [历史记录] 为窗口 {window_id} 创建新的历史记录列表")

            history_len_before = len(self._window_history[window_id])
            self._window_history[window_id].append((screenshot_path, datetime.now()))

            if len(self._window_history[window_id]) > 10:
                removed = self._window_history[window_id][0]
                self._window_history[window_id] = self._window_history[window_id][-10:]
                self.logger.info(f"  [历史记录] 历史记录超过10条，移除最旧的: {removed[0]}")

            history_len_after = len(self._window_history[window_id])
            self.logger.info(f"  [历史记录] 窗口 {window_id} 历史记录数量: {history_len_before} -> {history_len_after}")

    def get_last_screenshot(self, window_id: int) -> Optional[Tuple[str, datetime]]:
        with self._lock:
            if window_id in self._window_history and len(self._window_history[window_id]) > 0:
                last_entry = self._window_history[window_id][-1]
                self.logger.debug(f"  [历史记录] 窗口 {window_id} 最后截图: {last_entry[0]}")
                return last_entry
        self.logger.info(f"  [历史记录] 窗口 {window_id} 没有历史记录")
        return None

    def check_deadlock(self, window_id: int) -> bool:
        self.logger.info(f"\n  [死锁检测] 检查窗口 {window_id} 是否存在死锁...")

        with self._lock:
            if window_id not in self._window_history or len(self._window_history[window_id]) < 2:
                self.logger.info(f"  [死锁检测] 窗口 {window_id} 历史记录不足 (< 2条)，跳过死锁检测")
                return False

            history = self._window_history[window_id]
            first_screenshot, first_time = history[0]
            last_screenshot, last_time = history[-1]

            time_diff = (last_time - first_time).total_seconds()
            self.logger.info(f"  [死锁检测] 历史记录时间跨度: {time_diff:.0f} 秒")
            self.logger.info(f"  [死锁检测] 死锁阈值: {self.deadlock_threshold} 秒")

            if time_diff < self.deadlock_threshold:
                self.logger.info(f"  [死锁检测] 时间跨度 ({time_diff:.0f}s) < 阈值 ({self.deadlock_threshold}s)，无死锁")
                return False

            self.logger.info(f"  [死锁检测] 开始比较连续截图 (共 {len(history)} 条记录)...")

            all_same = True
            for i in range(1, len(history)):
                prev_screenshot = history[i-1][0]
                curr_screenshot = history[i][0]
                prev_time = history[i-1][1]
                curr_time = history[i][1]

                self.logger.info(f"\n  [死锁检测] 比较截图 {i}/{len(history)-1}:")
                self.logger.info(f"    截图{ i-1 }: {prev_screenshot} ({prev_time.strftime('%H:%M:%S')})")
                self.logger.info(f"    截图{ i }: {curr_screenshot} ({curr_time.strftime('%H:%M:%S')})")

                if os.path.exists(prev_screenshot) and os.path.exists(curr_screenshot):
                    similarity = self.calculate_similarity(prev_screenshot, curr_screenshot)
                    self.logger.info(f"    相似度: {similarity:.6f}")

                    if similarity < 0.99:
                        self.logger.info(f"    结论: 检测到变化，无死锁")
                        all_same = False
                        break
                    else:
                        self.logger.info(f"    结论: 无显著变化")
                else:
                    self.logger.warning(f"    警告: 截图文件不存在，跳过比较")

            if all_same:
                self.logger.warning(
                    f"\n  [死锁检测] ⚠️ 潜在死锁检测到!"
                    f"\n  [死锁检测] 窗口 {window_id} 在 {time_diff:.0f} 秒内没有显著变化"
                    f"\n  [死锁检测] 历史记录数量: {len(history)}"
                )
                return True

            self.logger.info(f"\n  [死锁检测] 结论: 无死锁 (检测到变化)")
            return False

    def compare_with_previous(self, window_id: int, new_screenshot_path: str) -> Tuple[bool, float]:
        self.logger.info(f"\n" + "-"*60)
        self.logger.info(f"  [对比分析] 窗口 {window_id} 截图对比分析")
        self.logger.info("-"*60)

        last_entry = self.get_last_screenshot(window_id)

        if last_entry is None:
            self.logger.info(f"  [对比分析] 窗口 {window_id} 没有历史记录，这是第一张截图")
            self.logger.info(f"  [对比分析] 新截图: {new_screenshot_path}")
            self.add_to_history(window_id, new_screenshot_path)
            self.logger.info(f"  [对比分析] 已添加到历史记录，标记为 '有变化' (首次)")
            return (True, 0.0)

        last_screenshot_path, last_time = last_entry
        self.logger.info(f"  [对比分析] 上一张截图: {last_screenshot_path}")
        self.logger.info(f"  [对比分析] 上一张截图时间: {last_time.strftime('%Y-%m-%d %H:%M:%S')}")
        self.logger.info(f"  [对比分析] 当前截图: {new_screenshot_path}")

        if not os.path.exists(last_screenshot_path):
            self.logger.warning(f"  [对比分析] 上一张截图文件不存在: {last_screenshot_path}")
            self.logger.info(f"  [对比分析] 将当前截图添加到历史记录，标记为 '有变化'")
            self.add_to_history(window_id, new_screenshot_path)
            return (True, 0.0)

        self.logger.info(f"\n  [对比分析] 开始计算两张截图的相似度...")
        similarity = self.calculate_similarity(last_screenshot_path, new_screenshot_path)
        has_changed = similarity < self.ui_change_threshold

        self.logger.info(f"\n  [对比分析] 最终结论:")
        if has_changed:
            self.logger.info(f"    ✓ UI发生变化 (相似度 {similarity:.4f} < 阈值 {self.ui_change_threshold})")
        else:
            self.logger.info(f"    ✗ UI无显著变化 (相似度 {similarity:.4f} >= 阈值 {self.ui_change_threshold})")

        self.add_to_history(window_id, new_screenshot_path)
        self.logger.info(f"  [对比分析] 已将当前截图添加到历史记录")

        return (has_changed, similarity)

    def clear_history(self, window_id: Optional[int] = None):
        with self._lock:
            if window_id is not None:
                if window_id in self._window_history:
                    history_len = len(self._window_history[window_id])
                    del self._window_history[window_id]
                    self.logger.info(f"  [历史记录] 已清除窗口 {window_id} 的 {history_len} 条历史记录")
            else:
                total_count = sum(len(h) for h in self._window_history.values())
                self._window_history.clear()
                self.logger.info(f"  [历史记录] 已清除所有窗口的 {total_count} 条历史记录")


def get_image_comparator() -> ImageComparator:
    return ImageComparator()
