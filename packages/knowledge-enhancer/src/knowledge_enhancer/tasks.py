"""Knowledge Enhancer — Celery tasks."""

from __future__ import annotations

import asyncio
import logging

from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(name="knowledge_enhancer.tasks.enhance_topic")
def enhance_topic_task(topic_id: str):
    """Celery wrapper for topic enhancement."""
    from intel_core.clients import get_kafka_producer, get_mongodb
    from knowledge_enhancer.service import KnowledgeEnhancerService

    async def _run():
        mongo = await get_mongodb()
        kafka = await get_kafka_producer()
        service = KnowledgeEnhancerService(mongo_client=mongo, kafka_producer=kafka)
        return await service.enhance_topic(topic_id)

    return asyncio.run(_run())
