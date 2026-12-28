"""Celery application entry point for THEERVU asynchronous jobs."""

from __future__ import annotations

from celery import Celery

from theervu_worker.worker_config import worker_settings

celery_application = Celery(
    "theervu_worker",
    broker=worker_settings.redis_url,
    backend=worker_settings.redis_url,
)

celery_application.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    task_time_limit=worker_settings.task_time_limit_seconds,
    worker_prefetch_multiplier=1,
)
