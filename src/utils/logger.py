import logging
import os
from datetime import datetime
from logging.handlers import RotatingFileHandler
from typing import Optional

from src.utils.config_loader import get_config


class Logger:
    _instance = None
    _logger = None
    _start_time = None

    def __new__(cls, name: Optional[str] = None):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._start_time = datetime.now()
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
        self._logger.handlers.clear()

        if not os.path.exists(log_path):
            os.makedirs(log_path, exist_ok=True)

        timestamp_str = self._start_time.strftime("%Y%m%d_%H%M%S")
        log_file = os.path.join(log_path, f"{name}_{timestamp_str}.log")

        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=max_file_size_mb * 1024 * 1024,
            backupCount=backup_count,
            encoding="utf-8"
        )
        file_handler.setLevel(self._get_log_level(log_level))

        console_handler = logging.StreamHandler()
        console_handler.setLevel(self._get_log_level(log_level))

        file_formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )
        console_formatter = logging.Formatter(
            "%(asctime)s - %(levelname)s - %(message)s"
        )

        file_handler.setFormatter(file_formatter)
        console_handler.setFormatter(console_formatter)

        self._logger.addHandler(file_handler)
        self._logger.addHandler(console_handler)

        self._log_startup_info(log_file, log_level)

    def _log_startup_info(self, log_file: str, log_level: str):
        self._logger.info("\n" + "="*70)
        self._logger.info("  GUI 监控服务启动")
        self._logger.info("="*70)
        self._logger.info(f"  启动时间: {self._start_time.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]}")
        self._logger.info(f"  日志文件: {log_file}")
        self._logger.info(f"  日志级别: {log_level}")
        self._logger.info("="*70 + "\n")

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

    def get_start_time(self) -> datetime:
        return self._start_time


def get_logger() -> Logger:
    return Logger()
