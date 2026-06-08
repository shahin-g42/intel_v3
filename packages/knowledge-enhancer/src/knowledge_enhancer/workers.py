"""Knowledge Enhancer — Celery workers."""

from celery import Celery
from intel_core.settings import get_settings

settings = get_settings()

celery_app = Celery(
    "knowledge_enhancer",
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
        "knowledge_enhancer.tasks.*": {"queue": "ke-debate"},
    },
    task_default_queue="ke-debate",
)

celery_app.autodiscover_tasks(["knowledge_enhancer"])
