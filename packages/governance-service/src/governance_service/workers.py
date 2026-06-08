"""Governance Service — Celery workers."""

from celery import Celery
from intel_core.settings import get_settings

settings = get_settings()

celery_app = Celery(
    "governance_service",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_routes={
        "governance_service.tasks.*": {"queue": "gv-audit"},
    },
    task_default_queue="gv-audit",
)

celery_app.autodiscover_tasks(["governance_service"])
