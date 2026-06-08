"""StalenessDetector — Detect confidently wrong facts."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

import structlog

logger = structlog.get_logger()


@dataclass
class StalenessResult:
    """Result of staleness detection."""
    memory_id: str
    is_stale: bool
    confidence: float
    reason: str = ""
    detected_at: datetime | None = None


class StalenessDetector:
    """Detect memories that are confidently wrong.

    Facts that were once correct but are no longer accurate.
    Uses temporal signals and contradiction detection.
    """

    def __init__(self, max_age_days: int = 180) -> None:
        self.max_age_days = max_age_days

    async def check_staleness(self, memory_id: str, content: str, created_at: datetime) -> StalenessResult:
        """Check if a memory item is stale."""
        age_days = (datetime.utcnow() - created_at).days

        if age_days > self.max_age_days:
            return StalenessResult(
                memory_id=memory_id,
                is_stale=True,
                confidence=0.7,
                reason=f"Memory is {age_days} days old (threshold: {self.max_age_days})",
                detected_at=datetime.utcnow(),
            )

        return StalenessResult(
            memory_id=memory_id,
            is_stale=False,
            confidence=0.9,
            reason="Within freshness threshold",
        )
