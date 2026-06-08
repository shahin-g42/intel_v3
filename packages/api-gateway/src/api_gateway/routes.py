"""API Gateway — API routes."""

from fastapi import APIRouter

router = APIRouter(prefix="/api/v3/api-gateway", tags=["API Gateway"])


@router.get("/status")
async def status() -> dict[str, str]:
    return {"service": "api-gateway", "status": "operational"}
