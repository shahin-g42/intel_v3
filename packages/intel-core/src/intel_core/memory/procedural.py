"""ProceduralMemory — Store learned workflows and processes."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

import structlog

logger = structlog.get_logger()


@dataclass
class Procedure:
    """A learned procedure or workflow."""
    procedure_id: str
    name: str
    description: str
    steps: list[str] = field(default_factory=list)
    tool_sequence: list[str] = field(default_factory=list)
    success_rate: float = 0.0
    usage_count: int = 0
    created_at: datetime = field(default_factory=datetime.utcnow)


class ProceduralMemory:
    """Store and retrieve learned workflows and tool-use habits."""

    async def store_procedure(self, procedure: Procedure) -> bool:
        try:
            from intel_core.clients import get_redis
            r = get_redis()
            key = f"proc:{procedure.procedure_id}"
            await r.hset(key, mapping={
                "name": procedure.name,
                "description": procedure.description,
                "steps": str(procedure.steps),
                "tool_sequence": str(procedure.tool_sequence),
                "success_rate": str(procedure.success_rate),
            })
            return True
        except Exception as e:
            logger.error("procedural.store_failed", error=str(e))
            return False

    async def retrieve_procedures(self, query: str, top_k: int = 5) -> list[Procedure]:
        try:
            from intel_core.clients import get_redis
            r = get_redis()
            procedures = []
            async for key in r.scan_iter(match="proc:*", count=100):
                data = await r.hgetall(key)
                if data:
                    procedures.append(Procedure(
                        procedure_id=key.replace("proc:", ""),
                        name=data.get("name", ""),
                        description=data.get("description", ""),
                    ))
            return procedures[:top_k]
        except Exception as e:
            logger.error("procedural.retrieve_failed", error=str(e))
            return []
