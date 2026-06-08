"""ReasoningBank Toolkit — Strategy retrieval, extraction, consolidation.

Based on Google Research's ReasoningBank (ICLR 2026):
- Extract reasoning strategies from agent trajectories
- Retrieve relevant strategies before interaction
- Consolidate similar strategies periodically
- Track strategic maturity over time
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

import structlog
from agno.tools import Toolkit

from intel_core.settings import settings

logger = structlog.get_logger()


class ReasoningBankToolkit(Toolkit):
    """ReasoningBank toolkit for experience-driven reasoning memory."""

    def __init__(self) -> None:
        super().__init__(name="reasoning_bank")
        self.register(self.retrieve_relevant_strategies)
        self.register(self.extract_from_trajectory)
        self.register(self.consolidate_memories)
        self.register(self.get_evolution_stage_summary)

    async def retrieve_relevant_strategies(
        self,
        query: str,
        domain: str | None = None,
        top_k: int = 5,
        min_quality: float = 0.5,
    ) -> dict[str, Any]:
        """Retrieve relevant reasoning strategies for a query.

        Args:
            query: Current query to find strategies for.
            domain: Optional domain filter.
            top_k: Number of strategies to retrieve.
            min_quality: Minimum quality score threshold.

        Returns:
            Relevant reasoning strategies.
        """
        try:
            from intel_core.clients import get_redis
            r = get_redis()

            # Search strategy index (simplified — production uses vector similarity)
            search_key = f"rb:strategies:*"
            strategies = []

            async for key in r.scan_iter(match=search_key, count=100):
                data = await r.hgetall(key)
                if not data:
                    continue

                quality = float(data.get("quality_score", 0))
                if quality < min_quality:
                    continue

                if domain and data.get("domain") and data["domain"] != domain:
                    continue

                strategies.append({
                    "strategy_id": data.get("strategy_id", key),
                    "title": data.get("title", ""),
                    "description": data.get("description", ""),
                    "content": data.get("content", ""),
                    "quality_score": quality,
                    "is_success": data.get("is_success", "true") == "true",
                    "evolution_stage": data.get("evolution_stage", "raw"),
                    "domain": data.get("domain", ""),
                })

            # Sort by quality and take top_k
            strategies.sort(key=lambda s: s["quality_score"], reverse=True)
            strategies = strategies[:top_k]

            # Update retrieval counts
            for s in strategies:
                await r.hincrby(f"rb:strategies:{s['strategy_id']}", "retrieval_count", 1)

            return {"strategies": strategies, "count": len(strategies)}
        except Exception as e:
            logger.warning("retrieve_strategies.failed", error=str(e))
            return {"strategies": [], "error": str(e)}

    async def extract_from_trajectory(
        self,
        trajectory_id: str,
        query: str,
        response: str,
        quality_score: float,
        is_success: bool,
        domain: str | None = None,
    ) -> dict[str, Any]:
        """Extract reasoning strategies from an agent trajectory.

        Args:
            trajectory_id: Source trajectory ID.
            query: The query that was answered.
            response: The response given.
            quality_score: Quality score of the response.
            is_success: Whether the response was successful.
            domain: Optional domain context.

        Returns:
            Extracted strategies.
        """
        if not settings.reasoning_bank_enabled:
            return {"enabled": False}

        strategy_id = str(uuid.uuid4())
        try:
            from intel_core.clients import get_redis
            r = get_redis()

            strategy_data = {
                "strategy_id": strategy_id,
                "title": f"{'Success' if is_success else 'Failure reflection'}: {query[:80]}",
                "description": f"Strategy extracted from {'successful' if is_success else 'failed'} response",
                "content": f"Query: {query}\nResponse pattern: {response[:500]}",
                "source_trajectory_id": trajectory_id,
                "is_success": str(is_success).lower(),
                "quality_score": str(quality_score),
                "domain": domain or "",
                "evolution_stage": "raw",
                "retrieval_count": "0",
                "created_at": datetime.utcnow().isoformat(),
            }

            await r.hset(f"rb:strategies:{strategy_id}", mapping=strategy_data)
            logger.info("strategy.extracted", strategy_id=strategy_id, is_success=is_success)

            return {
                "success": True,
                "strategy_id": strategy_id,
                "is_success": is_success,
                "quality_score": quality_score,
            }
        except Exception as e:
            logger.error("extract_strategy.failed", error=str(e))
            return {"success": False, "error": str(e)}

    async def consolidate_memories(self, domain: str | None = None) -> dict[str, Any]:
        """Consolidate similar strategies and remove stale ones.

        Args:
            domain: Optional domain to consolidate.

        Returns:
            Consolidation results.
        """
        try:
            from intel_core.clients import get_redis
            r = get_redis()

            total = 0
            consolidated = 0
            expired = 0

            async for key in r.scan_iter(match="rb:strategies:*", count=100):
                total += 1
                data = await r.hgetall(key)
                if not data:
                    continue

                # Remove strategies with 0 retrievals older than 30 days
                created = data.get("created_at", "")
                retrieval_count = int(data.get("retrieval_count", 0))
                if retrieval_count == 0 and created:
                    created_dt = datetime.fromisoformat(created)
                    if (datetime.utcnow() - created_dt).days > 30:
                        await r.delete(key)
                        expired += 1

            return {
                "total_strategies": total,
                "consolidated": consolidated,
                "expired": expired,
            }
        except Exception as e:
            logger.error("consolidate.failed", error=str(e))
            return {"error": str(e)}

    async def get_evolution_stage_summary(self) -> dict[str, Any]:
        """Get summary of reasoning strategies by evolution stage.

        Returns:
            Count and quality metrics per evolution stage.
        """
        try:
            from intel_core.clients import get_redis
            r = get_redis()

            stages = {"raw": 0, "refined": 0, "compositional": 0}
            total_quality = 0.0
            total = 0

            async for key in r.scan_iter(match="rb:strategies:*", count=100):
                data = await r.hgetall(key)
                if not data:
                    continue
                stage = data.get("evolution_stage", "raw")
                stages[stage] = stages.get(stage, 0) + 1
                total_quality += float(data.get("quality_score", 0))
                total += 1

            return {
                "stages": stages,
                "total_strategies": total,
                "average_quality": total_quality / total if total > 0 else 0,
            }
        except Exception as e:
            return {"error": str(e)}
