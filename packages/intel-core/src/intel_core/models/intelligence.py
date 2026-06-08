"""Intelligence models — forecasts, decisions, actions."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class ForecastStatus(str, Enum):
    ACTIVE = "active"
    RESOLVED = "resolved"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


class DecisionStatus(str, Enum):
    DRAFT = "draft"
    OPEN = "open"
    DECIDED = "decided"
    ARCHIVED = "archived"


@dataclass(frozen=True)
class ForecastOutcome:
    """A possible outcome in a forecast."""
    outcome_id: str
    description: str
    probability: float = 0.5
    resolved: bool = False
    resolution_value: bool | None = None


@dataclass(frozen=True)
class ForecastRecord:
    """A forecast with Brier scoring (v2 pattern)."""
    forecast_id: str
    topic_id: str
    question: str
    outcomes: tuple[ForecastOutcome, ...] = ()
    status: ForecastStatus = ForecastStatus.ACTIVE
    brier_score: float | None = None
    calibration_score: float | None = None
    created_by: str = ""
    resolve_by: datetime | None = None
    resolved_at: datetime | None = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class DecisionOutcome:
    """An outcome option in a decision room."""
    option_id: str
    description: str
    recommendation_score: float = 0.0
    risk_level: str = "medium"
    dissent_notes: tuple[str, ...] = ()
    selected: bool = False


@dataclass(frozen=True)
class DecisionRoom:
    """Structured decision room (v2 pattern)."""
    room_id: str
    topic_id: str
    question: str
    options: tuple[DecisionOutcome, ...] = ()
    recommendation: str = ""
    dissent: str = ""
    risk_register: tuple[str, ...] = ()
    status: DecisionStatus = DecisionStatus.DRAFT
    decided_at: datetime | None = None
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class ActionDraft:
    """A draft action requiring approval (v2 pattern)."""
    action_id: str
    principal_id: str
    topic_id: str
    action_type: str
    payload: dict[str, str] = field(default_factory=dict)
    risk_class: str = "low"
    requires_confirmation: bool = False
    approved: bool = False
    approved_by: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class ActionReceipt:
    """Receipt for a completed action."""
    receipt_id: str
    action_id: str
    executed_by: str
    result: str = ""
    success: bool = True
    executed_at: datetime = field(default_factory=datetime.utcnow)
