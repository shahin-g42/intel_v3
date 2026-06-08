"""Knowledge Enhancer API routes."""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

logger = logging.getLogger(__name__)
router = APIRouter()


class EnhanceRequest(BaseModel):
    topic_id: str


@router.post("/enhance")
async def trigger_enhance(request: Request, body: EnhanceRequest):
    """Manually trigger enhancement for a topic."""
    service = request.app.state.service
    try:
        result = await service.enhance_topic(body.topic_id)
        return result
    except Exception as e:
        logger.error(f"Enhancement failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/packs/{topic_id}")
async def get_pack(topic_id: str, request: Request):
    """Get latest evidence pack for a topic."""
    db = request.app.state.service.db
    pack = await db.packs_collection.find_one(
        {"topic_id": topic_id},
        sort=[("created_at", -1)],
    )
    if not pack:
        raise HTTPException(status_code=404, detail=f"No pack for topic {topic_id}")
    return pack
