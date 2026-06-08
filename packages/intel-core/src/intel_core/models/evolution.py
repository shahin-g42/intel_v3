"""Self-evolution models — reasoning strategies, evolution cycles, skills, memory scopes."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class EvolutionStage(str, Enum):
    """Strategy evolution stages (ReasoningBank pattern)."""
    RAW = "raw"
    REFINED = "refined"
    COMPOSITIONAL = "compositional"


class SkillCreatorType(str, Enum):
    SYSTEM = "system"
    AGENT = "agent"
    HUMAN = "human"


@dataclass(frozen=True)
class ReasoningStrategy:
    """A distilled reasoning strategy from experience (Google ReasoningBank pattern).

    Extracted from agent interaction trajectories — both successes and failures.
    Evolves from raw → refined → compositional over time.
    """
    strategy_id: str
    title: str
    description: str
    content: str
    source_trajectory_id: str
    is_success: bool
    quality_score: float
    domain: str | None = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    retrieval_count: int = 0
    last_retrieved_at: datetime | None = None
    evolution_stage: EvolutionStage = EvolutionStage.RAW


@dataclass(frozen=True)
class EvolutionCycle:
    """A completed self-evolution cycle."""
    cycle_id: str
    baseline_config_hash: str
    improved_config_hash: str
    baseline_score: float
    improved_score: float
    changes_applied: tuple[str, ...] = ()
    retries_used: int = 0
    status: str = "improved"  # "improved", "plateaued", "manual_required"
    reasoning_strategies_extracted: int = 0
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class SkillDefinition:
    """A structured skill capability (DeerFlow 2.0 + Hermes pattern).

    Skills are structured Markdown capabilities with progressive loading.
    They define workflows, best practices, and tool references.
    """
    skill_id: str
    name: str
    version: str = "1.0"
    description: str = ""
    workflow_steps: tuple[str, ...] = ()
    tool_references: tuple[str, ...] = ()
    best_practices: tuple[str, ...] = ()
    trigger_signatures: tuple[str, ...] = ()
    success_metrics: tuple[str, ...] = ()
    created_by: str = "system"
    evolution_history: tuple[str, ...] = ()
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class MemoryScope:
    """Composable memory identity scope (Mem0 2026 pattern)."""
    scope_type: str  # "user_id", "agent_id", "session_id", "org_id"
    scope_value: str
    parent_scope: MemoryScope | None = None


@dataclass(frozen=True)
class ExtractionResult:
    """Result of reasoning extraction from a trajectory."""
    extraction_id: str
    trajectory_id: str
    strategies_extracted: int = 0
    success_insights: tuple[str, ...] = ()
    failure_reflections: tuple[str, ...] = ()
    quality_score: float = 0.0
    is_success: bool = True
    extracted_at: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class TrajectoryRecord:
    """Full agent interaction trajectory for ReasoningBank extraction."""
    trajectory_id: str
    agent_id: str
    session_id: str
    query: str
    response: str
    tools_used: tuple[str, ...] = ()
    steps: tuple[str, ...] = ()
    quality_score: float = 0.0
    latency_ms: int = 0
    is_success: bool = True
    created_at: datetime = field(default_factory=datetime.utcnow)
