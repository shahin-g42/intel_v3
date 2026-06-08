"""Global Intelligence Service — Cross-topic insights, experience bank, memory distillation.

Provides:
- Cross-topic correlation analysis
- Experience bank: distilled lessons from past research
- Memory distillation: compress topic memories into essential knowledge
- Proactive briefings: identify patterns across topics
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from intel_core.utils.crypto import generate_id

logger = logging.getLogger(__name__)


class GlobalIntelligenceService:
    """Cross-topic intelligence and experience distillation."""

    def __init__(self, mongo_client, kafka_producer):
        self.mongo = mongo_client
        self.kafka = kafka_producer
        self.db = mongo_client["intel_v3"]
        self.insights_collection = self.db["cross_topic_insights"]
        self.experience_bank = self.db["experience_bank"]
        self.briefings_collection = self.db["proactive_briefings"]

    async def generate_cross_topic_insights(self) -> dict[str, Any]:
        """Analyze correlations across topics.
        
        Finds:
        - Shared entities across topics
        - Contradictory claims across topics
        - Emerging patterns
        """
        logger.info("Generating cross-topic insights")
        
        topics = self.db["topics"]
        entities = self.db["graph_entities"]
        
        # Find entities appearing in multiple topics
        pipeline = [
            {"$group": {"_id": "$name", "topics": {"$addToSet": "$topic_id"}, "count": {"$sum": 1}}},
            {"$match": {"count": {"$gte": 2}}},
            {"$sort": {"count": -1}},
            {"$limit": 50},
        ]
        
        cursor = entities.aggregate(pipeline)
        
        cross_topic_entities = []
        async for doc in cursor:
            cross_topic_entities.append({
                "entity_name": doc["_id"],
                "topic_count": doc["count"],
                "topic_ids": doc["topics"],
            })
        
        # Store insights
        insight = {
            "insight_id": generate_id("xti"),
            "type": "cross_topic_entities",
            "entities": cross_topic_entities[:20],
            "generated_at": datetime.utcnow().isoformat(),
        }
        
        await self.insights_collection.insert_one(insight)
        
        return {
            "cross_topic_entities": len(cross_topic_entities),
            "insight_id": insight["insight_id"],
        }

    async def distill_experience(self, topic_id: str) -> dict[str, Any]:
        """Distill topic research experience into reusable lessons.
        
        Extracts:
        - What worked well in research
        - Key sources that provided best evidence
        - Effective search strategies
        """
        logger.info(f"Distilling experience for topic {topic_id}")
        
        # Fetch topic data
        packs = self.db["evidence_packs"]
        pack = await packs.find_one(
            {"topic_id": topic_id},
            sort=[("created_at", -1)],
        )
        
        if not pack:
            return {"topic_id": topic_id, "status": "no_pack"}
        
        # Extract experience
        experience = {
            "experience_id": generate_id("exp"),
            "topic_id": topic_id,
            "domain": pack.get("domain", ""),
            "source_count": len(pack.get("sources", [])),
            "top_sources": [
                {"url": s.get("url", ""), "authority": s.get("authority", "")}
                for s in pack.get("sources", [])[:5]
            ],
            "quality_score": pack.get("quality_score", 0.0),
            "lessons": [
                f"Topic {topic_id} has {len(pack.get('sources', []))} sources with quality {pack.get('quality_score', 0):.2f}",
            ],
            "distilled_at": datetime.utcnow().isoformat(),
        }
        
        await self.experience_bank.insert_one(experience)
        
        return experience

    async def generate_briefing(self, principal_id: str) -> dict[str, Any]:
        """Generate proactive intelligence briefing.
        
        Identifies:
        - Important developments across topics
        - Emerging patterns requiring attention
        - Recommended actions
        """
        logger.info(f"Generating briefing for principal {principal_id}")
        
        # Get recent insights
        cursor = self.insights_collection.find().sort("generated_at", -1).limit(10)
        recent_insights = []
        async for doc in cursor:
            recent_insights.append(doc)
        
        # Get knowledge gaps
        gaps = self.db["knowledge_gaps"]
        cursor = gaps.find({"severity": {"$in": ["high", "critical"]}}).limit(5)
        urgent_gaps = []
        async for doc in cursor:
            urgent_gaps.append(doc)
        
        briefing = {
            "briefing_id": generate_id("brief"),
            "principal_id": principal_id,
            "sections": {
                "recent_insights": len(recent_insights),
                "urgent_gaps": len(urgent_gaps),
                "recommended_actions": [
                    "Review high-severity knowledge gaps",
                    "Explore cross-topic entity correlations",
                ],
            },
            "generated_at": datetime.utcnow().isoformat(),
        }
        
        await self.briefings_collection.insert_one(briefing)
        
        return briefing

    async def get_briefings(self, principal_id: str, limit: int = 10) -> list[dict]:
        """Get briefings for a principal."""
        cursor = self.briefings_collection.find(
            {"principal_id": principal_id}
        ).sort("generated_at", -1).limit(limit)
        briefings = []
        async for doc in cursor:
            briefings.append(doc)
        return briefings
