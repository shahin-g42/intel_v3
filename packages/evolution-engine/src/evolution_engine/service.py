"""Evolution Engine Service — Gap detection, signal tracking, hypothesis, narratives.

Continuously monitors the knowledge base:
- Detects knowledge gaps (topics with low coverage or contradictions)
- Tracks emerging signals (new entities, relationships, patterns)
- Generates hypotheses for further investigation
- Synthesizes cross-topic narratives
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from intel_core.utils.crypto import generate_id

logger = logging.getLogger(__name__)


class EvolutionEngineService:
    """Evolution engine: gap detection, signals, hypotheses, narratives."""

    def __init__(self, mongo_client, kafka_producer):
        self.mongo = mongo_client
        self.kafka = kafka_producer
        self.db = mongo_client["intel_v3"]
        self.gaps_collection = self.db["knowledge_gaps"]
        self.signals_collection = self.db["signals"]
        self.hypotheses_collection = self.db["hypotheses"]
        self.narratives_collection = self.db["narratives"]

    async def run_evolution_cycle(self) -> dict[str, Any]:
        """Run a full evolution cycle.
        
        1. Scan knowledge gaps
        2. Detect emerging signals
        3. Generate hypotheses
        4. Synthesize narratives
        """
        logger.info("Starting evolution cycle")
        
        gaps = await self._detect_gaps()
        signals = await self._detect_signals()
        hypotheses = await self._generate_hypotheses(gaps, signals)
        narratives = await self._synthesize_narratives(signals)
        
        result = {
            "cycle_id": generate_id("evo"),
            "gaps_detected": len(gaps),
            "signals_detected": len(signals),
            "hypotheses_generated": len(hypotheses),
            "narratives_synthesized": len(narratives),
            "completed_at": datetime.utcnow().isoformat(),
        }
        
        logger.info(
            f"Evolution cycle complete: gaps={len(gaps)}, signals={len(signals)}, "
            f"hypotheses={len(hypotheses)}, narratives={len(narratives)}"
        )
        return result

    async def _detect_gaps(self) -> list[dict[str, Any]]:
        """Detect knowledge gaps in the topic graph."""
        gaps = []
        
        # Find topics with low quality scores
        topics = self.db["topics"]
        cursor = topics.find({
            "status": "mature",
            "quality_score": {"$lt": 0.6},
        })
        
        async for topic in cursor:
            gap = {
                "gap_id": generate_id("gap"),
                "topic_id": topic["topic_id"],
                "gap_type": "low_quality",
                "severity": "medium",
                "quality_score": topic.get("quality_score", 0),
                "detected_at": datetime.utcnow().isoformat(),
            }
            gaps.append(gap)
        
        # Find topics with contradictions
        verification = self.db["verification_results"]
        cursor = verification.find({"contradiction_count": {"$gt": 3}})
        
        async for result in cursor:
            gap = {
                "gap_id": generate_id("gap"),
                "topic_id": result["topic_id"],
                "gap_type": "contradiction",
                "severity": "high",
                "contradiction_count": result.get("contradiction_count", 0),
                "detected_at": datetime.utcnow().isoformat(),
            }
            gaps.append(gap)
        
        # Store gaps
        if gaps:
            await self.gaps_collection.insert_many(gaps)
        
        return gaps

    async def _detect_signals(self) -> list[dict[str, Any]]:
        """Detect emerging signals from new evidence and graph changes."""
        signals = []
        
        # Find recently added high-authority evidence
        chunks = self.db["evidence_chunks"]
        recent_cutoff = datetime.utcnow()
        
        cursor = chunks.find({
            "source.authority": "tier_1_institutional",
            "created_at": {"$gte": recent_cutoff.isoformat()},
        }).sort("created_at", -1).limit(20)
        
        async for chunk in cursor:
            signal = {
                "signal_id": generate_id("sig"),
                "signal_type": "new_authoritative_evidence",
                "topic_id": chunk.get("topic_id"),
                "source_url": chunk.get("source", {}).get("url", ""),
                "strength": chunk.get("relevance_score", 0.5),
                "detected_at": datetime.utcnow().isoformat(),
            }
            signals.append(signal)
        
        # Store signals
        if signals:
            await self.signals_collection.insert_many(signals)
        
        return signals

    async def _generate_hypotheses(
        self,
        gaps: list[dict],
        signals: list[dict],
    ) -> list[dict[str, Any]]:
        """Generate hypotheses for further investigation."""
        hypotheses = []
        
        for gap in gaps[:5]:  # Limit to top 5 gaps
            hypothesis = {
                "hypothesis_id": generate_id("hyp"),
                "gap_id": gap["gap_id"],
                "topic_id": gap.get("topic_id"),
                "statement": f"Further research on {gap.get('topic_id')} may resolve {gap['gap_type']}",
                "priority": gap.get("severity", "medium"),
                "status": "pending",
                "created_at": datetime.utcnow().isoformat(),
            }
            hypotheses.append(hypothesis)
        
        if hypotheses:
            await self.hypotheses_collection.insert_many(hypotheses)
        
        return hypotheses

    async def _synthesize_narratives(self, signals: list[dict]) -> list[dict[str, Any]]:
        """Synthesize cross-topic narratives from signals."""
        narratives = []
        
        # Group signals by topic
        topic_signals = {}
        for signal in signals:
            tid = signal.get("topic_id")
            if tid:
                topic_signals.setdefault(tid, []).append(signal)
        
        # Create narrative for topics with multiple signals
        for topic_id, topic_sigs in topic_signals.items():
            if len(topic_sigs) >= 2:
                narrative = {
                    "narrative_id": generate_id("nar"),
                    "topic_id": topic_id,
                    "signal_count": len(topic_sigs),
                    "summary": f"Topic {topic_id} shows {len(topic_sigs)} emerging signals",
                    "confidence": 0.7,
                    "created_at": datetime.utcnow().isoformat(),
                }
                narratives.append(narrative)
        
        if narratives:
            await self.narratives_collection.insert_many(narratives)
        
        return narratives

    async def get_gaps(self, severity: str | None = None, limit: int = 50) -> list[dict]:
        """Get knowledge gaps."""
        query = {}
        if severity:
            query["severity"] = severity
        cursor = self.gaps_collection.find(query).sort("detected_at", -1).limit(limit)
        gaps = []
        async for doc in cursor:
            gaps.append(doc)
        return gaps

    async def get_signals(self, topic_id: str | None = None, limit: int = 50) -> list[dict]:
        """Get signals."""
        query = {}
        if topic_id:
            query["topic_id"] = topic_id
        cursor = self.signals_collection.find(query).sort("detected_at", -1).limit(limit)
        signals = []
        async for doc in cursor:
            signals.append(doc)
        return signals
