import os
import threading
from datetime import datetime
from typing import Dict, List, Optional, Tuple

from PIL import Image
import numpy as np

from src.utils.config_loader import get_config
from src.utils.logger import get_logger


class ImageComparator:
    def __init__(self):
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
        img1 = self.load_image(img1_path)
        img2 = self.load_image(img2_path)

        if img1 is None or img2 is None:
            return 0.0

        if img1.shape != img2.shape:
            self.logger.warning(f"Images have different shapes: {img1.shape} vs {img2.shape}")
            return 0.0

        mse = np.mean((img1 - img2) ** 2)
        if mse == 0:
            return 1.0

        max_pixel = 255.0
        similarity = 1.0 - (mse / (max_pixel ** 2))

        return float(similarity)

    def has_significant_change(self, img1_path: str, img2_path: str) -> bool:
        similarity = self.calculate_similarity(img1_path, img2_path)
        return similarity < self.ui_change_threshold

    def add_to_history(self, window_id: int, screenshot_path: str):
        with self._lock:
            if window_id not in self._window_history:
                self._window_history[window_id] = []

            self._window_history[window_id].append((screenshot_path, datetime.now()))

            if len(self._window_history[window_id]) > 10:
                self._window_history[window_id] = self._window_history[window_id][-10:]

    def get_last_screenshot(self, window_id: int) -> Optional[Tuple[str, datetime]]:
        with self._lock:
            if window_id in self._window_history and len(self._window_history[window_id]) > 0:
                return self._window_history[window_id][-1]
        return None

    def check_deadlock(self, window_id: int) -> bool:
        with self._lock:
            if window_id not in self._window_history or len(self._window_history[window_id]) < 2:
                return False

            history = self._window_history[window_id]
            first_screenshot, first_time = history[0]
            last_screenshot, last_time = history[-1]

            time_diff = (last_time - first_time).total_seconds()

            if time_diff < self.deadlock_threshold:
                return False

            all_same = True
            for i in range(1, len(history)):
                prev_screenshot = history[i-1][0]
                curr_screenshot = history[i][0]

                if os.path.exists(prev_screenshot) and os.path.exists(curr_screenshot):
                    similarity = self.calculate_similarity(prev_screenshot, curr_screenshot)
                    if similarity < 0.99:
                        all_same = False
                        break

            if all_same:
                self.logger.warning(
                    f"Potential deadlock detected for window {window_id}. "
                    f"No significant changes in {time_diff:.0f} seconds."
                )
                return True

            return False

    def compare_with_previous(self, window_id: int, new_screenshot_path: str) -> Tuple[bool, float]:
        last_entry = self.get_last_screenshot(window_id)

        if last_entry is None:
            self.add_to_history(window_id, new_screenshot_path)
            return (True, 0.0)

        last_screenshot_path, _ = last_entry

        if not os.path.exists(last_screenshot_path):
            self.add_to_history(window_id, new_screenshot_path)
            return (True, 0.0)

        similarity = self.calculate_similarity(last_screenshot_path, new_screenshot_path)
        has_changed = similarity < self.ui_change_threshold

        self.add_to_history(window_id, new_screenshot_path)

        return (has_changed, similarity)

    def clear_history(self, window_id: Optional[int] = None):
        with self._lock:
            if window_id is not None:
                if window_id in self._window_history:
                    del self._window_history[window_id]
                    self.logger.info(f"Cleared history for window {window_id}")
            else:
                self._window_history.clear()
                self.logger.info("Cleared all window history")


def get_image_comparator() -> ImageComparator:
    return ImageComparator()
