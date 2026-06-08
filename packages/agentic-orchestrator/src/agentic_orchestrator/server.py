"""Agentic Orchestrator — Team coordination + metacognition + strategic synthesis."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from intel_core.clients import get_kafka_producer, get_mongodb, warm_connection_pools
from intel_core.settings import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Agentic Orchestrator starting up...")
    await warm_connection_pools()
    mongo = await get_mongodb()
    kafka = await get_kafka_producer()
    app.state.mongo = mongo
    app.state.kafka = kafka
    logger.info("Agentic Orchestrator ready")
    yield
    logger.info("Agentic Orchestrator shutting down...")


app = FastAPI(title="Agentic Orchestrator", version="3.0.0", lifespan=lifespan)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "agentic-orchestrator"}


@app.get("/health/live")
async def liveness():
    return {"status": "alive"}


@app.get("/health/ready")
async def readiness():
    try:
        mongo = await get_mongodb()
        await mongo.admin.command("ping")
        return {"status": "ready"}
    except Exception:
        raise HTTPException(status_code=503, detail="Not ready")
