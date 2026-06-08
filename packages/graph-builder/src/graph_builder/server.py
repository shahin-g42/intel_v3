"""Graph Builder — Dual-graph write: HugeGraph canonical + FalkorDB hot projection.

Consumes TopicVectorizedEvent, writes entities to:
- HugeGraph: Full canonical KG (Gremlin, durable, versioned)
- FalkorDB: Hot projection with HotInsight records (Cypher, in-memory, fast)
Publishes TopicGraphBuiltEvent.
"""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from intel_core.clients import (
    get_hugegraph_client, get_kafka_producer, get_mongodb, warm_connection_pools,
)
from intel_core.settings import get_settings
from graph_builder.routes import router
from graph_builder.service import GraphBuilderService

logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Graph Builder starting up...")
    await warm_connection_pools()
    mongo = await get_mongodb()
    kafka = await get_kafka_producer()
    hugegraph = get_hugegraph_client()
    app.state.service = GraphBuilderService(
        mongo_client=mongo, kafka_producer=kafka, hugegraph_client=hugegraph,
    )
    asyncio.create_task(app.state.service.consume_kafka_events())
    logger.info("Graph Builder ready")
    yield
    logger.info("Graph Builder shutting down...")


app = FastAPI(title="Graph Builder", version="3.0.0", lifespan=lifespan)
app.include_router(router, prefix="/api/v3/graph")


@app.get("/health")
async def health():
    return {"status": "ok", "service": "graph-builder"}


@app.get("/health/live")
async def liveness():
    return {"status": "alive"}


@app.get("/health/ready")
async def readiness():
    try:
        mongo = await get_mongodb()
        await mongo.admin.command("ping")
        return {"status": "ready"}
    except Exception as e:
        raise HTTPException(status_code=503, detail="Not ready")
