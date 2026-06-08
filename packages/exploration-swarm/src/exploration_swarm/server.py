"""Exploration Swarm — Bounded expert swarm research via Vane + SearXNG.

Consumes TopicApprovedEvent from Kafka, runs parallel research agents,
publishes TopicResearchCompleteEvent when done.
"""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from intel_core.clients import get_kafka_producer, get_mongodb, warm_connection_pools
from intel_core.settings import get_settings
from exploration_swarm.routes import router
from exploration_swarm.service import ExplorationSwarmService

logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize connections and services."""
    logger.info("Exploration Swarm starting up...")
    await warm_connection_pools()
    
    mongo_client = await get_mongodb()
    kafka_producer = await get_kafka_producer()
    app.state.service = ExplorationSwarmService(
        mongo_client=mongo_client,
        kafka_producer=kafka_producer,
    )
    
    # Start Kafka consumer in background
    asyncio.create_task(app.state.service.consume_kafka_events())
    
    logger.info("Exploration Swarm ready")
    yield
    
    logger.info("Exploration Swarm shutting down...")


app = FastAPI(
    title="Exploration Swarm",
    version="3.0.0",
    lifespan=lifespan,
)

app.include_router(router, prefix="/api/v3/exploration")


@app.get("/health")
async def health():
    return {"status": "ok", "service": "exploration-swarm"}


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
        logger.error(f"Readiness check failed: {e}")
        raise HTTPException(status_code=503, detail="Not ready")
