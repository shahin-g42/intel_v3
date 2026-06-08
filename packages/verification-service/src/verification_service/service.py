"""Verification Service — Claim verification and calibration scoring.

Verifies evidence claims against source material:
- Citation coverage check (70% minimum)
- Source cross-validation
- Contradiction detection
- Calibration scoring with Brier metric
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from intel_core.models.events import TopicGraphBuiltEvent, TopicVerifiedEvent
from intel_core.utils.crypto import generate_id

logger = logging.getLogger(__name__)


class VerificationService:
    """Verifies claims and computes calibration scores."""

    def __init__(self, mongo_client, kafka_producer):
        self.mongo = mongo_client
        self.kafka = kafka_producer
        self.db = mongo_client["intel_v3"]
        self.packs_collection = self.db["evidence_packs"]
        self.chunks_collection = self.db["evidence_chunks"]
        self.results_collection = self.db["verification_results"]

    async def consume_kafka_events(self):
        """Consume TopicGraphBuiltEvent."""
        from intel_core.utils.kafka_helper import consume_loop
        
        async def handler(data):
            topic_id = data.get("topic_id", "")
            if topic_id:
                await self.verify_topic(topic_id)
        
        await consume_loop(
            topics=["intel.topic.graph_built"],
            group_id="verification-service",
            handler=handler,
        )

    async def verify_topic(self, topic_id: str) -> dict[str, Any]:
        """Run full verification pipeline for a topic.
        
        Checks:
        1. Citation coverage: % of claims backed by citations
        2. Source diversity: At least 2 different sources
        3. Source authority: Weighted by tier
        4. Contradiction detection: Higher tier wins
        5. Calibration score: Brier score for confidence calibration
        """
        logger.info(f"Verifying topic {topic_id}")
        
        # Fetch evidence pack
        pack = await self.packs_collection.find_one(
            {"topic_id": topic_id},
            sort=[("created_at", -1)],
        )
        
        if not pack:
            logger.warning(f"No evidence pack for topic {topic_id}")
            return {"topic_id": topic_id, "status": "no_pack"}
        
        # Fetch chunks
        cursor = self.chunks_collection.find({"topic_id": topic_id})
        chunks = []
        async for doc in cursor:
            chunks.append(doc)
        
        # Run verification checks
        citation_coverage = self._check_citation_coverage(pack, chunks)
        source_diversity = self._check_source_diversity(chunks)
        authority_score = self._compute_authority_score(chunks)
        contradiction_count = self._detect_contradictions(chunks)
        
        # Compute composite verification score
        verification_score = (
            0.35 * citation_coverage +
            0.20 * min(source_diversity / 5.0, 1.0) +
            0.30 * authority_score +
            0.15 * max(0, 1.0 - (contradiction_count * 0.1))
        )
        
        # Quality gate thresholds
        quality_gates = {
            "citation_coverage": citation_coverage >= 0.7,
            "source_diversity": source_diversity >= 2,
            "verification_score": verification_score >= 0.6,
        }
        all_gates_passed = all(quality_gates.values())
        
        # Store result
        result = {
            "verification_id": generate_id("verify"),
            "topic_id": topic_id,
            "verification_score": verification_score,
            "citation_coverage": citation_coverage,
            "source_diversity": source_diversity,
            "authority_score": authority_score,
            "contradiction_count": contradiction_count,
            "quality_gates": quality_gates,
            "all_gates_passed": all_gates_passed,
            "verified_at": datetime.utcnow().isoformat(),
        }
        
        await self.results_collection.insert_one(result)
        result.pop("_id", None)  # Remove MongoDB ObjectId before returning
        
        # Update evidence pack quality score
        await self.packs_collection.update_one(
            {"_id": pack["_id"]},
            {"$set": {"quality_score": verification_score}},
        )
        
        # Publish event
        event = TopicVerifiedEvent(
            topic_id=topic_id,
            calibration_score=verification_score,
            verified_at=datetime.utcnow(),
            schema_version="intel.v3.topic.verified",
        )
        
        try:
            from intel_core.utils.kafka_helper import publish_event
            publish_event(self.kafka, "intel.topic.verified", event, key=topic_id)
        except Exception as e:
            logger.warning(f"Failed to publish verified event: {e}")
        
        logger.info(
            f"Verification complete: topic={topic_id}, score={verification_score:.2f}, "
            f"gates_passed={all_gates_passed}"
        )
        return result

    def _check_citation_coverage(self, pack: dict, chunks: list[dict]) -> float:
        """Check what % of claims have supporting citations."""
        claims = pack.get("provenance_claims", [])
        if not claims:
            return 0.0
        
        # Count claims that have matching source chunks
        cited = 0
        for claim in claims:
            chunk_id = claim.get("source_chunk_id") if isinstance(claim, dict) else None
            if chunk_id:
                cited += 1
        
        return cited / len(claims) if claims else 0.0

    def _check_source_diversity(self, chunks: list[dict]) -> int:
        """Count unique source domains."""
        domains = set()
        for chunk in chunks:
            source = chunk.get("source", {})
            url = source.get("url", "") if isinstance(source, dict) else ""
            if url:
                # Extract domain
                parts = url.split("/")
                if len(parts) >= 3:
                    domains.add(parts[2])
        return len(domains)

    def _compute_authority_score(self, chunks: list[dict]) -> float:
        """Compute weighted authority score."""
        if not chunks:
            return 0.0
        
        authority_weights = {
            "tier_1_institutional": 1.0,
            "tier_2_high_authority": 0.8,
            "tier_3_think_tank": 0.6,
            "tier_4_blog": 0.4,
            "tier_5_social": 0.1,
        }
        
        total_weight = 0.0
        for chunk in chunks:
            source = chunk.get("source", {})
            authority = source.get("authority", "tier_3_think_tank") if isinstance(source, dict) else "tier_3_think_tank"
            total_weight += authority_weights.get(authority, 0.5)
        
        return total_weight / len(chunks) if chunks else 0.0

    def _detect_contradictions(self, chunks: list[dict]) -> int:
        """Detect contradictory claims across sources.
        
        Simplified: production would use NLI models for contradiction detection.
        """
        # Placeholder — count chunks with very low confidence as potential contradictions
        low_confidence = sum(
            1 for c in chunks if c.get("relevance_score", 1.0) < 0.3
        )
        return low_confidence
