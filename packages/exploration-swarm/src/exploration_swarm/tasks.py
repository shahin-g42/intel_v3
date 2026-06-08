"""Exploration Swarm — Celery tasks."""

from __future__ import annotations

import asyncio
import logging

from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(name="exploration_swarm.tasks.research_topic")
def research_topic_task(topic_id: str, config: dict | None = None):
    """Celery wrapper for topic research."""
    from intel_core.clients import get_kafka_producer, get_mongodb
    from exploration_swarm.service import ExplorationSwarmService

    async def _run():
        mongo = await get_mongodb()
        kafka = await get_kafka_producer()
        service = ExplorationSwarmService(mongo_client=mongo, kafka_producer=kafka)
        return await service.research_topic(topic_id, config)

    return asyncio.run(_run())


@shared_task(name="exploration_swarm.tasks.refresh_stale_evidence")
def refresh_stale_evidence(topic_id: str):
    """Re-run research for topics with stale evidence."""
    logger.info(f"Refreshing stale evidence for topic {topic_id}")
    return research_topic_task(topic_id, {"max_sources": 25, "timeout_seconds": 180})
