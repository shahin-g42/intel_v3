"""Self-Evolution Engine — Celery workers."""

from celery import Celery
from intel_core.settings import get_settings

settings = get_settings()

celery_app = Celery(
    "self_evolution_engine",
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
        "self_evolution_engine.tasks.*": {"queue": "ev-evaluate"},
    },
    task_default_queue="ev-evaluate",
)

celery_app.autodiscover_tasks(["self_evolution_engine"])
