"""Verification Service — Claim verification and calibration scoring.

Consumes TopicGraphBuiltEvent, verifies claims against evidence,
computes verification scores, publishes TopicVerifiedEvent.
"""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from intel_core.clients import get_kafka_producer, get_mongodb, warm_connection_pools
from intel_core.settings import get_settings
from verification_service.routes import router
from verification_service.service import VerificationService

logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Verification Service starting up...")
    await warm_connection_pools()
    mongo = await get_mongodb()
    kafka = await get_kafka_producer()
    app.state.service = VerificationService(mongo_client=mongo, kafka_producer=kafka)
    asyncio.create_task(app.state.service.consume_kafka_events())
    logger.info("Verification Service ready")
    yield
    logger.info("Verification Service shutting down...")


app = FastAPI(title="Verification Service", version="3.0.0", lifespan=lifespan)
app.include_router(router, prefix="/api/v3/verify")


@app.get("/health")
async def health():
    return {"status": "ok", "service": "verification-service"}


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
