"""MultiScopeMemory — Composable identity scoping (Mem0 2026 pattern).

Memory scoped to user_id, agent_id, session_id, org_id.
Each scope is independent and composable.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

import structlog

logger = structlog.get_logger()


@dataclass
class MemoryItem:
    """A single memory item with scope."""
    item_id: str
    content: str
    scope_type: str  # "user_id", "agent_id", "session_id", "org_id"
    scope_value: str
    metadata: dict[str, Any] = field(default_factory=dict)
    embedding: list[float] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    access_count: int = 0


class MultiScopeMemory:
    """Composable multi-scope memory system.

    Stores and retrieves memories scoped to different identity dimensions:
    - user_id: Personal memories per user
    - agent_id: Agent-specific learned knowledge
    - session_id: Session-scoped working memory
    - org_id: Organization-wide shared knowledge
    """

    def __init__(
        self,
        scopes: list[str] | None = None,
        actor_aware: bool = True,
        procedural_memory: bool = True,
        staleness_detection: bool = True,
    ) -> None:
        self.scopes = scopes or ["user_id", "agent_id", "session_id", "org_id"]
        self.actor_aware = actor_aware
        self.procedural_memory = procedural_memory
        self.staleness_detection = staleness_detection

    async def store(self, item: MemoryItem) -> bool:
        """Store a memory item in the appropriate scope."""
        try:
            from intel_core.clients import get_redis
            r = get_redis()
            key = f"memory:{item.scope_type}:{item.scope_value}:{item.item_id}"
            data = {
                "item_id": item.item_id,
                "content": item.content,
                "scope_type": item.scope_type,
                "scope_value": item.scope_value,
                "metadata": str(item.metadata),
                "created_at": item.created_at.isoformat(),
                "access_count": "0",
            }
            await r.hset(key, mapping=data)
            await r.expire(key, 86400 * 365)  # 1 year TTL
            return True
        except Exception as e:
            logger.error("memory.store_failed", error=str(e))
            return False

    async def retrieve(
        self,
        query: str,
        scope_type: str,
        scope_value: str,
        top_k: int = 10,
    ) -> list[MemoryItem]:
        """Retrieve memories for a given scope."""
        try:
            from intel_core.clients import get_redis
            r = get_redis()
            pattern = f"memory:{scope_type}:{scope_value}:*"
            items = []
            async for key in r.scan_iter(match=pattern, count=100):
                data = await r.hgetall(key)
                if data:
                    items.append(MemoryItem(
                        item_id=data.get("item_id", ""),
                        content=data.get("content", ""),
                        scope_type=data.get("scope_type", ""),
                        scope_value=data.get("scope_value", ""),
                    ))
            return items[:top_k]
        except Exception as e:
            logger.error("memory.retrieve_failed", error=str(e))
            return []

    async def retrieve_multi_scope(
        self,
        query: str,
        scopes: dict[str, str],
        top_k: int = 10,
    ) -> list[MemoryItem]:
        """Retrieve memories across multiple scopes."""
        all_items = []
        for scope_type, scope_value in scopes.items():
            if scope_type in self.scopes:
                items = await self.retrieve(query, scope_type, scope_value, top_k)
                all_items.extend(items)
        return all_items[:top_k]
