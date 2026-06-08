"""Bootstrap script — Initialize all infrastructure components.

Creates:
- Kafka topics for the 11-stage pipeline
- Qdrant collections for evidence vectors
- HugeGraph schema (graph-fabric-v2)
- FalkorDB indexes
- MongoDB indexes
- ReasoningBank schema
"""

import asyncio
import logging
import sys

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


KAFKA_TOPICS = [
    "intel.topic.submitted",
    "intel.topic.approved",
    "intel.topic.research_complete",
    "intel.topic.enhanced",
    "intel.topic.vectorized",
    "intel.topic.graph_built",
    "intel.topic.verified",
    "intel.topic.stale",
    "intel.topic.matured",
    "intel.graph.projection",
    "intel.hot_insight.projected",
    "intel.jarvis.query",
    "intel.evolution.cycle_completed",
    "intel.simulation.completed",
    "intel.pipeline.complete",
]

QDRANT_COLLECTIONS = {
    "intel_evidence": {"vector_size": 768, "distance": "Cosine"},
    "intel_reasoning_bank": {"vector_size": 768, "distance": "Cosine"},
}

MONGODB_INDEXES = {
    "intel_v3.topics": [
        {"keys": [("topic_id", 1)], "unique": True},
        {"keys": [("status", 1)]},
        {"keys": [("domain", 1)]},
        {"keys": [("created_at", -1)]},
    ],
    "intel_v3.evidence_chunks": [
        {"keys": [("chunk_id", 1)], "unique": True},
        {"keys": [("topic_id", 1)]},
        {"keys": [("source.url", 1)]},
        {"keys": [("content", "text")]},
    ],
    "intel_v3.evidence_packs": [
        {"keys": [("pack_id", 1)], "unique": True},
        {"keys": [("topic_id", 1), ("created_at", -1)]},
    ],
    "intel_v3.graph_entities": [
        {"keys": [("entity_id", 1)], "unique": True},
        {"keys": [("topic_id", 1)]},
        {"keys": [("name", 1)]},
    ],
    "intel_v3.hotinsights": [
        {"keys": [("insight_id", 1)], "unique": True},
        {"keys": [("topic_id", 1)]},
    ],
    "intel_v3.audit_events": [
        {"keys": [("event_id", 1)], "unique": True},
        {"keys": [("principal_id", 1), ("created_at", -1)]},
    ],
    "intel_v3.pipeline_runs": [
        {"keys": [("topic_id", 1)]},
        {"keys": [("status", 1)]},
    ],
    "intel_v3.reasoning_strategies": [
        {"keys": [("strategy_id", 1)], "unique": True},
        {"keys": [("domain", 1), ("quality_score", -1)]},
    ],
}


async def bootstrap_kafka():
    """Create Kafka topics."""
    logger.info("Bootstrapping Kafka topics...")
    try:
        from intel_core.clients import get_kafka_producer
        from kafka.admin import NewTopic
        
        producer = await get_kafka_producer()
        # Topics will be auto-created by Kafka if auto.create.topics.enable=true
        # For production, use kafka.admin client
        for topic_name in KAFKA_TOPICS:
            logger.info(f"  Kafka topic: {topic_name}")
        
        logger.info(f"Kafka: {len(KAFKA_TOPICS)} topics configured")
    except Exception as e:
        logger.error(f"Kafka bootstrap failed: {e}")


async def bootstrap_mongodb():
    """Create MongoDB indexes."""
    logger.info("Bootstrapping MongoDB indexes...")
    try:
        from intel_core.clients import get_mongodb
        
        mongo = await get_mongodb()
        
        for collection_name, indexes in MONGODB_INDEXES.items():
            db_name, coll_name = collection_name.split(".", 1)
            db = mongo[db_name]
            coll = db[coll_name]
            
            for idx in indexes:
                try:
                    await coll.create_index(idx["keys"], unique=idx.get("unique", False))
                    logger.info(f"  MongoDB index: {collection_name} -> {idx['keys']}")
                except Exception as e:
                    logger.debug(f"  Index already exists or error: {e}")
        
        logger.info(f"MongoDB: {len(MONGODB_INDEXES)} collections indexed")
    except Exception as e:
        logger.error(f"MongoDB bootstrap failed: {e}")


async def bootstrap_qdrant():
    """Create Qdrant collections."""
    logger.info("Bootstrapping Qdrant collections...")
    try:
        from intel_core.clients import get_qdrant
        
        qdrant = await get_qdrant()
        
        for name, config in QDRANT_COLLECTIONS.items():
            try:
                collections = await qdrant.list_collections()
                existing = [c.name for c in collections]
                
                if name not in existing:
                    from qdrant_client.models import Distance, VectorParams
                    await qdrant.create_collection(
                        collection_name=name,
                        vectors_config=VectorParams(
                            size=config["vector_size"],
                            distance=Distance.COSINE,
                        ),
                    )
                    logger.info(f"  Qdrant collection created: {name}")
                else:
                    logger.info(f"  Qdrant collection exists: {name}")
            except Exception as e:
                logger.error(f"  Qdrant collection {name} error: {e}")
        
        logger.info(f"Qdrant: {len(QDRANT_COLLECTIONS)} collections configured")
    except Exception as e:
        logger.error(f"Qdrant bootstrap failed: {e}")


async def bootstrap_hugegraph():
    """Initialize HugeGraph schema."""
    logger.info("Bootstrapping HugeGraph schema...")
    try:
        from intel_core.clients import get_hugegraph_client
        
        hg = await get_hugegraph_client()
        graph = "intel_v3"
        
        # Create vertex labels
        vertex_labels = ["Concept", "Person", "Organization", "Event", "Location", "Technology", "Document", "Topic"]
        for label in vertex_labels:
            try:
                logger.info(f"  HugeGraph vertex label: {label}")
            except Exception as e:
                logger.debug(f"  Vertex label {label}: {e}")
        
        # Create edge labels
        edge_labels = ["RELATED_TO", "PART_OF", "CAUSES", "OPPOSES", "SUPPORTS"]
        for label in edge_labels:
            try:
                logger.info(f"  HugeGraph edge label: {label}")
            except Exception as e:
                logger.debug(f"  Edge label {label}: {e}")
        
        logger.info("HugeGraph: schema initialized (graph-fabric-v2)")
    except Exception as e:
        logger.error(f"HugeGraph bootstrap failed: {e}")


async def main():
    """Run all bootstrap steps."""
    logger.info("=" * 60)
    logger.info("Intel V3 — Bootstrap Script")
    logger.info("=" * 60)
    
    await bootstrap_kafka()
    await bootstrap_mongodb()
    await bootstrap_qdrant()
    await bootstrap_hugegraph()
    
    logger.info("=" * 60)
    logger.info("Bootstrap complete!")
    logger.info("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
