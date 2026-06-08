"""Topic Manager — Topic lifecycle management.

Manages topic submission → approval → exploration → maturity.
Publishes Kafka events for downstream pipeline services.
"""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, HTTPException
from intel_core.clients import get_kafka_producer, get_mongodb, warm_connection_pools
from intel_core.models.topic import TopicNode, TopicSubmission, TopicStatus
from intel_core.models.events import TopicSubmittedEvent, TopicApprovedEvent
from intel_core.models.identity import PrincipalContext
from intel_core.settings import get_settings
from topic_manager.routes import router
from topic_manager.service import TopicManagerService

logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize connections and services."""
    logger.info("Topic Manager starting up...")
    await warm_connection_pools()
    
    # Initialize service
    mongo_client = await get_mongodb()
    kafka_producer = await get_kafka_producer()
    app.state.service = TopicManagerService(
        mongo_client=mongo_client,
        kafka_producer=kafka_producer,
    )
    
    logger.info("Topic Manager ready")
    yield
    
    logger.info("Topic Manager shutting down...")


app = FastAPI(
    title="Topic Manager",
    version="3.0.0",
    lifespan=lifespan,
)


@app.middleware("http")
async def set_default_principal(request, call_next):
    """Set default principal for testing (no auth middleware in dev mode)."""
    from intel_core.models.identity import PrincipalContext, Role, TrustTier
    if not hasattr(request.state, "principal"):
        request.state.principal = PrincipalContext(
            principal_id="test-user",
            tenant_id="default",
            role=Role.ADMIN,
            trust_tier=TrustTier.INTERNAL,
        )
    response = await call_next(request)
    return response

app.include_router(router, prefix="/api/v3/topics")


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {"status": "ok", "service": "topic-manager"}


@app.get("/health/live")
async def liveness():
    """Kubernetes liveness probe."""
    return {"status": "alive"}


@app.get("/health/ready")
async def readiness():
    """Kubernetes readiness probe."""
    try:
        mongo = await get_mongodb()
        await mongo.admin.command("ping")
        return {"status": "ready"}
    except Exception as e:
        logger.error(f"Readiness check failed: {e}")
        raise HTTPException(status_code=503, detail="Not ready")
