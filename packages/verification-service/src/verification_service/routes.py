"""Verification Service API routes."""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

logger = logging.getLogger(__name__)
router = APIRouter()


class VerifyRequest(BaseModel):
    topic_id: str


@router.post("/verify")
async def trigger_verify(request: Request, body: VerifyRequest):
    """Manually trigger verification for a topic."""
    service = request.app.state.service
    try:
        result = await service.verify_topic(body.topic_id)
        return result
    except Exception as e:
        logger.error(f"Verification failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/results/{topic_id}")
async def get_results(topic_id: str, request: Request):
    """Get latest verification results for a topic."""
    db = request.app.state.service.db
    result = await db.results_collection.find_one(
        {"topic_id": topic_id},
        sort=[("verified_at", -1)],
    )
    if not result:
        raise HTTPException(status_code=404, detail=f"No results for topic {topic_id}")
    return result
