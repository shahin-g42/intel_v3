"""Graph Builder — Celery workers."""

from celery import Celery
from intel_core.settings import get_settings

settings = get_settings()

celery_app = Celery(
    "graph_builder",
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
        "graph_builder.tasks.*": {"queue": "gb-graph"},
    },
    task_default_queue="gb-graph",
)

celery_app.autodiscover_tasks(["graph_builder"])
