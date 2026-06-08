"""TrajectoryRecorder — Record agent interactions for ReasoningBank."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

import structlog

logger = structlog.get_logger()


class TrajectoryRecorder:
    """Record full agent interaction trajectories.

    Used by ReasoningBank to extract reasoning strategies
    from both successful and failed interactions.
    """

    async def record(
        self,
        agent_id: str,
        session_id: str,
        query: str,
        response: str,
        tools_used: list[str] | None = None,
        steps: list[str] | None = None,
        quality_score: float = 0.0,
        latency_ms: int = 0,
        is_success: bool = True,
    ) -> str:
        """Record a trajectory and return trajectory ID."""
        trajectory_id = str(uuid.uuid4())
        try:
            from intel_core.clients import get_mongodb
            db = get_mongodb()
            await db.trajectories.insert_one({
                "trajectory_id": trajectory_id,
                "agent_id": agent_id,
                "session_id": session_id,
                "query": query,
                "response": response,
                "tools_used": tools_used or [],
                "steps": steps or [],
                "quality_score": quality_score,
                "latency_ms": latency_ms,
                "is_success": is_success,
                "created_at": datetime.utcnow(),
            })
            logger.debug("trajectory.recorded", trajectory_id=trajectory_id)
        except Exception as e:
            logger.error("trajectory.record_failed", error=str(e))
        return trajectory_id

    async def get_recent(self, agent_id: str, limit: int = 10) -> list[dict[str, Any]]:
        """Get recent trajectories for an agent."""
        try:
            from intel_core.clients import get_mongodb
            db = get_mongodb()
            cursor = db.trajectories.find(
                {"agent_id": agent_id}
            ).sort("created_at", -1).limit(limit)
            return await cursor.to_list(length=limit)
        except Exception as e:
            logger.error("trajectory.get_recent_failed", error=str(e))
            return []
