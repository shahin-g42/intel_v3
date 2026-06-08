"""ActorAwareMemory — Provenance tracking in multi-agent systems."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

import structlog

logger = structlog.get_logger()


@dataclass
class ActorMemory:
    """A memory item with actor provenance."""
    memory_id: str
    actor_id: str
    actor_role: str
    content: str
    conversation_id: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)


class ActorAwareMemory:
    """Track who said what in multi-agent conversations."""

    async def store_with_provenance(self, memory: ActorMemory) -> bool:
        try:
            from intel_core.clients import get_redis
            r = get_redis()
            key = f"actor_mem:{memory.actor_id}:{memory.memory_id}"
            await r.hset(key, mapping={
                "actor_id": memory.actor_id,
                "actor_role": memory.actor_role,
                "content": memory.content,
                "conversation_id": memory.conversation_id,
                "created_at": memory.created_at.isoformat(),
            })
            return True
        except Exception as e:
            logger.error("actor_memory.store_failed", error=str(e))
            return False

    async def get_by_actor(self, actor_id: str, limit: int = 20) -> list[ActorMemory]:
        try:
            from intel_core.clients import get_redis
            r = get_redis()
            memories = []
            async for key in r.scan_iter(match=f"actor_mem:{actor_id}:*", count=100):
                data = await r.hgetall(key)
                if data:
                    memories.append(ActorMemory(
                        memory_id=key.split(":")[-1],
                        actor_id=data.get("actor_id", ""),
                        actor_role=data.get("actor_role", ""),
                        content=data.get("content", ""),
                    ))
            return memories[:limit]
        except Exception as e:
            logger.error("actor_memory.retrieve_failed", error=str(e))
            return []
