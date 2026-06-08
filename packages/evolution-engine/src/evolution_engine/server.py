"""Evolution Engine — Gap detection, signal tracking, hypothesis generation, narrative synthesis."""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from intel_core.clients import get_kafka_producer, get_mongodb, warm_connection_pools
from intel_core.settings import get_settings
from evolution_engine.routes import router
from evolution_engine.service import EvolutionEngineService

logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Evolution Engine starting up...")
    await warm_connection_pools()
    mongo = await get_mongodb()
    kafka = await get_kafka_producer()
    app.state.service = EvolutionEngineService(mongo_client=mongo, kafka_producer=kafka)
    logger.info("Evolution Engine ready")
    yield
    logger.info("Evolution Engine shutting down...")


app = FastAPI(title="Evolution Engine", version="3.0.0", lifespan=lifespan)
app.include_router(router, prefix="/api/v3/evolution-engine")


@app.get("/health")
async def health():
    return {"status": "ok", "service": "evolution-engine"}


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
