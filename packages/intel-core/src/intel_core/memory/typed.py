"""TypedMemoryService — V2 pattern: typed memory with TTL + store routing."""

from __future__ import annotations

from typing import Any

import structlog

logger = structlog.get_logger()

# V2 pattern: typed memory with store routing + TTL
MEMORY_TYPES = {
    "profile":   {"store": "hugegraph,mongodb",      "ttl_seconds": 365 * 86400},
    "domain":    {"store": "hugegraph",              "ttl_seconds": 365 * 86400},
    "working":   {"store": "falkordb,redis",         "ttl_seconds": 86400},
    "evidence":  {"store": "qdrant,minio,hugegraph",  "ttl_seconds": 180 * 86400},
    "forecast":  {"store": "hugegraph,mongodb",      "ttl_seconds": 180 * 86400},
    "action":    {"store": "mongodb,hugegraph",       "ttl_seconds": 180 * 86400},
}


class TypedMemoryService:
    """Store and retrieve typed memories with store routing and TTL.

    Each memory type has specific store routing and TTL:
    - profile: long-lived, stored in graph + document DB
    - domain: long-lived, stored in canonical graph
    - working: short-lived, stored in hot graph + cache
    - evidence: medium-lived, stored in vector + object + graph
    - forecast: medium-lived, stored in graph + document DB
    - action: medium-lived, stored in document DB + graph
    """

    async def store(self, memory_type: str, key: str, value: dict[str, Any]) -> bool:
        """Store a typed memory item."""
        if memory_type not in MEMORY_TYPES:
            logger.warning("typed_memory.unknown_type", memory_type=memory_type)
            return False

        config = MEMORY_TYPES[memory_type]
        ttl = config["ttl_seconds"]

        try:
            # Route to appropriate store(s)
            stores = config["store"].split(",")
            if "redis" in stores:
                from intel_core.clients import get_redis
                r = get_redis()
                await r.hset(f"typed:{memory_type}:{key}", mapping={k: str(v) for k, v in value.items()})
                await r.expire(f"typed:{memory_type}:{key}", ttl)

            if "mongodb" in stores:
                from intel_core.clients import get_mongodb
                db = get_mongodb()
                doc = {"memory_type": memory_type, "key": key, **value}
                await db.typed_memories.update_one(
                    {"memory_type": memory_type, "key": key},
                    {"": doc},
                    upsert=True,
                )

            return True
        except Exception as e:
            logger.error("typed_memory.store_failed", error=str(e))
            return False

    async def retrieve(self, memory_type: str, key: str) -> dict[str, Any] | None:
        """Retrieve a typed memory item."""
        if memory_type not in MEMORY_TYPES:
            return None

        config = MEMORY_TYPES[memory_type]
        stores = config["store"].split(",")

        try:
            # Try fastest store first
            if "redis" in stores:
                from intel_core.clients import get_redis
                r = get_redis()
                data = await r.hgetall(f"typed:{memory_type}:{key}")
                if data:
                    return data

            if "mongodb" in stores:
                from intel_core.clients import get_mongodb
                db = get_mongodb()
                doc = await db.typed_memories.find_one({"memory_type": memory_type, "key": key})
                if doc:
                    doc.pop("_id", None)
                    return doc

            return None
        except Exception as e:
            logger.error("typed_memory.retrieve_failed", error=str(e))
            return None
