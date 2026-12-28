"""Configuration for the THEERVU Celery background worker."""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class WorkerSettings:
    """Centralised worker configuration loaded from environment variables."""

    redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    task_time_limit_seconds: int = int(os.getenv("WORKER_TASK_TIME_LIMIT_SECONDS", "60"))
    task_max_retries: int = int(os.getenv("WORKER_TASK_MAX_RETRIES", "3"))
    local_database_path: str = os.getenv("LOCAL_DATABASE_PATH", "")
    evidence_storage_dir: str = os.getenv("EVIDENCE_STORAGE_DIR", "")


worker_settings = WorkerSettings()
