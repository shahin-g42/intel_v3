"""Vectorization Service API routes."""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

logger = logging.getLogger(__name__)
router = APIRouter()


class VectorizeRequest(BaseModel):
    topic_id: str


class SearchRequest(BaseModel):
    query: str
    topic_id: str | None = None
    top_k: int = 10


@router.post("/vectorize")
async def trigger_vectorize(request: Request, body: VectorizeRequest):
    """Manually trigger vectorization for a topic."""
    service = request.app.state.service
    try:
        result = await service.vectorize_topic(body.topic_id)
        return result
    except Exception as e:
        logger.error(f"Vectorization failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/search")
async def search_vectors(request: Request, body: SearchRequest):
    """Multi-signal search."""
    service = request.app.state.service
    try:
        results = await service.search_multi_signal(body.query, body.topic_id, body.top_k)
        return {"results": results}
    except Exception as e:
        logger.error(f"Search failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
