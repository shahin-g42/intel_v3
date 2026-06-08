"""Graph models — entities, relationships, projections, hot insights."""

from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum
from typing import Any


class GraphEntityType(str, Enum):
    """Types of graph entities."""
    PERSON = "person"
    ORGANIZATION = "organization"
    TOPIC = "topic"
    EVENT = "event"
    CONCEPT = "concept"
    LOCATION = "location"
    TECHNOLOGY = "technology"
    DOCUMENT = "document"


class GraphStore(str, Enum):
    """Target graph stores."""
    HUGEGRAPH = "hugegraph"
    FALKORDB = "falkordb"
    QDRANT = "qdrant"
    MONGODB_CONTROL = "mongodb_control"


@dataclass
class GraphEntity:
    """An entity in the knowledge graph."""
    entity_id: str
    name: str
    kind: str = "Concept"  # String for flexibility (was GraphEntityType enum)
    description: str = ""
    domain: str = ""
    properties: dict[str, Any] = field(default_factory=dict)
    source_ids: tuple[str, ...] = ()
    topic_id: str = ""
    topic_ids: tuple[str, ...] = ()
    confidence: float = 1.0
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> GraphEntity:
        clean = {k: v for k, v in data.items() if k != "_id" and k in cls.__dataclass_fields__}
        return cls(**clean)


@dataclass
class GraphRelationship:
    """A relationship between two graph entities."""
    relationship_id: str
    source_entity_id: str
    target_entity_id: str
    relationship_type: str
    weight: float = 1.0
    properties: dict[str, Any] = field(default_factory=dict)
    source_ids: tuple[str, ...] = ()
    created_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> GraphRelationship:
        clean = {k: v for k, v in data.items() if k != "_id" and k in cls.__dataclass_fields__}
        return cls(**clean)


@dataclass
class ProjectionEvent:
    """Event recording a hot projection to FalkorDB (v2 pattern)."""
    projection_id: str
    topic_id: str = ""
    entity_id: str = ""
    insight_id: str = ""
    source_store: str = "hugegraph"
    target_store: str = "falkordb"
    projection_type: str = "hot_insight"
    payload: dict[str, Any] = field(default_factory=dict)
    ttl_seconds: int = 3600
    projected_at: datetime = field(default_factory=datetime.utcnow)
    schema_version: str = "intel.v3.graph.projection"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def to_json(self) -> str:
        d = asdict(self)
        # Convert datetime to ISO format for JSON serialization
        for key, val in d.items():
            if isinstance(val, datetime):
                d[key] = val.isoformat()
        return json.dumps(d)


@dataclass
class HotInsight:
    """Pre-computed fast-answer record in FalkorDB (v2 pattern).
    
    Stored in FalkorDB for sub-ms Cypher lookups.
    Populated on pipeline completion, TTL-based expiry.
    Layer 0 of the 4-layer speed architecture.
    """
    insight_id: str
    topic_id: str
    question_hint: str = ""
    query_hash: str = ""
    answer_fragment: str = ""
    answer_text: str = ""
    answer_summary: str = ""
    entity_names: list[str] = field(default_factory=list)
    evidence_pack_id: str = ""
    source_count: int = 0
    confidence: float = 0.0
    ttl_seconds: int = 3600
    created_at: datetime = field(default_factory=datetime.utcnow)
    expires_at: datetime | None = None

    @property
    def is_expired(self) -> bool:
        if self.expires_at is None:
            return False
        return datetime.utcnow() > self.expires_at

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def to_json(self) -> str:
        d = asdict(self)
        for key, val in d.items():
            if isinstance(val, datetime):
                d[key] = val.isoformat()
        return json.dumps(d)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> HotInsight:
        clean = {k: v for k, v in data.items() if k != "_id" and k in cls.__dataclass_fields__}
        return cls(**clean)


@dataclass(frozen=True)
class GraphSchemaDelta:
    """Schema change to apply to the canonical graph."""
    delta_id: str
    domain_pack_id: str
    operations: tuple[str, ...] = ()
    applied: bool = False
    applied_at: datetime | None = None
