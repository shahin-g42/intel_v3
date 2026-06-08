"""Exploration Swarm API routes."""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

logger = logging.getLogger(__name__)

router = APIRouter()


class ResearchRequest(BaseModel):
    """Request to manually trigger research."""
    topic_id: str
    config: dict | None = None


@router.post("/research")
async def trigger_research(request: Request, body: ResearchRequest):
    """Manually trigger research for a topic."""
    service = request.app.state.service
    try:
        result = await service.research_topic(body.topic_id, body.config)
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Research failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/runs/{run_id}")
async def get_research_run(run_id: str, request: Request):
    """Get research run status."""
    db = request.app.state.service.db
    run = await db.research_collection.find_one({"run_id": run_id})
    if not run:
        raise HTTPException(status_code=404, detail=f"Run {run_id} not found")
    return run


from exploration_swarm.service import ExplorationSwarmService
