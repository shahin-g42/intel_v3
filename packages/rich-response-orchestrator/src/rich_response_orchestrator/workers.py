"""Rich Response Orchestrator — Celery workers."""

from celery import Celery
from intel_core.settings import get_settings

settings = get_settings()

celery_app = Celery(
    "rich_response_orchestrator",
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
        "rich_response_orchestrator.tasks.*": {"queue": "rr-plan"},
    },
    task_default_queue="rr-plan",
)

celery_app.autodiscover_tasks(["rich_response_orchestrator"])
