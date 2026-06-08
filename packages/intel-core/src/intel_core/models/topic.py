"""Topic models — topic lifecycle, submissions, characteristics."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class TopicStatus(str, Enum):
    """Topic lifecycle states."""
    PENDING = "pending"
    SUBMITTED = "submitted"
    APPROVED = "approved"
    EXPLORING = "exploring"
    RESEARCH_COMPLETE = "research_complete"
    ENHANCED = "enhanced"
    VECTORIZED = "vectorized"
    GRAPH_BUILT = "graph_built"
    VERIFIED = "verified"
    MATURE = "mature"
    STALE = "stale"
    ARCHIVED = "archived"


class TopicPriority(str, Enum):
    """Topic priority levels."""
    CRITICAL = "critical"
    HIGH = "high"
    NORMAL = "normal"
    LOW = "low"


@dataclass(frozen=True)
class TopicCharacteristics:
    """Extracted characteristics of a topic."""
    complexity: str = "medium"
    freshness_required: bool = False
    source_types: tuple[str, ...] = ("web", "academic")
    key_entities: tuple[str, ...] = ()
    key_concepts: tuple[str, ...] = ()
    domain_tags: tuple[str, ...] = ()
    geographic_scope: tuple[str, ...] = ()
    temporal_scope: str = ""
    complexity_score: float = 0.5
    controversy_level: float = 0.0


@dataclass
class TopicSubmission:
    """A topic submitted for research."""
    submission_id: str = ""
    name: str = ""
    description: str = ""
    domain: str = ""
    complexity: str = "medium"
    freshness_required: bool = False
    source_types: list[str] = field(default_factory=lambda: ["web", "academic"])
    parent_id: str | None = None
    tags: list[str] = field(default_factory=list)
    priority: TopicPriority = TopicPriority.NORMAL
    submitted_by: str = ""
    title: str = ""
    topic_id: str = ""
    initial_queries: tuple[str, ...] = ()
    submitted_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class TopicNode:
    """A topic in the knowledge graph."""
    topic_id: str
    name: str = ""
    title: str = ""
    description: str = ""
    domain: str = ""
    status: TopicStatus = TopicStatus.PENDING
    priority: TopicPriority = TopicPriority.NORMAL
    characteristics: TopicCharacteristics = field(default_factory=TopicCharacteristics)
    created_by: str = ""
    parent_id: str | None = None
    parent_topic_id: str = ""
    child_topic_ids: tuple[str, ...] = ()
    evidence_pack_ids: tuple[str, ...] = ()
    source_ids: tuple[str, ...] = ()
    domain_pack_id: str = ""
    quality_score: float = 0.0
    maturity_score: float = 0.0
    tags: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    approved_by: str = ""
    approved_at: datetime | None = None
    matured_at: datetime | None = None
    last_researched_at: datetime | None = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict[str, Any]:
        """Serialize to dict for MongoDB."""
        from dataclasses import asdict
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TopicNode:
        """Deserialize from MongoDB dict."""
        # Filter out _id and other non-model fields
        clean = {k: v for k, v in data.items() if k != "_id" and k in cls.__dataclass_fields__}
        # Handle nested characteristics
        if "characteristics" in clean and isinstance(clean["characteristics"], dict):
            chars = clean["characteristics"]
            # MongoDB returns lists, dataclass expects tuples
            for k in ("source_types", "key_entities", "key_concepts", "domain_tags", "geographic_scope"):
                if k in chars and isinstance(chars[k], list):
                    chars[k] = tuple(chars[k])
            clean["characteristics"] = TopicCharacteristics(**chars)
        # Convert MongoDB lists to tuples for tuple fields
        for k in ("child_topic_ids", "evidence_pack_ids", "source_ids"):
            if k in clean and isinstance(clean[k], list):
                clean[k] = tuple(clean[k])
        return cls(**clean)


@dataclass(frozen=True)
class TopicTree:
    """Hierarchical topic tree."""
    root_topic_id: str
    topics: dict[str, TopicNode] = field(default_factory=dict)
    depth: int = 0
    total_topics: int = 0
