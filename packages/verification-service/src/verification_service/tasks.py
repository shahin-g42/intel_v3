"""Verification Service — Celery tasks."""

from __future__ import annotations

import asyncio
import logging

from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(name="verification_service.tasks.verify_topic")
def verify_topic_task(topic_id: str):
    """Celery wrapper for topic verification."""
    from intel_core.clients import get_kafka_producer, get_mongodb
    from verification_service.service import VerificationService

    async def _run():
        mongo = await get_mongodb()
        kafka = await get_kafka_producer()
        service = VerificationService(mongo_client=mongo, kafka_producer=kafka)
        return await service.verify_topic(topic_id)

    return asyncio.run(_run())
