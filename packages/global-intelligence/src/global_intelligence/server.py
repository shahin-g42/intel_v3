"""Global Intelligence — Cross-topic insights, experience bank, memory distillation."""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from intel_core.clients import get_kafka_producer, get_mongodb, warm_connection_pools
from intel_core.settings import get_settings
from global_intelligence.routes import router
from global_intelligence.service import GlobalIntelligenceService

logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Global Intelligence starting up...")
    await warm_connection_pools()
    mongo = await get_mongodb()
    kafka = await get_kafka_producer()
    app.state.service = GlobalIntelligenceService(mongo_client=mongo, kafka_producer=kafka)
    logger.info("Global Intelligence ready")
    yield
    logger.info("Global Intelligence shutting down...")


app = FastAPI(title="Global Intelligence", version="3.0.0", lifespan=lifespan)
app.include_router(router, prefix="/api/v3/global-intelligence")


@app.get("/health")
async def health():
    return {"status": "ok", "service": "global-intelligence"}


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
