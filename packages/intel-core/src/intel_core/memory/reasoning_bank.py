"""ReasoningBank — Experience-driven reasoning memory.

Based on Google Research ReasoningBank (ICLR 2026):
- Extract strategies from trajectories (success + failure)
- Retrieve relevant strategies before interaction
- Consolidate similar strategies
- MaTTS (Memory-Aware Test-Time Scaling)
"""

from __future__ import annotations

from typing import Any

import structlog
from intel_core.settings import settings

logger = structlog.get_logger()


class ReasoningBank:
    """ReasoningBank for experience-driven memory.

    Stores reasoning strategies extracted from agent interactions.
    Both successes and failures generate strategies.
    Strategies evolve: raw -> refined -> compositional.
    """

    def __init__(
        self,
        extraction_model: Any = None,
        self_judge: bool = True,
        learn_from_failures: bool = True,
        matts_enabled: bool = True,
    ) -> None:
        self.extraction_model = extraction_model
        self.self_judge = self_judge
        self.learn_from_failures = learn_from_failures
        self.matts_enabled = matts_enabled

    async def extract_and_store(
        self,
        trajectory: Any,
        quality_score: float,
        is_success: bool,
    ) -> dict[str, Any]:
        """Extract reasoning strategies from a trajectory.

        Args:
            trajectory: Full agent interaction trajectory.
            quality_score: Quality score of the response.
            is_success: Whether the response was successful.

        Returns:
            Extraction result with strategy IDs.
        """
        if not settings.reasoning_bank_enabled:
            return {"enabled": False}

        if not is_success and not self.learn_from_failures:
            return {"skipped": True, "reason": "failures_disabled"}

        # Use the ReasoningBankToolkit for actual extraction
        from intel_core.toolkits.reasoning_bank import ReasoningBankToolkit
        toolkit = ReasoningBankToolkit()
        result = await toolkit.extract_from_trajectory(
            trajectory_id=getattr(trajectory, "trajectory_id", "unknown"),
            query=getattr(trajectory, "query", ""),
            response=getattr(trajectory, "response", ""),
            quality_score=quality_score,
            is_success=is_success,
        )
        return result

    async def retrieve_relevant(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        """Retrieve relevant strategies for a query."""
        from intel_core.toolkits.reasoning_bank import ReasoningBankToolkit
        toolkit = ReasoningBankToolkit()
        result = await toolkit.retrieve_relevant_strategies(query=query, top_k=top_k)
        return result.get("strategies", [])
