import threading
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

from src.utils.config_loader import get_config
from src.utils.logger import get_logger


class AlertLevel(Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class AlertType(Enum):
    UNRESPONSIVE = "unresponsive"
    CONFIRMATION_PROMPT = "confirmation_prompt"
    TASK_COMPLETED = "task_completed"
    DEADLOCK = "deadlock"
    UI_CHANGE = "ui_change"
    CUSTOM = "custom"


class Alert:
    def __init__(self, alert_type: AlertType, level: AlertLevel, message: str,
                 window_id: Optional[int] = None, details: Optional[Dict[str, Any]] = None):
        self.alert_type = alert_type
        self.level = level
        self.message = message
        self.window_id = window_id
        self.details = details or {}
        self.timestamp = datetime.now()
        self.id = f"{alert_type.value}_{self.timestamp.strftime('%Y%m%d%H%M%S%f')}"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "alert_type": self.alert_type.value,
            "level": self.level.value,
            "message": self.message,
            "window_id": self.window_id,
            "details": self.details,
            "timestamp": self.timestamp.isoformat()
        }

    def __str__(self) -> str:
        return f"[{self.level.value}] {self.alert_type.value}: {self.message} (Window: {self.window_id})"


class AlertSystem:
    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if AlertSystem._initialized:
            return
        AlertSystem._initialized = True

        self.config = get_config()
        self.logger = get_logger()
        self.enabled = self.config.get("alert.enabled", True)
        self.channels = self.config.get("alert.channels", ["console", "log"])
        self.log_level = self.config.get("alert.log_level", "WARNING")

        self._alerts: List[Alert] = []
        self._callbacks: Dict[AlertType, List[Callable[[Alert], None]]] = {}
        self._lock = threading.Lock()
        self._max_alerts = 1000

    def register_callback(self, alert_type: AlertType, callback: Callable[[Alert], None]):
        with self._lock:
            if alert_type not in self._callbacks:
                self._callbacks[alert_type] = []
            if callback not in self._callbacks[alert_type]:
                self._callbacks[alert_type].append(callback)
                self.logger.info(f"Registered callback for alert type: {alert_type.value}")

    def unregister_callback(self, alert_type: AlertType, callback: Callable[[Alert], None]):
        with self._lock:
            if alert_type in self._callbacks and callback in self._callbacks[alert_type]:
                self._callbacks[alert_type].remove(callback)
                self.logger.info(f"Unregistered callback for alert type: {alert_type.value}")

    def _should_alert(self, level: AlertLevel) -> bool:
        if not self.enabled:
            return False

        level_order = {
            AlertLevel.INFO: 0,
            AlertLevel.WARNING: 1,
            AlertLevel.ERROR: 2,
            AlertLevel.CRITICAL: 3
        }

        config_level = AlertLevel[self.log_level.upper()]
        return level_order[level] >= level_order[config_level]

    def _log_alert(self, alert: Alert):
        log_methods = {
            AlertLevel.INFO: self.logger.info,
            AlertLevel.WARNING: self.logger.warning,
            AlertLevel.ERROR: self.logger.error,
            AlertLevel.CRITICAL: self.logger.critical
        }

        log_method = log_methods.get(alert.level, self.logger.warning)
        log_method(str(alert))

    def _console_alert(self, alert: Alert):
        timestamp = alert.timestamp.strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] {alert}")

    def _notify_callbacks(self, alert: Alert):
        with self._lock:
            callbacks = []
            if alert.alert_type in self._callbacks:
                callbacks.extend(self._callbacks[alert.alert_type])
            if AlertType.CUSTOM in self._callbacks:
                callbacks.extend(self._callbacks[AlertType.CUSTOM])

        for callback in callbacks:
            try:
                callback(alert)
            except Exception as e:
                self.logger.exception(f"Error in alert callback: {e}")

    def send_alert(self, alert: Alert):
        if not self._should_alert(alert.level):
            return

        with self._lock:
            self._alerts.append(alert)
            if len(self._alerts) > self._max_alerts:
                self._alerts = self._alerts[-self._max_alerts:]

        if "log" in self.channels:
            self._log_alert(alert)

        if "console" in self.channels:
            self._console_alert(alert)

        self._notify_callbacks(alert)

    def alert_unresponsive(self, window_id: int, duration_seconds: float):
        alert = Alert(
            alert_type=AlertType.UNRESPONSIVE,
            level=AlertLevel.WARNING,
            message=f"Window may be unresponsive. No activity for {duration_seconds:.0f} seconds.",
            window_id=window_id,
            details={"duration_seconds": duration_seconds}
        )
        self.send_alert(alert)

    def alert_confirmation_prompt(self, window_id: int, cell: str):
        alert = Alert(
            alert_type=AlertType.CONFIRMATION_PROMPT,
            level=AlertLevel.WARNING,
            message=f"User confirmation prompt detected at cell {cell}.",
            window_id=window_id,
            details={"cell": cell}
        )
        self.send_alert(alert)

    def alert_task_completed(self, window_id: int, details: Optional[Dict[str, Any]] = None):
        alert = Alert(
            alert_type=AlertType.TASK_COMPLETED,
            level=AlertLevel.INFO,
            message="Task completed successfully.",
            window_id=window_id,
            details=details
        )
        self.send_alert(alert)

    def alert_deadlock(self, window_id: int, duration_seconds: float):
        alert = Alert(
            alert_type=AlertType.DEADLOCK,
            level=AlertLevel.CRITICAL,
            message=f"Potential deadlock detected. No changes for {duration_seconds:.0f} seconds.",
            window_id=window_id,
            details={"duration_seconds": duration_seconds}
        )
        self.send_alert(alert)

    def alert_ui_change(self, window_id: int, similarity: float):
        alert = Alert(
            alert_type=AlertType.UI_CHANGE,
            level=AlertLevel.INFO,
            message=f"UI change detected. Similarity: {similarity:.4f}",
            window_id=window_id,
            details={"similarity": similarity}
        )
        self.send_alert(alert)

    def get_alerts(self, alert_type: Optional[AlertType] = None,
                   level: Optional[AlertLevel] = None,
                   window_id: Optional[int] = None) -> List[Alert]:
        with self._lock:
            filtered = self._alerts.copy()

        if alert_type:
            filtered = [a for a in filtered if a.alert_type == alert_type]

        if level:
            filtered = [a for a in filtered if a.level == level]

        if window_id is not None:
            filtered = [a for a in filtered if a.window_id == window_id]

        return filtered

    def get_recent_alerts(self, count: int = 10) -> List[Alert]:
        with self._lock:
            return self._alerts[-count:] if self._alerts else []

    def clear_alerts(self):
        with self._lock:
            self._alerts.clear()
            self.logger.info("All alerts cleared")


def get_alert_system() -> AlertSystem:
    return AlertSystem()
