"""Knowledge Enhancer — Debate, compute, and news enrichment.

Consumes TopicResearchCompleteEvent, enriches evidence packs through:
- Multi-agent debate for claim validation
- Compute enrichment (statistics, aggregations)
- News enrichment (latest developments)
Publishes TopicEnhancedEvent.
"""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from intel_core.clients import get_kafka_producer, get_mongodb, warm_connection_pools
from intel_core.settings import get_settings
from knowledge_enhancer.routes import router
from knowledge_enhancer.service import KnowledgeEnhancerService

logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Knowledge Enhancer starting up...")
    await warm_connection_pools()
    mongo = await get_mongodb()
    kafka = await get_kafka_producer()
    app.state.service = KnowledgeEnhancerService(mongo_client=mongo, kafka_producer=kafka)
    asyncio.create_task(app.state.service.consume_kafka_events())
    logger.info("Knowledge Enhancer ready")
    yield
    logger.info("Knowledge Enhancer shutting down...")


app = FastAPI(title="Knowledge Enhancer", version="3.0.0", lifespan=lifespan)
app.include_router(router, prefix="/api/v3/enhance")


@app.get("/health")
async def health():
    return {"status": "ok", "service": "knowledge-enhancer"}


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
