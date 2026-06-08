"""Vectorization Service — Celery tasks."""

from __future__ import annotations

import asyncio
import logging

from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(name="vectorization_service.tasks.vectorize_topic")
def vectorize_topic_task(topic_id: str):
    """Celery wrapper for topic vectorization."""
    from intel_core.clients import get_kafka_producer, get_mongodb, get_qdrant
    from vectorization_service.service import VectorizationService

    async def _run():
        mongo = await get_mongodb()
        kafka = await get_kafka_producer()
        qdrant = get_qdrant()
        service = VectorizationService(mongo_client=mongo, kafka_producer=kafka, qdrant_client=qdrant)
        return await service.vectorize_topic(topic_id)

    return asyncio.run(_run())
