"""Pipeline Orchestrator — End-to-end pipeline coordination via Kafka.

Monitors pipeline stages, handles failures, retries, and timeouts.
Wires HotInsight population: pipeline completion → FalkorDB hot projection → Layer 0.
"""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from intel_core.clients import get_kafka_producer, get_mongodb, warm_connection_pools
from intel_core.settings import get_settings
from pipeline_orchestrator.routes import router
from pipeline_orchestrator.service import PipelineOrchestratorService

logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Pipeline Orchestrator starting up...")
    await warm_connection_pools()
    mongo = await get_mongodb()
    kafka = await get_kafka_producer()
    app.state.service = PipelineOrchestratorService(mongo_client=mongo, kafka_producer=kafka)
    asyncio.create_task(app.state.service.consume_pipeline_events())
    logger.info("Pipeline Orchestrator ready")
    yield
    logger.info("Pipeline Orchestrator shutting down...")


app = FastAPI(title="Pipeline Orchestrator", version="3.0.0", lifespan=lifespan)
app.include_router(router, prefix="/api/v3/pipeline")


@app.get("/health")
async def health():
    return {"status": "ok", "service": "pipeline-orchestrator"}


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
