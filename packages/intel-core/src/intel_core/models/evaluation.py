"""Evaluation models — runs, audits, topic evaluations."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class EvaluationRun:
    """An evaluation run for an agent or pipeline."""
    run_id: str
    target_id: str
    target_type: str  # "agent", "pipeline", "workflow"
    eval_suite: str = "standard"
    test_cases: tuple[str, ...] = ()
    passed: int = 0
    failed: int = 0
    total_score: float = 0.0
    duration_ms: int = 0
    started_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: datetime | None = None


@dataclass(frozen=True)
class CitationAuditReport:
    """Audit report for citation accuracy in a response."""
    audit_id: str
    response_id: str
    total_claims: int = 0
    cited_claims: int = 0
    uncited_claims: int = 0
    invalid_citations: int = 0
    coverage_ratio: float = 0.0
    audit_passed: bool = False
    details: tuple[str, ...] = ()
    audited_at: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class TopicEvaluationReport:
    """Comprehensive topic evaluation (v2 17-stage pattern)."""
    evaluation_id: str
    topic_id: str
    stages_completed: int = 0
    stages_total: int = 17
    quality_score: float = 0.0
    maturity_score: float = 0.0
    evidence_coverage: float = 0.0
    source_quality: float = 0.0
    graph_connectivity: float = 0.0
    gap_analysis: tuple[str, ...] = ()
    recommendations: tuple[str, ...] = ()
    evaluated_at: datetime = field(default_factory=datetime.utcnow)
