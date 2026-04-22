import threading
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

from src.utils.logger import get_logger


class CallbackType(Enum):
    SCREENSHOT_TAKEN = "screenshot_taken"
    SCREENSHOT_SAVED = "screenshot_saved"
    UI_CHANGE_DETECTED = "ui_change_detected"
    ALERT_RAISED = "alert_raised"
    TASK_SENT = "task_sent"
    TASK_INTERRUPTED = "task_interrupted"
    WINDOW_ADDED = "window_added"
    WINDOW_REMOVED = "window_removed"
    DEADLOCK_DETECTED = "deadlock_detected"
    CUSTOM = "custom"


class CallbackManager:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        self.logger = get_logger()
        self._callbacks: Dict[CallbackType, List[Callable]] = {}
        self._lock = threading.Lock()
        self._initialized = True

    def register_callback(self, callback_type: CallbackType, callback: Callable) -> bool:
        with self._lock:
            if callback_type not in self._callbacks:
                self._callbacks[callback_type] = []

            if callback in self._callbacks[callback_type]:
                self.logger.warning(f"Callback already registered for type: {callback_type.value}")
                return False

            self._callbacks[callback_type].append(callback)
            self.logger.info(f"Registered callback for type: {callback_type.value}")
            return True

    def unregister_callback(self, callback_type: CallbackType, callback: Callable) -> bool:
        with self._lock:
            if callback_type not in self._callbacks:
                self.logger.warning(f"No callbacks registered for type: {callback_type.value}")
                return False

            if callback not in self._callbacks[callback_type]:
                self.logger.warning(f"Callback not found for type: {callback_type.value}")
                return False

            self._callbacks[callback_type].remove(callback)
            self.logger.info(f"Unregistered callback for type: {callback_type.value}")
            return True

    def _get_callbacks(self, callback_type: CallbackType) -> List[Callable]:
        with self._lock:
            callbacks = []
            if callback_type in self._callbacks:
                callbacks.extend(self._callbacks[callback_type])
            if CallbackType.CUSTOM in self._callbacks:
                callbacks.extend(self._callbacks[CallbackType.CUSTOM])
            return callbacks

    def trigger_callback(self, callback_type: CallbackType, *args, **kwargs) -> int:
        callbacks = self._get_callbacks(callback_type)

        if not callbacks:
            return 0

        success_count = 0
        for callback in callbacks:
            try:
                callback(*args, **kwargs)
                success_count += 1
            except Exception as e:
                self.logger.exception(f"Error executing callback for {callback_type.value}: {e}")

        self.logger.debug(f"Triggered {callback_type.value}: {success_count}/{len(callbacks)} callbacks executed")
        return success_count

    def on_screenshot_taken(self, callback: Callable[[int, str, datetime], None]) -> bool:
        return self.register_callback(CallbackType.SCREENSHOT_TAKEN, callback)

    def on_screenshot_saved(self, callback: Callable[[int, str, datetime], None]) -> bool:
        return self.register_callback(CallbackType.SCREENSHOT_SAVED, callback)

    def on_ui_change_detected(self, callback: Callable[[int, float], None]) -> bool:
        return self.register_callback(CallbackType.UI_CHANGE_DETECTED, callback)

    def on_alert_raised(self, callback: Callable[[Any], None]) -> bool:
        return self.register_callback(CallbackType.ALERT_RAISED, callback)

    def on_task_sent(self, callback: Callable[[int, Dict[str, Any]], None]) -> bool:
        return self.register_callback(CallbackType.TASK_SENT, callback)

    def on_task_interrupted(self, callback: Callable[[int, Dict[str, Any]], None]) -> bool:
        return self.register_callback(CallbackType.TASK_INTERRUPTED, callback)

    def on_window_added(self, callback: Callable[[int, Dict[str, Any]], None]) -> bool:
        return self.register_callback(CallbackType.WINDOW_ADDED, callback)

    def on_window_removed(self, callback: Callable[[int], None]) -> bool:
        return self.register_callback(CallbackType.WINDOW_REMOVED, callback)

    def on_deadlock_detected(self, callback: Callable[[int, float], None]) -> bool:
        return self.register_callback(CallbackType.DEADLOCK_DETECTED, callback)

    def trigger_screenshot_taken(self, window_id: int, screenshot_path: str, timestamp: datetime):
        self.trigger_callback(CallbackType.SCREENSHOT_TAKEN, window_id, screenshot_path, timestamp)

    def trigger_screenshot_saved(self, window_id: int, screenshot_path: str, timestamp: datetime):
        self.trigger_callback(CallbackType.SCREENSHOT_SAVED, window_id, screenshot_path, timestamp)

    def trigger_ui_change_detected(self, window_id: int, similarity: float):
        self.trigger_callback(CallbackType.UI_CHANGE_DETECTED, window_id, similarity)

    def trigger_alert_raised(self, alert: Any):
        self.trigger_callback(CallbackType.ALERT_RAISED, alert)

    def trigger_task_sent(self, window_id: int, result: Dict[str, Any]):
        self.trigger_callback(CallbackType.TASK_SENT, window_id, result)

    def trigger_task_interrupted(self, window_id: int, result: Dict[str, Any]):
        self.trigger_callback(CallbackType.TASK_INTERRUPTED, window_id, result)

    def trigger_window_added(self, window_id: int, window_info: Dict[str, Any]):
        self.trigger_callback(CallbackType.WINDOW_ADDED, window_id, window_info)

    def trigger_window_removed(self, window_id: int):
        self.trigger_callback(CallbackType.WINDOW_REMOVED, window_id)

    def trigger_deadlock_detected(self, window_id: int, duration_seconds: float):
        self.trigger_callback(CallbackType.DEADLOCK_DETECTED, window_id, duration_seconds)

    def clear_callbacks(self, callback_type: Optional[CallbackType] = None):
        with self._lock:
            if callback_type is not None:
                if callback_type in self._callbacks:
                    del self._callbacks[callback_type]
                    self.logger.info(f"Cleared callbacks for type: {callback_type.value}")
            else:
                self._callbacks.clear()
                self.logger.info("Cleared all callbacks")


def get_callback_manager() -> CallbackManager:
    return CallbackManager()
