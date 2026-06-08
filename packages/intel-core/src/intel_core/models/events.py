"""Typed Kafka event contracts — schema-versioned frozen dataclasses.

Every Kafka event has a frozen dataclass with schema versioning
(Elegance Principle E6: Typed Event Contracts).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from datetime import datetime


class _JsonMixin:
    """Adds JSON serialization to frozen dataclasses."""

    def to_dict(self) -> dict:
        d = asdict(self)  # type: ignore
        # Convert datetimes to ISO strings
        for k, v in d.items():
            if isinstance(v, datetime):
                d[k] = v.isoformat()
            elif isinstance(v, tuple):
                d[k] = list(v)
        return d

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), default=str)


@dataclass(frozen=True)
class TopicSubmittedEvent(_JsonMixin):
    topic_id: str
    principal_id: str = ""
    tenant_id: str = ""
    title: str = ""
    description: str = ""
    submitted_at: datetime = field(default_factory=datetime.utcnow)
    schema_version: str = "intel.v3.topic.submitted"


@dataclass(frozen=True)
class TopicApprovedEvent(_JsonMixin):
    topic_id: str
    approved_by: str = ""
    approved_at: datetime = field(default_factory=datetime.utcnow)
    exploration_config: dict = field(default_factory=dict)
    schema_version: str = "intel.v3.topic.approved"


@dataclass(frozen=True)
class ResearchCompleteEvent(_JsonMixin):
    topic_id: str
    source_count: int = 0
    chunk_count: int = 0
    completed_at: datetime = field(default_factory=datetime.utcnow)
    schema_version: str = "intel.v3.topic.research_complete"


@dataclass(frozen=True)
class TopicEnhancedEvent(_JsonMixin):
    topic_id: str
    debate_score: float = 0.0
    news_items_added: int = 0
    enhanced_at: datetime = field(default_factory=datetime.utcnow)
    schema_version: str = "intel.v3.topic.enhanced"


@dataclass(frozen=True)
class TopicVectorizedEvent(_JsonMixin):
    topic_id: str
    vectors_upserted: int = 0
    collection: str = "intel_evidence"
    vectorized_at: datetime = field(default_factory=datetime.utcnow)
    schema_version: str = "intel.v3.topic.vectorized"


@dataclass(frozen=True)
class GraphBuiltEvent(_JsonMixin):
    topic_id: str
    entities_created: int = 0
    relationships_created: int = 0
    hugegraph_entities: int = 0
    falkordb_projections: int = 0
    built_at: datetime = field(default_factory=datetime.utcnow)
    schema_version: str = "intel.v3.topic.graph_built"


@dataclass(frozen=True)
class TopicVerifiedEvent(_JsonMixin):
    topic_id: str
    claims_verified: int = 0
    claims_contested: int = 0
    calibration_score: float = 0.0
    verified_at: datetime = field(default_factory=datetime.utcnow)
    schema_version: str = "intel.v3.topic.verified"


@dataclass(frozen=True)
class HotInsightProjectedEvent(_JsonMixin):
    topic_id: str
    insight_id: str = ""
    query_hash: str = ""
    ttl_seconds: int = 3600
    projected_at: datetime = field(default_factory=datetime.utcnow)
    schema_version: str = "intel.v3.hot_insight.projected"


@dataclass(frozen=True)
class JarvisQueryEvent(_JsonMixin):
    query_id: str = ""
    principal_id: str = ""
    query: str = ""
    route: str = ""
    execution_mode: str = ""
    latency_ms: int = 0
    quality_score: float = 0.0
    queried_at: datetime = field(default_factory=datetime.utcnow)
    schema_version: str = "intel.v3.jarvis.query"


@dataclass(frozen=True)
class EvolutionCycleCompletedEvent(_JsonMixin):
    cycle_id: str = ""
    baseline_score: float = 0.0
    improved_score: float = 0.0
    changes_applied: tuple = ()
    completed_at: datetime = field(default_factory=datetime.utcnow)
    schema_version: str = "intel.v3.evolution.cycle_completed"


@dataclass(frozen=True)
class SimulationCompletedEvent(_JsonMixin):
    simulation_id: str = ""
    topic_id: str = ""
    agents_count: int = 0
    rounds_completed: int = 0
    insights_generated: int = 0
    completed_at: datetime = field(default_factory=datetime.utcnow)
    schema_version: str = "intel.v3.simulation.completed"


# ---- Aliases ----
TopicResearchCompleteEvent = ResearchCompleteEvent
TopicGraphBuiltEvent = GraphBuiltEvent


@dataclass(frozen=True)
class TopicStaleEvent(_JsonMixin):
    topic_id: str
    age_days: int = 0
    detected_at: datetime = field(default_factory=datetime.utcnow)
    schema_version: str = "intel.v3.topic.stale"


@dataclass(frozen=True)
class PipelineCompleteEvent(_JsonMixin):
    topic_id: str
    pipeline_id: str = ""
    verification_score: float = 0.0
    all_gates_passed: bool = False
    completed_at: datetime = field(default_factory=datetime.utcnow)
    schema_version: str = "intel.v3.pipeline.complete"


@dataclass(frozen=True)
class TopicMaturedEvent(_JsonMixin):
    topic_id: str
    quality_score: float = 0.0
    matured_at: datetime = field(default_factory=datetime.utcnow)
    schema_version: str = "intel.v3.topic.matured"


# Kafka topic names mapped to event types
KAFKA_TOPICS = {
    "intel.topic.submitted": TopicSubmittedEvent,
    "intel.topic.approved": TopicApprovedEvent,
    "intel.topic.research_complete": ResearchCompleteEvent,
    "intel.topic.enhanced": TopicEnhancedEvent,
    "intel.topic.vectorized": TopicVectorizedEvent,
    "intel.topic.graph_built": GraphBuiltEvent,
    "intel.topic.verified": TopicVerifiedEvent,
    "intel.topic.stale": TopicStaleEvent,
    "intel.topic.matured": TopicMaturedEvent,
    "intel.hot_insight.projected": HotInsightProjectedEvent,
    "intel.jarvis.query": JarvisQueryEvent,
    "intel.evolution.cycle_completed": EvolutionCycleCompletedEvent,
    "intel.simulation.completed": SimulationCompletedEvent,
    "intel.pipeline.complete": PipelineCompleteEvent,
}
