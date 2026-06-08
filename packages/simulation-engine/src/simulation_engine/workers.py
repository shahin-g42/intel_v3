"""Simulation Engine — Celery workers."""

from celery import Celery
from intel_core.settings import get_settings

settings = get_settings()

celery_app = Celery(
    "simulation_engine",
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
        "simulation_engine.tasks.*": {"queue": "se-simulation"},
    },
    task_default_queue="se-simulation",
)

celery_app.autodiscover_tasks(["simulation_engine"])
