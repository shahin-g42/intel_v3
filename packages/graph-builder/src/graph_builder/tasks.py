"""Graph Builder — Celery tasks."""

from __future__ import annotations

import asyncio
import logging

from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task(name="graph_builder.tasks.build_graph")
def build_graph_task(topic_id: str):
    """Celery wrapper for graph building."""
    from intel_core.clients import get_hugegraph_client, get_kafka_producer, get_mongodb
    from graph_builder.service import GraphBuilderService

    async def _run():
        mongo = await get_mongodb()
        kafka = await get_kafka_producer()
        hugegraph = get_hugegraph_client()
        service = GraphBuilderService(mongo_client=mongo, kafka_producer=kafka, hugegraph_client=hugegraph)
        return await service.build_graph(topic_id)

    return asyncio.run(_run())
