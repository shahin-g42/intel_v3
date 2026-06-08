"""Graph Builder Service — Dual-graph write strategy.

Implements:
- HugeGraph: Canonical KG via Gremlin (durable, versioned, schema: graph-fabric-v2)
- FalkorDB: Hot projection via Cypher (HotInsight records, TTL, in-memory)
- Parallel writes for performance
- ProjectionEvent for FalkorDB hot insight
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime
from typing import Any

from intel_core.models.graph import GraphEntity, GraphRelationship, HotInsight, ProjectionEvent
from intel_core.models.events import TopicVectorizedEvent, TopicGraphBuiltEvent
from intel_core.settings import get_settings
from intel_core.utils.crypto import generate_id

logger = logging.getLogger(__name__)
settings = get_settings()

HUGEGRAPH_GRAPH_NAME = "intel_v3"
FALKORDB_GRAPH_NAME = "intel_hot"


class GraphBuilderService:
    """Dual-graph write: HugeGraph canonical + FalkorDB hot projection."""

    def __init__(self, mongo_client, kafka_producer, hugegraph_client):
        self.mongo = mongo_client
        self.kafka = kafka_producer
        self.hugegraph = hugegraph_client
        self.db = mongo_client["intel_v3"]
        self.chunks_collection = self.db["evidence_chunks"]
        self.entities_collection = self.db["graph_entities"]
        self.relationships_collection = self.db["graph_relationships"]
        self.hotinsights_collection = self.db["hotinsights"]

    async def consume_kafka_events(self):
        """Consume TopicVectorizedEvent."""
        from intel_core.utils.kafka_helper import consume_loop
        
        async def handler(data):
            topic_id = data.get("topic_id", "")
            if topic_id:
                await self.build_graph(topic_id)
        
        await consume_loop(
            topics=["intel.topic.vectorized"],
            group_id="graph-builder",
            handler=handler,
        )

    async def build_graph(self, topic_id: str) -> dict[str, Any]:
        """Build dual-graph for a topic.
        
        1. Extract entities from evidence chunks
        2. Write to HugeGraph (canonical, durable)
        3. Project HotInsight to FalkorDB (hot, fast)
        """
        logger.info(f"Building graph for topic {topic_id}")
        
        # Fetch evidence chunks
        cursor = self.chunks_collection.find({"topic_id": topic_id})
        chunks = []
        async for doc in cursor:
            chunks.append(doc)
        
        if not chunks:
            logger.warning(f"No chunks for graph building: topic {topic_id}")
            return {"topic_id": topic_id, "status": "no_chunks"}
        
        # Extract entities (simplified — production would use NER)
        entities = self._extract_entities(topic_id, chunks)
        relationships = self._extract_relationships(entities)
        
        # Write to both graphs in parallel
        hugegraph_count, falkordb_count = await asyncio.gather(
            self._write_hugegraph(entities, relationships),
            self._write_falkordb_hotinsight(topic_id, entities, chunks),
            return_exceptions=True,
        )
        
        hg_count = hugegraph_count if not isinstance(hugegraph_count, Exception) else 0
        fd_count = falkordb_count if not isinstance(falkordb_count, Exception) else 0
        
        # Store entities in MongoDB for reference
        if entities:
            entity_docs = [e.to_dict() for e in entities]
            await self.entities_collection.insert_many(entity_docs)
        
        if relationships:
            rel_docs = [r.to_dict() for r in relationships]
            await self.relationships_collection.insert_many(rel_docs)
        
        # Publish event
        event = TopicGraphBuiltEvent(
            topic_id=topic_id,
            hugegraph_entities=hg_count,
            falkordb_projections=fd_count,
            built_at=datetime.utcnow(),
            schema_version="intel.v3.topic.graph_built",
        )
        
        try:
            from intel_core.utils.kafka_helper import publish_event
            publish_event(self.kafka, "intel.topic.graph_built", event, key=topic_id)
        except Exception as e:
            logger.warning(f"Failed to publish graph built event: {e}")
        
        logger.info(
            f"Graph built: topic={topic_id}, hugegraph={hg_count}, falkordb={fd_count}"
        )
        return {
            "topic_id": topic_id,
            "hugegraph_entities": hg_count,
            "falkordb_hotinsights": fd_count,
        }

    def _extract_entities(self, topic_id: str, chunks: list[dict]) -> list[GraphEntity]:
        """Extract entities from evidence chunks.
        
        Production: use NER + entity linking to HugeGraph schema.
        Simplified: extract key terms from chunk content.
        """
        entities = []
        seen = set()
        
        for chunk in chunks:
            content = chunk.get("content", "")
            if not content:
                continue
            
            # Simple entity extraction (first 5 capitalized words as entities)
            words = content.split()
            for word in words[:100]:  # Scan first 100 words
                if word[0:1].isupper() and len(word) > 2 and word not in seen:
                    seen.add(word)
                    entity = GraphEntity(
                        entity_id=generate_id("ent"),
                        topic_id=topic_id,
                        name=word.strip(".,;:!?"),
                        kind="Concept",
                        description="",
                        properties={"source": "auto_extracted"},
                        created_at=datetime.utcnow(),
                    )
                    entities.append(entity)
                    
                    if len(entities) >= 20:  # Limit per topic
                        break
            
            if len(entities) >= 20:
                break
        
        return entities

    def _extract_relationships(self, entities: list[GraphEntity]) -> list[GraphRelationship]:
        """Extract relationships between entities.
        
        Production: use relation extraction models.
        Simplified: create RELATED_TO between consecutive entities.
        """
        relationships = []
        
        for i in range(len(entities) - 1):
            rel = GraphRelationship(
                relationship_id=generate_id("rel"),
                source_entity_id=entities[i].entity_id,
                target_entity_id=entities[i + 1].entity_id,
                relationship_type="RELATED_TO",
                properties={},
                created_at=datetime.utcnow(),
            )
            relationships.append(rel)
        
        return relationships

    async def _write_hugegraph(
        self,
        entities: list[GraphEntity],
        relationships: list[GraphRelationship],
    ) -> int:
        """Write entities and relationships to HugeGraph via REST API."""
        count = 0
        
        try:
            # Write vertices
            for entity in entities:
                vertex_data = {
                    "label": entity.kind,
                    "properties": {
                        "name": entity.name,
                        "entity_id": entity.entity_id,
                        "topic_id": entity.topic_id,
                        "description": entity.description,
                        "created_at": entity.created_at.isoformat(),
                    },
                }
                try:
                    await self.hugegraph.create_vertex(
                        graph=HUGEGRAPH_GRAPH_NAME,
                        vertex=vertex_data,
                    )
                    count += 1
                except Exception as e:
                    logger.debug(f"HugeGraph vertex write failed: {e}")
            
            # Write edges
            for rel in relationships:
                edge_data = {
                    "label": rel.relationship_type,
                    "outV": rel.source_entity_id,
                    "inV": rel.target_entity_id,
                    "properties": rel.properties,
                }
                try:
                    await self.hugegraph.create_edge(
                        graph=HUGEGRAPH_GRAPH_NAME,
                        edge=edge_data,
                    )
                    count += 1
                except Exception as e:
                    logger.debug(f"HugeGraph edge write failed: {e}")
        
        except Exception as e:
            logger.error(f"HugeGraph write failed: {e}")
        
        return count

    async def _write_falkordb_hotinsight(
        self,
        topic_id: str,
        entities: list[GraphEntity],
        chunks: list[dict],
    ) -> int:
        """Write HotInsight records to FalkorDB via Cypher.
        
        HotInsight = pre-computed answer fragments for Layer 0 speed.
        """
        from intel_core.clients import get_redis
        
        try:
            redis = get_redis()
            
            # Create HotInsight for the topic
            # Summarize evidence into answer fragment
            summary = ""
            for chunk in chunks[:5]:
                content = chunk.get("content", "")
                if content:
                    summary += content[:200] + " "
            
            hotinsight = HotInsight(
                insight_id=generate_id("hot"),
                topic_id=topic_id,
                question_hint=f"What is {topic_id} about?",
                answer_fragment=summary[:500],
                entity_names=[e.name for e in entities[:10]],
                confidence=0.8,
                created_at=datetime.utcnow(),
                ttl_seconds=86400,  # 24 hours
            )
            
            # Store in Redis (FalkorDB hot cache)
            key = f"hotinsight:{topic_id}"
            await redis.set(
                key,
                hotinsight.to_json(),
                ex=hotinsight.ttl_seconds,
            )
            
            # Also store in MongoDB for reference
            await self.hotinsights_collection.insert_one(hotinsight.to_dict())
            
            # Publish projection event
            projection = ProjectionEvent(
                projection_id=generate_id("proj"),
                topic_id=topic_id,
                insight_id=hotinsight.insight_id,
                projected_at=datetime.utcnow(),
                schema_version="intel.v3.graph.projection",
            )
            
            try:
                from intel_core.utils.kafka_helper import publish_event
                publish_event(self.kafka, "intel.graph.projection", projection, key=topic_id)
            except Exception as e:
                logger.debug(f"Projection event publish failed: {e}")
            
            return 1  # One HotInsight per topic
            
        except Exception as e:
            logger.error(f"FalkorDB HotInsight write failed: {e}")
            return 0
