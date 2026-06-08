"""Evidence models — chunks, packs, claims, citations."""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum
from typing import Any


class SourceAuthority(str, Enum):
    """Source authority tiers for ranking."""
    TIER_1_INSTITUTIONAL = "tier_1_institutional"
    TIER_2_HIGH_AUTHORITY = "tier_2_high_authority"
    TIER_3_THINK_TANK = "tier_3_think_tank"
    TIER_4_BLOG = "tier_4_blog"
    TIER_5_SOCIAL = "tier_5_social"


AUTHORITY_WEIGHTS: dict[SourceAuthority, float] = {
    SourceAuthority.TIER_1_INSTITUTIONAL: 1.0,
    SourceAuthority.TIER_2_HIGH_AUTHORITY: 0.8,
    SourceAuthority.TIER_3_THINK_TANK: 0.6,
    SourceAuthority.TIER_4_BLOG: 0.4,
    SourceAuthority.TIER_5_SOCIAL: 0.1,
}


@dataclass
class SourceRecord:
    """A source document or reference."""
    url: str = ""
    title: str = ""
    publisher: str = ""
    author: str = ""
    source_id: str = ""
    published_at: datetime | None = None
    authority: SourceAuthority = SourceAuthority.TIER_3_THINK_TANK
    language: str = "en"
    content_hash: str = ""
    accessed_at: datetime = field(default_factory=datetime.utcnow)

    @property
    def weight(self) -> float:
        return AUTHORITY_WEIGHTS.get(self.authority, 0.4)

    @property
    def authority_weight(self) -> float:
        return self.weight


@dataclass
class ArtifactRecord:
    """A stored artifact (file, image, document)."""
    artifact_id: str
    source_id: str
    storage_path: str
    mime_type: str = ""
    size_bytes: int = 0
    checksum_sha256: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class EvidenceChunk:
    """A single piece of evidence with provenance."""
    chunk_id: str
    topic_id: str = ""
    content: str = ""
    source: SourceRecord = field(default_factory=SourceRecord)
    source_id: str = ""
    chunk_index: int = 0
    relevance_score: float = 0.5
    embedding_vector: tuple[float, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)
    extracted_at: datetime = field(default_factory=datetime.utcnow)
    created_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        # Convert enum to value
        if isinstance(d.get("source", {}).get("authority"), SourceAuthority):
            d["source"]["authority"] = d["source"]["authority"].value
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> EvidenceChunk:
        clean = {k: v for k, v in data.items() if k != "_id" and k in cls.__dataclass_fields__}
        if "source" in clean and isinstance(clean["source"], dict):
            auth = clean["source"].get("authority")
            if isinstance(auth, str):
                try:
                    clean["source"]["authority"] = SourceAuthority(auth)
                except ValueError:
                    clean["source"]["authority"] = SourceAuthority.TIER_3_THINK_TANK
            clean["source"] = SourceRecord(**clean["source"])
        return cls(**clean)


@dataclass
class CitationSpan:
    """A citation reference linking a claim to evidence."""
    span_id: str
    claim_text: str = ""
    evidence_chunk_id: str = ""
    source_id: str = ""
    confidence: float = 0.0
    start_offset: int = 0
    end_offset: int = 0


@dataclass
class EvidenceClaim:
    """A factual claim extracted from evidence."""
    claim_id: str
    text: str = ""
    topic_id: str = ""
    source_id: str = ""
    source_chunk_id: str = ""
    evidence_chunk_ids: tuple[str, ...] = ()
    confidence: float = 0.0
    is_verified: bool = False
    contradiction_flag: bool = False
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class EvidencePack:
    """Assembled evidence package for a topic/query (v2 pattern).
    
    Contains all evidence, claims, citations, and sources
    needed to ground a response in verified evidence.
    """
    pack_id: str
    topic_id: str
    query: str = ""
    chunks: list[EvidenceChunk] = field(default_factory=list)
    claims: list[EvidenceClaim] = field(default_factory=list)
    citations: list[CitationSpan] = field(default_factory=list)
    sources: list[SourceRecord] = field(default_factory=list)
    provenance_claims: list[Any] = field(default_factory=list)
    summary_content: str = ""
    has_summary_content: bool = False
    quality_score: float = 0.0
    metadata: dict[str, Any] = field(default_factory=dict)
    assembled_at: datetime = field(default_factory=datetime.utcnow)
    created_at: datetime = field(default_factory=datetime.utcnow)

    @property
    def source_count(self) -> int:
        return len(self.sources)

    @property
    def is_sufficient_for_fast_fallback(self) -> bool:
        """V1's killer pattern: sufficiency test for preemptive fast path."""
        return (
            len(self.sources) >= 3
            and len(self.provenance_claims) >= 1
            and self.has_summary_content
        )

    @property
    def max_authority_weight(self) -> float:
        if not self.sources:
            return 0.0
        return max(s.authority_weight for s in self.sources)

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> EvidencePack:
        clean = {k: v for k, v in data.items() if k != "_id" and k in cls.__dataclass_fields__}
        return cls(**clean)
