"""Graph Builder API routes."""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

logger = logging.getLogger(__name__)
router = APIRouter()


class BuildGraphRequest(BaseModel):
    topic_id: str


@router.post("/build")
async def trigger_build(request: Request, body: BuildGraphRequest):
    """Manually trigger graph building for a topic."""
    service = request.app.state.service
    try:
        result = await service.build_graph(body.topic_id)
        return result
    except Exception as e:
        logger.error(f"Graph build failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/entities/{topic_id}")
async def get_entities(topic_id: str, request: Request):
    """Get entities for a topic."""
    db = request.app.state.service.db
    cursor = db.entities_collection.find({"topic_id": topic_id})
    entities = []
    async for doc in cursor:
        entities.append(doc)
    return {"entities": entities}
