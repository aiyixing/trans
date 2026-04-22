import threading
from datetime import datetime
from typing import Callable, Dict, Optional

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from src.utils.config_loader import get_config
from src.utils.logger import get_logger


class Scheduler:
    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if Scheduler._initialized:
            return
        Scheduler._initialized = True

        self.config = get_config()
        self.logger = get_logger()
        self.screenshot_interval = self.config.get("scheduler.screenshot_interval", 10)
        self.max_concurrent_windows = self.config.get("scheduler.max_concurrent_windows", 5)

        self._scheduler = BackgroundScheduler()
        self._jobs: Dict[str, str] = {}
        self._lock = threading.Lock()
        self._running = False

    def add_interval_job(self, job_id: str, func: Callable, interval_seconds: int,
                         *args, **kwargs) -> bool:
        with self._lock:
            if job_id in self._jobs:
                self.logger.warning(f"Job already exists: {job_id}")
                return False

            try:
                trigger = IntervalTrigger(seconds=interval_seconds)
                job = self._scheduler.add_job(
                    func,
                    trigger=trigger,
                    id=job_id,
                    args=args,
                    kwargs=kwargs
                )
                self._jobs[job_id] = job.id
                self.logger.info(f"Added interval job: {job_id}, interval={interval_seconds}s")
                return True
            except Exception as e:
                self.logger.exception(f"Failed to add job: {job_id}, Error: {e}")
                return False

    def remove_job(self, job_id: str) -> bool:
        with self._lock:
            if job_id not in self._jobs:
                self.logger.warning(f"Job not found: {job_id}")
                return False

            try:
                self._scheduler.remove_job(job_id)
                del self._jobs[job_id]
                self.logger.info(f"Removed job: {job_id}")
                return True
            except Exception as e:
                self.logger.exception(f"Failed to remove job: {job_id}, Error: {e}")
                return False

    def modify_job_interval(self, job_id: str, interval_seconds: int) -> bool:
        with self._lock:
            if job_id not in self._jobs:
                self.logger.warning(f"Job not found: {job_id}")
                return False

            try:
                trigger = IntervalTrigger(seconds=interval_seconds)
                self._scheduler.reschedule_job(job_id, trigger=trigger)
                self.logger.info(f"Modified job interval: {job_id}, new interval={interval_seconds}s")
                return True
            except Exception as e:
                self.logger.exception(f"Failed to modify job: {job_id}, Error: {e}")
                return False

    def start(self):
        with self._lock:
            if self._running:
                self.logger.warning("Scheduler is already running")
                return

            try:
                self._scheduler.start()
                self._running = True
                self.logger.info("Scheduler started")
            except Exception as e:
                self.logger.exception(f"Failed to start scheduler: {e}")

    def stop(self):
        with self._lock:
            if not self._running:
                self.logger.warning("Scheduler is not running")
                return

            try:
                self._scheduler.shutdown(wait=False)
                self._running = False
                self._jobs.clear()
                self.logger.info("Scheduler stopped")
            except Exception as e:
                self.logger.exception(f"Failed to stop scheduler: {e}")

    def is_running(self) -> bool:
        return self._running

    def get_jobs(self) -> Dict[str, str]:
        with self._lock:
            return self._jobs.copy()


def get_scheduler() -> Scheduler:
    return Scheduler()
