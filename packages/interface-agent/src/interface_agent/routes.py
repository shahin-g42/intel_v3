"""Interface Agent (Jarvis) — API routes."""

from fastapi import APIRouter

router = APIRouter(prefix="/api/v3/interface-agent", tags=["Interface Agent (Jarvis)"])


@router.get("/status")
async def status() -> dict[str, str]:
    return {"service": "interface-agent", "status": "operational"}
