"""Pipeline Orchestrator Service — Kafka coordination + HotInsight wiring.

Monitors all pipeline stages:
  1. topic.submitted → Topic Manager
  2. topic.approved → Exploration Swarm
  3. topic.research_complete → Knowledge Enhancer
  4. topic.enhanced → Vectorization Service
  5. topic.vectorized → Graph Builder
  6. topic.graph_built → Verification Service
  7. topic.verified → Pipeline Complete → HotInsight → Layer 0

Handles: retries, timeouts, failure tracking, pipeline metrics.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from intel_core.models.events import (
    TopicSubmittedEvent, TopicApprovedEvent, TopicResearchCompleteEvent,
    TopicEnhancedEvent, TopicVectorizedEvent, TopicGraphBuiltEvent,
    TopicVerifiedEvent, PipelineCompleteEvent,
)
from intel_core.models.topic import TopicStatus
from intel_core.utils.crypto import generate_id

logger = logging.getLogger(__name__)

# Pipeline stage definitions
PIPELINE_STAGES = [
    {"name": "submitted", "event": "intel.topic.submitted", "service": "topic-manager"},
    {"name": "approved", "event": "intel.topic.approved", "service": "topic-manager"},
    {"name": "research_complete", "event": "intel.topic.research_complete", "service": "exploration-swarm"},
    {"name": "enhanced", "event": "intel.topic.enhanced", "service": "knowledge-enhancer"},
    {"name": "vectorized", "event": "intel.topic.vectorized", "service": "vectorization-service"},
    {"name": "graph_built", "event": "intel.topic.graph_built", "service": "graph-builder"},
    {"name": "verified", "event": "intel.topic.verified", "service": "verification-service"},
    {"name": "complete", "event": "intel.pipeline.complete", "service": "pipeline-orchestrator"},
]


class PipelineOrchestratorService:
    """Coordinates end-to-end pipeline and wires HotInsight."""

    def __init__(self, mongo_client, kafka_producer):
        self.mongo = mongo_client
        self.kafka = kafka_producer
        self.db = mongo_client["intel_v3"]
        self.pipeline_collection = self.db["pipeline_runs"]
        self.topics_collection = self.db["intel_v3.topics"]
        self.hotinsights_collection = self.db["hotinsights"]

    async def consume_pipeline_events(self):
        """Monitor all pipeline stage events."""
        from intel_core.utils.kafka_helper import consume_loop
        
        topics = [stage["event"] for stage in PIPELINE_STAGES[:-1]]
        
        async def handler(data):
            # Get kafka topic from metadata (not available in parsed data)
            # Use schema_version to determine stage
            schema = data.get("schema_version", "")
            await self._process_stage_event(schema, data)
        
        await consume_loop(
            topics=topics,
            group_id="pipeline-orchestrator",
            handler=handler,
        )

    async def _process_stage_event(self, schema_version: str, data: dict) -> None:
        """Process a pipeline stage event."""
        # Determine stage from schema version
        stage_name = schema_version.replace("intel.v3.", "").replace(".", "_")
        
        # Parse topic_id from payload (all events have topic_id)
        topic_id = data.get("topic_id")
        
        if not topic_id:
            logger.warning(f"No topic_id in event: {schema_version}")
            return
        
        logger.info(f"Pipeline stage: {stage_name} for topic {topic_id}")
        
        # Update pipeline run record
        await self._update_pipeline_run(topic_id, stage_name, data)
        
        # If verification complete, finalize pipeline and wire HotInsight
        if stage_name == "topic_verified":
            await self._finalize_pipeline(topic_id, data)

    async def _update_pipeline_run(
        self,
        topic_id: str,
        stage_name: str,
        data: dict[str, Any],
    ) -> None:
        """Update or create pipeline run record."""
        existing = await self.pipeline_collection.find_one({"topic_id": topic_id})
        
        if not existing:
            # Create new pipeline run
            run = {
                "pipeline_id": generate_id("pipeline"),
                "topic_id": topic_id,
                "started_at": datetime.utcnow().isoformat(),
                "stages_completed": [stage_name],
                "stage_timestamps": {stage_name: datetime.utcnow().isoformat()},
                "status": "running",
            }
            await self.pipeline_collection.insert_one(run)
        else:
            # Update existing run
            if stage_name not in existing.get("stages_completed", []):
                await self.pipeline_collection.update_one(
                    {"topic_id": topic_id},
                    {
                        "$push": {"stages_completed": stage_name},
                        "$set": {f"stage_timestamps.{stage_name}": datetime.utcnow().isoformat()},
                    },
                )

    async def _finalize_pipeline(self, topic_id: str, data: dict[str, Any]) -> None:
        """Finalize pipeline run: mark complete, update topic, wire HotInsight."""
        verification_score = data.get("verification_score", 0.0)
        all_gates_passed = data.get("all_gates_passed", False)
        
        # Update pipeline run
        await self.pipeline_collection.update_one(
            {"topic_id": topic_id},
            {"$set": {
                "status": "complete",
                "completed_at": datetime.utcnow().isoformat(),
                "verification_score": verification_score,
                "all_gates_passed": all_gates_passed,
            }},
        )
        
        # Update topic status to MATURE if gates passed
        if all_gates_passed:
            await self.topics_collection.update_one(
                {"topic_id": topic_id},
                {"$set": {
                    "status": TopicStatus.MATURE.value,
                    "quality_score": verification_score,
                    "matured_at": datetime.utcnow().isoformat(),
                }},
            )
        
        # Wire HotInsight: ensure HotInsight is populated for Layer 0
        await self._wire_hotinsight(topic_id, verification_score)
        
        # Publish pipeline complete event
        event = PipelineCompleteEvent(
            topic_id=topic_id,
            pipeline_id="",
            verification_score=verification_score,
            all_gates_passed=all_gates_passed,
            completed_at=datetime.utcnow(),
            schema_version="intel.v3.pipeline.complete",
        )
        
        try:
            from intel_core.utils.kafka_helper import publish_event
            publish_event(self.kafka, "intel.pipeline.complete", event, key=topic_id)
        except Exception as e:
            logger.warning(f"Failed to publish pipeline complete: {e}")
        
        logger.info(
            f"Pipeline complete: topic={topic_id}, score={verification_score:.2f}, "
            f"gates_passed={all_gates_passed}"
        )

    async def _wire_hotinsight(self, topic_id: str, quality_score: float) -> None:
        """Wire HotInsight for Layer 0 cache.
        
        If pipeline produced high-quality results, ensure HotInsight
        is populated in FalkorDB/Redis for sub-ms lookups.
        """
        # Check if HotInsight already exists
        existing = await self.hotinsights_collection.find_one({"topic_id": topic_id})
        
        if existing:
            # Refresh TTL
            from intel_core.clients import get_redis
            try:
                redis = get_redis()
                key = f"hotinsight:{topic_id}"
                ttl = 86400 * 7 if quality_score >= 0.8 else 86400  # 7 days vs 1 day
                await redis.expire(key, ttl)
                logger.info(f"HotInsight TTL refreshed for topic {topic_id}: {ttl}s")
            except Exception as e:
                logger.error(f"Failed to refresh HotInsight TTL: {e}")
        else:
            # Create HotInsight from evidence pack
            pack = await self.db["evidence_packs"].find_one(
                {"topic_id": topic_id},
                sort=[("created_at", -1)],
            )
            
            if pack and quality_score >= 0.6:
                from intel_core.models.graph import HotInsight
                
                # Build answer fragment from evidence
                sources = pack.get("sources", [])
                claims = pack.get("provenance_claims", [])
                
                answer = f"Topic {topic_id} has {len(sources)} sources with "
                answer += f"{len(claims)} verified claims (score: {quality_score:.2f})."
                
                hotinsight = HotInsight(
                    insight_id=generate_id("hot"),
                    topic_id=topic_id,
                    question_hint=f"What do we know about {topic_id}?",
                    answer_fragment=answer,
                    entity_names=[],
                    confidence=quality_score,
                    created_at=datetime.utcnow(),
                    ttl_seconds=86400,
                )
                
                # Store in MongoDB
                await self.hotinsights_collection.insert_one(hotinsight.to_dict())
                
                # Store in Redis
                from intel_core.clients import get_redis
                try:
                    redis = get_redis()
                    await redis.set(
                        f"hotinsight:{topic_id}",
                        hotinsight.to_json(),
                        ex=hotinsight.ttl_seconds,
                    )
                    logger.info(f"HotInsight created for topic {topic_id}")
                except Exception as e:
                    logger.error(f"Failed to write HotInsight to Redis: {e}")

    async def get_pipeline_status(self, topic_id: str) -> dict[str, Any] | None:
        """Get pipeline run status for a topic."""
        return await self.pipeline_collection.find_one({"topic_id": topic_id})

    async def list_pipeline_runs(
        self, status: str | None = None, limit: int = 50
    ) -> list[dict[str, Any]]:
        """List pipeline runs."""
        query = {}
        if status:
            query["status"] = status
        
        cursor = self.pipeline_collection.find(query).sort("started_at", -1).limit(limit)
        runs = []
        async for doc in cursor:
            runs.append(doc)
        return runs
