"""Knowledge Enhancer Service — Debate, compute, news enrichment."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime
from typing import Any

from intel_core.models.evidence import EvidenceChunk, EvidencePack, EvidenceClaim
from intel_core.models.events import TopicResearchCompleteEvent, TopicEnhancedEvent
from intel_core.utils.crypto import generate_id

logger = logging.getLogger(__name__)


class KnowledgeEnhancerService:
    """Enriches evidence through debate, compute, and news."""

    def __init__(self, mongo_client, kafka_producer):
        self.mongo = mongo_client
        self.kafka = kafka_producer
        self.db = mongo_client["intel_v3"]
        self.chunks_collection = self.db["evidence_chunks"]
        self.packs_collection = self.db["evidence_packs"]

    async def consume_kafka_events(self):
        """Consume TopicResearchCompleteEvent."""
        from intel_core.utils.kafka_helper import consume_loop
        
        async def handler(data):
            topic_id = data.get("topic_id", "")
            if topic_id:
                await self.enhance_topic(topic_id)
        
        await consume_loop(
            topics=["intel.topic.research_complete"],
            group_id="knowledge-enhancer",
            handler=handler,
        )

    async def enhance_topic(self, topic_id: str) -> dict[str, Any]:
        """Run full enhancement pipeline for a topic.
        
        1. Assemble evidence pack from chunks
        2. Run multi-agent debate for claim validation
        3. Compute enrichment (statistics, aggregations)
        4. News enrichment (latest developments)
        """
        logger.info(f"Starting enhancement for topic {topic_id}")
        
        # Fetch evidence chunks
        chunks = await self._fetch_chunks(topic_id)
        if not chunks:
            logger.warning(f"No evidence chunks for topic {topic_id}")
            return {"topic_id": topic_id, "status": "no_chunks"}
        
        # Run parallel enrichment
        debate_results, compute_results, news_results = await asyncio.gather(
            self._run_debate(chunks),
            self._run_compute(chunks),
            self._run_news_enrichment(topic_id),
            return_exceptions=True,
        )
        
        # Assemble evidence pack
        pack = await self._assemble_evidence_pack(
            topic_id, chunks, debate_results, compute_results, news_results
        )
        
        # Store evidence pack
        await self.packs_collection.insert_one(pack.to_dict())
        
        # Publish event
        event = TopicEnhancedEvent(
            topic_id=topic_id,
            debate_score=len(pack.provenance_claims) * 0.1,
            enhanced_at=datetime.utcnow(),
            schema_version="intel.v3.topic.enhanced",
        )
        
        try:
            from intel_core.utils.kafka_helper import publish_event
            publish_event(self.kafka, "intel.topic.enhanced", event, key=topic_id)
        except Exception as e:
            logger.warning(f"Failed to publish enhanced event: {e}")
        
        logger.info(f"Enhancement complete: topic={topic_id}, claims={len(pack.provenance_claims)}")
        return {"topic_id": topic_id, "pack_id": pack.pack_id, "claims": len(pack.provenance_claims)}

    async def _fetch_chunks(self, topic_id: str) -> list[EvidenceChunk]:
        """Fetch all evidence chunks for a topic."""
        cursor = self.chunks_collection.find({"topic_id": topic_id})
        chunks = []
        async for doc in cursor:
            chunks.append(EvidenceChunk.from_dict(doc))
        return chunks

    async def _run_debate(self, chunks: list[EvidenceChunk]) -> dict[str, Any]:
        """Multi-agent debate for claim validation.
        
        Agents argue for/against claims to identify consensus vs contested.
        """
        # Extract claims from chunks
        claims = []
        for chunk in chunks:
            # Simple claim extraction (would use LLM in production)
            if chunk.content:
                claim = EvidenceClaim(
                    claim_id=generate_id("claim"),
                    text=chunk.content[:200],  # Truncate for now
                    source_chunk_id=chunk.chunk_id,
                    confidence=chunk.relevance_score,
                    created_at=datetime.utcnow(),
                )
                claims.append(claim)
        
        # Debate simulation (simplified)
        # In production: use Agno agents with pro/contra roles
        validated_claims = []
        contested_claims = []
        
        for claim in claims:
            if claim.confidence >= 0.7:
                validated_claims.append(claim)
            else:
                contested_claims.append(claim)
        
        return {
            "validated": validated_claims,
            "contested": contested_claims,
            "total": len(claims),
        }

    async def _run_compute(self, chunks: list[EvidenceChunk]) -> dict[str, Any]:
        """Compute enrichment: statistics, aggregations, metrics."""
        if not chunks:
            return {"count": 0}
        
        # Source diversity
        unique_sources = len(set(c.source.url for c in chunks))
        
        # Authority distribution
        authority_counts = {}
        for chunk in chunks:
            auth = chunk.source.authority.value
            authority_counts[auth] = authority_counts.get(auth, 0) + 1
        
        # Average relevance
        avg_relevance = sum(c.relevance_score for c in chunks) / len(chunks)
        
        return {
            "count": len(chunks),
            "unique_sources": unique_sources,
            "authority_distribution": authority_counts,
            "average_relevance": avg_relevance,
        }

    async def _run_news_enrichment(self, topic_id: str) -> dict[str, Any]:
        """Fetch latest news developments for the topic."""
        # Placeholder: would integrate with news APIs, RSS feeds
        logger.info(f"News enrichment not yet implemented for topic {topic_id}")
        return {"news_items": []}

    async def _assemble_evidence_pack(
        self,
        topic_id: str,
        chunks: list[EvidenceChunk],
        debate_results: dict[str, Any] | Exception,
        compute_results: dict[str, Any] | Exception,
        news_results: dict[str, Any] | Exception,
    ) -> EvidencePack:
        """Assemble enriched evidence pack."""
        # Extract validated claims
        claims = []
        if isinstance(debate_results, dict):
            claims = debate_results.get("validated", [])
        
        # Compute metadata
        metadata = {}
        if isinstance(compute_results, dict):
            metadata["compute"] = compute_results
        
        if isinstance(news_results, dict):
            metadata["news"] = news_results
        
        pack = EvidencePack(
            pack_id=generate_id("pack"),
            topic_id=topic_id,
            sources=[c.source for c in chunks[:50]],  # Top 50 sources
            provenance_claims=claims,
            has_summary_content=len(chunks) > 0,
            quality_score=0.0,  # Computed later by verification
            created_at=datetime.utcnow(),
            metadata=metadata,
        )
        
        return pack
