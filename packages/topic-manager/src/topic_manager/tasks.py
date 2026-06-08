"""Topic Manager — Celery tasks for background operations."""

from __future__ import annotations

import logging
from datetime import datetime

from celery import shared_task
from intel_core.clients import get_mongodb, get_kafka_producer
from intel_core.models.events import TopicStaleEvent

logger = logging.getLogger(__name__)


@shared_task(name="topic_manager.tasks.check_topic_staleness")
def check_topic_staleness(topic_id: str, max_age_days: int = 30):
    """Check if a topic's knowledge is stale and needs refresh.
    
    Runs periodically to ensure topic knowledge stays fresh.
    """
    import asyncio
    
    async def _check():
        mongo = await get_mongodb()
        db = mongo["intel_v3"]
        topics = db["topics"]
        
        topic_doc = await topics.find_one({"topic_id": topic_id})
        if not topic_doc:
            logger.warning(f"Topic {topic_id} not found for staleness check")
            return
        
        last_updated = topic_doc.get("updated_at")
        if not last_updated:
            return
        
        age_days = (datetime.utcnow() - last_updated).days
        
        if age_days > max_age_days:
            logger.info(f"Topic {topic_id} is stale ({age_days} days old), triggering refresh")
            
            # Update status to STALE
            await topics.update_one(
                {"topic_id": topic_id},
                {"$set": {"status": "stale", "stale_detected_at": datetime.utcnow()}},
            )
            
            # Publish event
            kafka = await get_kafka_producer()
            event = TopicStaleEvent(
                topic_id=topic_id,
                age_days=age_days,
                detected_at=datetime.utcnow(),
                schema_version="intel.v3.topic.stale",
            )
            from intel_core.utils.kafka_helper import publish_event
            publish_event(kafka, "intel.topic.stale", event, key=topic_id)
    
    asyncio.run(_check())


@shared_task(name="topic_manager.tasks.refresh_topic_quality")
def refresh_topic_quality(topic_id: str):
    """Recalculate topic quality score based on current evidence.
    
    Aggregates quality metrics from evidence packs, graph coverage,
    and verification results.
    """
    import asyncio
    
    async def _refresh():
        mongo = await get_mongodb()
        db = mongo["intel_v3"]
        topics = db["topics"]
        
        topic_doc = await topics.find_one({"topic_id": topic_id})
        if not topic_doc:
            logger.warning(f"Topic {topic_id} not found for quality refresh")
            return
        
        # Aggregate quality from related collections
        evidence = db["evidence_packs"]
        verification = db["verification_results"]
        
        # Get latest evidence pack
        latest_evidence = await evidence.find_one(
            {"topic_id": topic_id},
            sort=[("created_at", -1)],
        )
        
        # Get latest verification result
        latest_verification = await verification.find_one(
            {"topic_id": topic_id},
            sort=[("verified_at", -1)],
        )
        
        # Compute composite quality score
        evidence_score = 0.0
        if latest_evidence:
            evidence_score = latest_evidence.get("quality_score", 0.0)
        
        verification_score = 0.0
        if latest_verification:
            verification_score = latest_verification.get("verification_score", 0.0)
        
        # Weighted average: 60% evidence, 40% verification
        composite_score = (0.6 * evidence_score) + (0.4 * verification_score)
        
        # Update topic
        await topics.update_one(
            {"topic_id": topic_id},
            {"$set": {
                "quality_score": composite_score,
                "quality_refreshed_at": datetime.utcnow(),
                "evidence_score": evidence_score,
                "verification_score": verification_score,
            }},
        )
        
        logger.info(f"Topic {topic_id} quality refreshed: {composite_score:.2f}")
    
    asyncio.run(_refresh())


@shared_task(name="topic_manager.tasks.cleanup_orphaned_topics")
def cleanup_orphaned_topics():
    """Remove topics in PENDING status older than 7 days without approval."""
    import asyncio
    
    async def _cleanup():
        mongo = await get_mongodb()
        db = mongo["intel_v3"]
        topics = db["topics"]
        
        cutoff = datetime.utcnow() - timedelta(days=7)
        
        result = await topics.delete_many({
            "status": "pending",
            "created_at": {"$lt": cutoff},
        })
        
        if result.deleted_count > 0:
            logger.info(f"Cleaned up {result.deleted_count} orphaned topics")
    
    asyncio.run(_cleanup())


from datetime import timedelta
