"""Global Intelligence API routes."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Request

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/status")
async def get_status():
    return {"service": "global-intelligence", "status": "operational"}
