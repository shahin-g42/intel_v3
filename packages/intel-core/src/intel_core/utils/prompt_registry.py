"""PromptRegistry — Version-controlled prompt storage for self-evolution.

Each agent prompt is registered with a binding (domain_pack + agent_kind + version).
The self-evolution engine can update prompt versions without redeployment.

Inspired by v2 PromptRegistryService pattern.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

import structlog

logger = structlog.get_logger()


class PromptBinding:
    """Identifies a specific prompt registration."""

    def __init__(
        self,
        domain_pack: str,
        agent_kind: str,
        version: str = "1.0.0",
    ):
        self.domain_pack = domain_pack
        self.agent_kind = agent_kind
        self.version = version

    @property
    def key(self) -> str:
        return f"{self.domain_pack}:{self.agent_kind}"


class PromptRegistry:
    """Version-controlled prompt storage.

    Every agent prompt is registered with:
    - binding: (domain_pack, agent_kind, version)
    - content: The actual prompt text
    - metadata: Author, description, tags

    The self-evolution engine can update prompt versions without redeployment.
    """

    def __init__(self) -> None:
        self._cache: dict[str, dict[str, Any]] = {}

    async def register(
        self,
        binding: PromptBinding,
        content: str,
        author: str = "system",
        description: str = "",
        tags: list[str] | None = None,
    ) -> str:
        """Register a new prompt version. Returns prompt_id."""
        prompt_id = str(uuid.uuid4())
        try:
            from intel_core.clients import get_mongodb
            client = await get_mongodb()
            db = client["intel_v3"]

            record = {
                "prompt_id": prompt_id,
                "binding_key": binding.key,
                "domain_pack": binding.domain_pack,
                "agent_kind": binding.agent_kind,
                "version": binding.version,
                "content": content,
                "author": author,
                "description": description,
                "tags": tags or [],
                "is_active": True,
                "created_at": datetime.utcnow(),
            }

            # Deactivate previous active versions for this binding
            await db.prompt_registry.update_many(
                {"binding_key": binding.key, "is_active": True},
                {"$set": {"is_active": False}},
            )

            # Insert new version as active
            await db.prompt_registry.insert_one(record)

            # Update cache
            self._cache[binding.key] = record

            logger.debug(
                "prompt_registry.registered",
                binding_key=binding.key,
                version=binding.version,
                prompt_id=prompt_id,
            )
        except Exception as e:
            logger.error("prompt_registry.register_failed", error=str(e))
            # Fall back to in-memory cache
            self._cache[binding.key] = {
                "prompt_id": prompt_id,
                "content": content,
                "version": binding.version,
            }
        return prompt_id

    async def get_latest(
        self,
        domain_pack: str,
        agent_kind: str,
    ) -> dict[str, Any] | None:
        """Get the latest active prompt for a binding."""
        binding_key = f"{domain_pack}:{agent_kind}"

        # Check cache first
        cached = self._cache.get(binding_key)
        if cached and cached.get("is_active"):
            return cached

        try:
            from intel_core.clients import get_mongodb
            client = await get_mongodb()
            db = client["intel_v3"]

            record = await db.prompt_registry.find_one(
                {"binding_key": binding_key, "is_active": True},
                sort=[("created_at", -1)],
            )
            if record:
                self._cache[binding_key] = record
            return record
        except Exception as e:
            logger.error("prompt_registry.get_latest_failed", error=str(e))
            return self._cache.get(binding_key)

    async def get_by_version(
        self,
        domain_pack: str,
        agent_kind: str,
        version: str,
    ) -> dict[str, Any] | None:
        """Get a specific prompt version."""
        binding_key = f"{domain_pack}:{agent_kind}"
        try:
            from intel_core.clients import get_mongodb
            client = await get_mongodb()
            db = client["intel_v3"]

            return await db.prompt_registry.find_one({
                "binding_key": binding_key,
                "version": version,
            })
        except Exception as e:
            logger.error("prompt_registry.get_by_version_failed", error=str(e))
            return None

    async def list_versions(
        self,
        domain_pack: str,
        agent_kind: str,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        """List all versions for a binding (newest first)."""
        binding_key = f"{domain_pack}:{agent_kind}"
        try:
            from intel_core.clients import get_mongodb
            client = await get_mongodb()
            db = client["intel_v3"]

            cursor = db.prompt_registry.find(
                {"binding_key": binding_key}
            ).sort("created_at", -1).limit(limit)
            return await cursor.to_list(length=limit)
        except Exception as e:
            logger.error("prompt_registry.list_versions_failed", error=str(e))
            return []

    async def update_version(
        self,
        domain_pack: str,
        agent_kind: str,
        new_content: str,
        new_version: str,
        author: str = "self-evolution",
    ) -> str:
        """Update a prompt via self-evolution (creates new version, activates it).

        Called by the self-evolution engine when it improves a prompt.
        """
        binding = PromptBinding(
            domain_pack=domain_pack,
            agent_kind=agent_kind,
            version=new_version,
        )
        return await self.register(
            binding=binding,
            content=new_content,
            author=author,
            description=f"Auto-evolved to v{new_version}",
            tags=["self-evolved"],
        )

    async def deactivate(self, prompt_id: str) -> bool:
        """Deactivate a prompt version."""
        try:
            from intel_core.clients import get_mongodb
            client = await get_mongodb()
            db = client["intel_v3"]

            result = await db.prompt_registry.update_one(
                {"prompt_id": prompt_id},
                {"$set": {"is_active": False}},
            )
            return result.modified_count > 0
        except Exception as e:
            logger.error("prompt_registry.deactivate_failed", error=str(e))
            return False

    async def get_all_active(self) -> list[dict[str, Any]]:
        """Get all active prompts (for system-wide prompt audit)."""
        try:
            from intel_core.clients import get_mongodb
            client = await get_mongodb()
            db = client["intel_v3"]

            cursor = db.prompt_registry.find({"is_active": True})
            return await cursor.to_list(length=500)
        except Exception as e:
            logger.error("prompt_registry.get_all_active_failed", error=str(e))
            return []

    def invalidate_cache(self, binding_key: str | None = None) -> None:
        """Clear cache for a specific binding or all."""
        if binding_key:
            self._cache.pop(binding_key, None)
        else:
            self._cache.clear()
        logger.debug("prompt_registry.cache_invalidated", binding_key=binding_key)
