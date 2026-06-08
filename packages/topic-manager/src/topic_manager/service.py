"""Topic Manager Service — Core business logic for topic lifecycle."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from intel_core.models.topic import TopicNode, TopicSubmission, TopicStatus, TopicCharacteristics
from intel_core.models.events import TopicSubmittedEvent, TopicApprovedEvent, TopicMaturedEvent
from intel_core.models.identity import PrincipalContext
from intel_core.utils.crypto import generate_id

logger = logging.getLogger(__name__)


class TopicManagerService:
    """Manages topic lifecycle: submit → approve → explore → mature."""

    def __init__(self, mongo_client, kafka_producer):
        self.mongo = mongo_client
        self.kafka = kafka_producer
        self.db = mongo_client["intel_v3"]
        self.topics_collection = self.db["intel_v3.topics"]
        self.submissions_collection = self.db["topic_submissions"]

    async def submit_topic(
        self,
        submission: TopicSubmission,
        principal: PrincipalContext,
    ) -> TopicNode:
        """Submit a new topic for approval.
        
        Creates a topic in PENDING status and publishes TopicSubmittedEvent.
        """
        topic_id = generate_id("topic")
        
        # Create topic node
        topic = TopicNode(
            topic_id=topic_id,
            name=submission.name,
            description=submission.description,
            domain=submission.domain,
            status=TopicStatus.PENDING,
            created_by=principal.principal_id,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
            characteristics=TopicCharacteristics(
                complexity=submission.complexity,
                freshness_required=submission.freshness_required,
                source_types=submission.source_types,
            ),
            parent_id=submission.parent_id,
            tags=submission.tags,
            metadata={
                "submission_id": submission.submission_id,
                "tenant_id": principal.tenant_id,
            },
        )
        
        # Store in MongoDB
        await self.topics_collection.insert_one(topic.to_dict())
        
        # Publish event
        event = TopicSubmittedEvent(
            topic_id=topic_id,
            principal_id=principal.principal_id,
            tenant_id=principal.tenant_id,
            title=submission.name,
            description=submission.description,
            submitted_at=topic.created_at,
            schema_version="intel.v3.topic.submitted",
        )
        await self._publish_event("intel.topic.submitted", event)
        
        logger.info(f"Topic submitted: {topic_id} by {principal.principal_id}")
        return topic

    async def approve_topic(
        self,
        topic_id: str,
        principal: PrincipalContext,
        exploration_config: dict[str, Any] | None = None,
    ) -> TopicNode:
        """Approve a topic and trigger exploration.
        
        Transitions topic from PENDING → APPROVED and publishes TopicApprovedEvent.
        """
        # Fetch topic
        topic_doc = await self.topics_collection.find_one({"topic_id": topic_id})
        if not topic_doc:
            raise ValueError(f"Topic {topic_id} not found")
        
        if topic_doc["status"] != TopicStatus.PENDING.value:
            raise ValueError(f"Topic {topic_id} is not in PENDING status")
        
        # Update status
        updated_at = datetime.utcnow()
        await self.topics_collection.update_one(
            {"topic_id": topic_id},
            {
                "$set": {
                    "status": TopicStatus.APPROVED.value,
                    "updated_at": updated_at,
                    "approved_by": principal.principal_id,
                    "approved_at": updated_at,
                    "exploration_config": exploration_config or {},
                }
            },
        )
        
        # Fetch updated topic
        topic_doc = await self.topics_collection.find_one({"topic_id": topic_id})
        topic = TopicNode.from_dict(topic_doc)
        
        # Publish event
        event = TopicApprovedEvent(
            topic_id=topic_id,
            approved_by=principal.principal_id,
            approved_at=updated_at,
            exploration_config=exploration_config or {},
            schema_version="intel.v3.topic.approved",
        )
        await self._publish_event("intel.topic.approved", event)
        
        logger.info(f"Topic approved: {topic_id} by {principal.principal_id}")
        return topic

    async def mark_exploring(self, topic_id: str) -> TopicNode:
        """Mark topic as actively being explored.
        
        Transitions topic from APPROVED → EXPLORING.
        """
        return await self._transition_status(
            topic_id,
            TopicStatus.APPROVED,
            TopicStatus.EXPLORING,
        )

    async def mark_mature(self, topic_id: str, quality_score: float) -> TopicNode:
        """Mark topic as mature (research complete, knowledge sufficient).
        
        Transitions topic from EXPLORING → MATURE and publishes TopicMaturedEvent.
        """
        topic = await self._transition_status(
            topic_id,
            TopicStatus.EXPLORING,
            TopicStatus.MATURE,
            extra_updates={"quality_score": quality_score, "matured_at": datetime.utcnow()},
        )
        
        # Publish event
        event = TopicMaturedEvent(
            topic_id=topic_id,
            quality_score=quality_score,
            matured_at=datetime.utcnow(),
            schema_version="intel.v3.topic.matured",
        )
        await self._publish_event("intel.topic.matured", event)
        
        logger.info(f"Topic matured: {topic_id} with score {quality_score:.2f}")
        return topic

    async def get_topic(self, topic_id: str) -> TopicNode | None:
        """Fetch a topic by ID."""
        topic_doc = await self.topics_collection.find_one({"topic_id": topic_id})
        if not topic_doc:
            return None
        return TopicNode.from_dict(topic_doc)

    async def list_topics(
        self,
        status: TopicStatus | None = None,
        domain: str | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[TopicNode]:
        """List topics with optional filters."""
        query = {}
        if status:
            query["status"] = status.value
        if domain:
            query["domain"] = domain
        
        cursor = (
            self.topics_collection.find(query)
            .sort("created_at", -1)
            .skip(offset)
            .limit(limit)
        )
        
        topics = []
        async for doc in cursor:
            topics.append(TopicNode.from_dict(doc))
        return topics

    async def _transition_status(
        self,
        topic_id: str,
        from_status: TopicStatus,
        to_status: TopicStatus,
        extra_updates: dict[str, Any] | None = None,
    ) -> TopicNode:
        """Generic status transition helper."""
        topic_doc = await self.topics_collection.find_one({"topic_id": topic_id})
        if not topic_doc:
            raise ValueError(f"Topic {topic_id} not found")
        
        if topic_doc["status"] != from_status.value:
            raise ValueError(
                f"Topic {topic_id} is in {topic_doc['status']} status, expected {from_status.value}"
            )
        
        updates = {
            "status": to_status.value,
            "updated_at": datetime.utcnow(),
        }
        if extra_updates:
            updates.update(extra_updates)
        
        await self.topics_collection.update_one(
            {"topic_id": topic_id},
            {"$set": updates},
        )
        
        topic_doc = await self.topics_collection.find_one({"topic_id": topic_id})
        return TopicNode.from_dict(topic_doc)

    async def _publish_event(self, topic_name: str, event: Any) -> None:
        """Publish event to Kafka."""
        try:
            payload = event.to_json().encode("utf-8")
            self.kafka.produce(
                topic_name,
                value=payload,
                key=event.topic_id.encode("utf-8"),
            )
            self.kafka.flush(timeout=5)
            logger.debug(f"Published event to {topic_name}: {event.schema_version}")
        except Exception as e:
            logger.warning(f"Failed to publish event to {topic_name}: {e}")
            # Non-fatal: event publishing failure shouldn't block topic creation
