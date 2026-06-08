"""Governance models — audit, domain packs, scorecards."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class AuditEvent:
    """Hash-chained audit trail event (v2 pattern).

    Each event includes a hash of the previous event,
    forming a tamper-proof chain.
    """
    event_id: str
    principal_id: str
    tenant_id: str
    action: str
    resource_type: str
    resource_id: str
    details: dict[str, str] = field(default_factory=dict)
    previous_event_hash: str = ""
    event_hash: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)

    def compute_hash(self) -> str:
        """Compute hash of this event for chain integrity."""
        content = (
            f"{self.event_id}:{self.principal_id}:{self.action}:"
            f"{self.resource_type}:{self.resource_id}:{self.previous_event_hash}:"
            f"{self.created_at.isoformat()}"
        )
        return hashlib.sha256(content.encode()).hexdigest()


@dataclass(frozen=True)
class Scorecard:
    """Quality scorecard for a topic or response."""
    scorecard_id: str
    target_id: str
    target_type: str  # "topic" | "response" | "pipeline_run"
    citation_coverage: float = 0.0
    evidence_score: float = 0.0
    source_diversity: int = 0
    policy_fit: bool = True
    response_completeness: float = 0.0
    safety_score: float = 1.0
    overall_score: float = 0.0
    checks_passed: tuple[str, ...] = ()
    checks_failed: tuple[str, ...] = ()
    scored_at: datetime = field(default_factory=datetime.utcnow)


REQUIRED_QUALITY_CHECKS = frozenset({
    "citation_coverage",
    "policy_fit",
    "safety",
    "response_completeness",
})

REQUIRED_BLOCK_TYPES = frozenset({
    "answer_summary",
    "evidence_card",
    "source_citations",
    "artifact_references",
    "graph_path",
})


@dataclass(frozen=True)
class DomainPackManifest:
    """Domain pack YAML manifest (v2 pattern).

    Defines domain-specific configuration including ontology,
    agent roster, model policy, tool policy, and more.
    """
    pack_id: str
    name: str
    version: str = "1.0"
    description: str = ""
    ontology: dict[str, str] = field(default_factory=dict)
    graph_schema_delta: dict[str, str] = field(default_factory=dict)
    agent_roster: tuple[str, ...] = ()
    model_policy: dict[str, str] = field(default_factory=dict)
    tool_policy: dict[str, str] = field(default_factory=dict)
    retrieval_policy: dict[str, str] = field(default_factory=dict)
    forecast_rubrics: dict[str, str] = field(default_factory=dict)
    simulation_tasks: tuple[str, ...] = ()
    approval_policy: dict[str, str] = field(default_factory=dict)
    evaluation_suite: dict[str, str] = field(default_factory=dict)
    compiled: bool = False
    compiled_at: datetime | None = None
    created_at: datetime = field(default_factory=datetime.utcnow)
