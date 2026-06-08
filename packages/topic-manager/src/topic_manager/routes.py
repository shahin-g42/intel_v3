"""Topic Manager API routes."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from intel_core.models.topic import TopicNode, TopicSubmission, TopicStatus
from intel_core.models.identity import PrincipalContext
from pydantic import BaseModel

logger = logging.getLogger(__name__)

router = APIRouter()


class SubmitTopicRequest(BaseModel):
    """Request body for topic submission."""
    name: str
    description: str
    domain: str
    complexity: str = "medium"
    freshness_required: bool = False
    source_types: list[str] = ["web", "academic"]
    parent_id: str | None = None
    tags: list[str] = []


class ApproveTopicRequest(BaseModel):
    """Request body for topic approval."""
    exploration_config: dict[str, Any] | None = None


@router.post("/", response_model=TopicNode, status_code=201)
async def submit_topic(
    request: Request,
    body: SubmitTopicRequest,
):
    """Submit a new topic for approval."""
    service: TopicManagerService = request.app.state.service
    principal: PrincipalContext = request.state.principal
    
    submission = TopicSubmission(
        submission_id=generate_id("sub"),
        name=body.name,
        description=body.description,
        domain=body.domain,
        complexity=body.complexity,
        freshness_required=body.freshness_required,
        source_types=body.source_types,
        parent_id=body.parent_id,
        tags=body.tags,
    )
    
    try:
        topic = await service.submit_topic(submission, principal)
        return topic
    except Exception as e:
        logger.error(f"Failed to submit topic: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{topic_id}", response_model=TopicNode)
async def get_topic(topic_id: str, request: Request):
    """Get a topic by ID."""
    service: TopicManagerService = request.app.state.service
    topic = await service.get_topic(topic_id)
    if not topic:
        raise HTTPException(status_code=404, detail=f"Topic {topic_id} not found")
    return topic


@router.post("/{topic_id}/approve", response_model=TopicNode)
async def approve_topic(
    topic_id: str,
    request: Request,
    body: ApproveTopicRequest | None = None,
):
    """Approve a topic and trigger exploration."""
    service: TopicManagerService = request.app.state.service
    principal: PrincipalContext = request.state.principal
    
    try:
        topic = await service.approve_topic(
            topic_id,
            principal,
            exploration_config=body.exploration_config if body else None,
        )
        return topic
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Failed to approve topic: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{topic_id}/mark-exploring", response_model=TopicNode)
async def mark_exploring(topic_id: str, request: Request):
    """Mark topic as actively being explored."""
    service: TopicManagerService = request.app.state.service
    try:
        topic = await service.mark_exploring(topic_id)
        return topic
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/{topic_id}/mark-mature", response_model=TopicNode)
async def mark_mature(
    topic_id: str,
    request: Request,
    quality_score: float = Query(..., ge=0.0, le=1.0),
):
    """Mark topic as mature (research complete)."""
    service: TopicManagerService = request.app.state.service
    try:
        topic = await service.mark_mature(topic_id, quality_score)
        return topic
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/", response_model=list[TopicNode])
async def list_topics(
    request: Request,
    status: TopicStatus | None = None,
    domain: str | None = None,
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
):
    """List topics with optional filters."""
    service: TopicManagerService = request.app.state.service
    topics = await service.list_topics(
        status=status,
        domain=domain,
        limit=limit,
        offset=offset,
    )
    return topics


# Import service and utility functions
from topic_manager.service import TopicManagerService
from intel_core.utils.crypto import generate_id
