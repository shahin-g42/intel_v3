"""Vectorization Service — Embed and upsert into Qdrant with multi-signal retrieval.

Consumes TopicEnhancedEvent, embeds evidence into Qdrant vectors.
Supports multi-signal retrieval: semantic (50%) + BM25 (25%) + entity (25%).
Publishes TopicVectorizedEvent.
"""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from intel_core.clients import get_kafka_producer, get_mongodb, get_qdrant, warm_connection_pools
from intel_core.settings import get_settings
from vectorization_service.routes import router
from vectorization_service.service import VectorizationService

logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Vectorization Service starting up...")
    await warm_connection_pools()
    mongo = await get_mongodb()
    kafka = await get_kafka_producer()
    qdrant = get_qdrant()
    app.state.service = VectorizationService(
        mongo_client=mongo, kafka_producer=kafka, qdrant_client=qdrant
    )
    asyncio.create_task(app.state.service.consume_kafka_events())
    logger.info("Vectorization Service ready")
    yield
    logger.info("Vectorization Service shutting down...")


app = FastAPI(title="Vectorization Service", version="3.0.0", lifespan=lifespan)
app.include_router(router, prefix="/api/v3/vectors")


@app.get("/health")
async def health():
    return {"status": "ok", "service": "vectorization-service"}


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
