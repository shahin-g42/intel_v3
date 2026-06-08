"""Pipeline Orchestrator — Celery tasks."""

from __future__ import annotations

import logging

from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(name="pipeline_orchestrator.tasks.check_pipeline_timeouts")
def check_pipeline_timeouts():
    """Check for timed-out pipeline runs."""
    logger.info("Pipeline timeout check not yet implemented")
    return {"status": "ok"}
