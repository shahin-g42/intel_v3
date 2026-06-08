"""Report models — deep intelligence, proactive briefings, quality gates."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class DeepIntelligenceReport:
    """11-stage deep intelligence report (v2 DeepIntelligenceService pattern)."""
    report_id: str
    topic_id: str
    query: str
    principal_id: str
    stages_completed: tuple[str, ...] = ()
    stages_failed: tuple[str, ...] = ()
    answer_text: str = ""
    evidence_pack_id: str = ""
    graph_entities_used: tuple[str, ...] = ()
    specialist_outputs: dict[str, str] = field(default_factory=dict)
    quality_score: float = 0.0
    execution_mode: str = "standard"  # flash, standard, pro, ultra
    latency_ms: int = 0
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class ProactiveBriefingReport:
    """Unsolicited intelligence briefing (v2 pattern)."""
    briefing_id: str
    topic_ids: tuple[str, ...] = ()
    title: str = ""
    summary: str = ""
    key_findings: tuple[str, ...] = ()
    recommended_actions: tuple[str, ...] = ()
    urgency: str = "normal"
    delivered: bool = False
    delivered_at: datetime | None = None
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class RequestRouterReport:
    """Query classification result from request router."""
    router_id: str
    query: str
    intent: str = ""
    risk_level: str = "low"
    complexity: str = "standard"
    route: str = "standard"  # hot, brief, deep, latest, methodology
    estimated_latency_ms: int = 0
    recommended_execution_mode: str = "standard"
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class QualityGateRecord:
    """Quality gate evaluation result."""
    gate_id: str
    target_id: str
    target_type: str
    citation_coverage: float = 0.0
    evidence_score: float = 0.0
    source_diversity: int = 0
    max_single_source_dominance: float = 0.0
    policy_fit: bool = True
    response_completeness: float = 0.0
    safety_passed: bool = True
    overall_score: float = 0.0
    passed: bool = False
    failed_checks: tuple[str, ...] = ()
    evaluated_at: datetime = field(default_factory=datetime.utcnow)
