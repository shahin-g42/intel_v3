"""Self-Evolution Engine — ReasoningBank + evolution loop + skill system + MaTTS + EvoPrompt."""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from intel_core.clients import get_kafka_producer, get_mongodb, warm_connection_pools
from intel_core.settings import get_settings

from self_evolution_engine.service import SelfEvolutionEngineService

logger = logging.getLogger(__name__)
settings = get_settings()


async def _evolution_cycle_loop(app: FastAPI) -> None:
    """Background hourly self-evolution cycle (LLM-as-judge eval → meta-prompt → promote)."""
    cadence = getattr(settings, "self_evolution_cadence_seconds", 3600)
    logger.info("evolution_cycle.started", cadence_seconds=cadence)

    while not app.state.shutdown_event.is_set():
        try:
            await asyncio.sleep(cadence)
            if app.state.shutdown_event.is_set():
                break

            mongo = app.state.mongo
            kafka = app.state.kafka
            service = SelfEvolutionEngineService(mongo, kafka)

            # 1. Run evolution cycle
            cycle = await service.run_evolution_cycle()
            logger.info("evolution_cycle.complete", cycle_id=cycle.get("cycle_id"))

            # 2. Consolidate strategies
            consolidation = await service.consolidate_strategies()
            logger.info("evolution_cycle.consolidated", **consolidation)

        except asyncio.CancelledError:
            break
        except Exception as e:
            logger.error("evolution_cycle.error", error=str(e))

    logger.info("evolution_cycle.stopped")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Self-Evolution Engine starting up...")
    await warm_connection_pools()
    mongo = await get_mongodb()
    kafka = await get_kafka_producer()
    app.state.mongo = mongo
    app.state.kafka = kafka

    # Start background evolution cycle
    app.state.shutdown_event = asyncio.Event()
    if getattr(settings, "feature_self_evolution", False):
        app.state.evolution_task = asyncio.create_task(_evolution_cycle_loop(app))
    else:
        app.state.evolution_task = None

    logger.info("Self-Evolution Engine ready")
    yield

    # Shutdown
    app.state.shutdown_event.set()
    if app.state.evolution_task:
        app.state.evolution_task.cancel()
        try:
            await app.state.evolution_task
        except asyncio.CancelledError:
            pass
    logger.info("Self-Evolution Engine shutting down...")


app = FastAPI(title="Self-Evolution Engine", version="3.0.0", lifespan=lifespan)


@app.get("/health")
async def health():
    return {"status": "ok", "service": "self-evolution-engine"}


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


# ═══════════════════════════════════════════════════
# API Endpoints
# ═══════════════════════════════════════════════════

@app.post("/api/v3/evolution/extract")
async def extract_strategy(trajectory_id: str, quality_score: float, is_success: bool):
    """Extract reasoning strategy from a trajectory (called as Jarvis post-hook)."""
    service = SelfEvolutionEngineService(app.state.mongo, app.state.kafka)
    return await service.extract_strategy(trajectory_id, quality_score, is_success)


@app.get("/api/v3/evolution/strategies")
async def get_strategies(query: str = "", domain: str = "", top_k: int = 5):
    """Retrieve relevant strategies for a query."""
    service = SelfEvolutionEngineService(app.state.mongo, app.state.kafka)
    return await service.retrieve_strategies(query, domain, top_k)


@app.post("/api/v3/evolution/cycle")
async def trigger_cycle():
    """Manually trigger a self-evolution cycle."""
    service = SelfEvolutionEngineService(app.state.mongo, app.state.kafka)
    return await service.run_evolution_cycle()


@app.post("/api/v3/evolution/consolidate")
async def consolidate():
    """Consolidate similar strategies."""
    service = SelfEvolutionEngineService(app.state.mongo, app.state.kafka)
    return await service.consolidate_strategies()


@app.post("/api/v3/evolution/skills")
async def register_skill(skill: dict):
    """Register a new skill."""
    service = SelfEvolutionEngineService(app.state.mongo, app.state.kafka)
    return await service.register_skill(skill)


@app.get("/api/v3/evolution/skills/discover")
async def discover_skills(query: str, top_k: int = 3):
    """Discover skills via MCP-Zero pattern."""
    service = SelfEvolutionEngineService(app.state.mongo, app.state.kafka)
    return await service.discover_skills(query, top_k)
