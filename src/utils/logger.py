import logging
import os
from logging.handlers import RotatingFileHandler
from typing import Optional

from src.utils.config_loader import get_config


class Logger:
    _instance = None
    _logger = None

    def __new__(cls, name: Optional[str] = None):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init_logger(name or "gui_monitor")
        return cls._instance

    def _init_logger(self, name: str):
        config = get_config()
        log_level = config.get("logging.level", "INFO")
        log_path = config.get("logging.file_path", "./logs")
        max_file_size_mb = config.get("logging.max_file_size_mb", 10)
        backup_count = config.get("logging.backup_count", 5)

        self._logger = logging.getLogger(name)
        self._logger.setLevel(self._get_log_level(log_level))

        if not os.path.exists(log_path):
            os.makedirs(log_path, exist_ok=True)

        log_file = os.path.join(log_path, f"{name}.log")

        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=max_file_size_mb * 1024 * 1024,
            backupCount=backup_count,
            encoding="utf-8"
        )
        file_handler.setLevel(self._get_log_level(log_level))

        console_handler = logging.StreamHandler()
        console_handler.setLevel(self._get_log_level(log_level))

        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )
        file_handler.setFormatter(formatter)
        console_handler.setFormatter(formatter)

        self._logger.addHandler(file_handler)
        self._logger.addHandler(console_handler)

    def _get_log_level(self, level: str) -> int:
        level_map = {
            "DEBUG": logging.DEBUG,
            "INFO": logging.INFO,
            "WARNING": logging.WARNING,
            "ERROR": logging.ERROR,
            "CRITICAL": logging.CRITICAL
        }
        return level_map.get(level.upper(), logging.INFO)

    def debug(self, message: str):
        self._logger.debug(message)

    def info(self, message: str):
        self._logger.info(message)

    def warning(self, message: str):
        self._logger.warning(message)

    def error(self, message: str):
        self._logger.error(message)

    def critical(self, message: str):
        self._logger.critical(message)

    def exception(self, message: str):
        self._logger.exception(message)


def get_logger() -> Logger:
    return Logger()
