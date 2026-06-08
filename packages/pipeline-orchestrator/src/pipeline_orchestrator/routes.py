"""Pipeline Orchestrator API routes."""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Query, Request

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/status/{topic_id}")
async def get_pipeline_status(topic_id: str, request: Request):
    """Get pipeline status for a topic."""
    service = request.app.state.service
    status = await service.get_pipeline_status(topic_id)
    if not status:
        raise HTTPException(status_code=404, detail=f"No pipeline for topic {topic_id}")
    return status


@router.get("/runs")
async def list_pipeline_runs(
    request: Request,
    status: str | None = None,
    limit: int = Query(50, ge=1, le=1000),
):
    """List pipeline runs."""
    service = request.app.state.service
    runs = await service.list_pipeline_runs(status=status, limit=limit)
    return {"runs": runs}
