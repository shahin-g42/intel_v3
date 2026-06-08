"""Exploration Swarm — Celery workers."""

from celery import Celery
from intel_core.settings import get_settings

settings = get_settings()

celery_app = Celery(
    "exploration_swarm",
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
        "exploration_swarm.tasks.*": {"queue": "es-research"},
    },
    task_default_queue="es-research",
)

celery_app.autodiscover_tasks(["exploration_swarm"])
