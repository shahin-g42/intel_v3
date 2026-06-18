"""Vectorization Service — Embed evidence into Qdrant with multi-signal retrieval.

Implements:
- Text embedding via Qwen3-Embedding-8B
- Qdrant vector upsert with metadata payloads
- Multi-signal retrieval: semantic (50%) + BM25 (25%) + entity (25%)
"""

from __future__ import annotations

import asyncio
import logging
import re
from datetime import datetime
from typing import Any

from intel_core.models.evidence import EvidenceChunk
from intel_core.models.events import TopicEnhancedEvent, TopicVectorizedEvent
from intel_core.settings import get_settings
from intel_core.utils.crypto import generate_id
from intel_core.utils.llm import embed_texts, embed_texts_async, get_embedding_dimensions

logger = logging.getLogger(__name__)
settings = get_settings()

COLLECTION_NAME = settings.qdrant_collection_name  # "evidence_vectors"
VECTOR_DIM = get_embedding_dimensions()  # Qwen3-Embedding-8B = 4096


class VectorizationService:
    """Embeds evidence into Qdrant with multi-signal retrieval."""

    def __init__(self, mongo_client, kafka_producer, qdrant_client):
        self.mongo = mongo_client
        self.kafka = kafka_producer
        self.qdrant = qdrant_client
        self.db = mongo_client["intel_v3"]
        self.chunks_collection = self.db["evidence_chunks"]
        self.packs_collection = self.db["evidence_packs"]

    async def consume_kafka_events(self):
        """Consume TopicEnhancedEvent."""
        from intel_core.utils.kafka_helper import consume_loop
        
        async def handler(data):
            topic_id = data.get("topic_id", "")
            if topic_id:
                await self.vectorize_topic(topic_id)
        
        await consume_loop(
            topics=["intel.topic.enhanced"],
            group_id="vectorization-service",
            handler=handler,
        )

    async def vectorize_topic(self, topic_id: str) -> dict[str, Any]:
        """Embed all evidence chunks for a topic into Qdrant."""
        logger.info(f"Vectorizing topic {topic_id}")
        
        # Fetch chunks
        cursor = self.chunks_collection.find({"topic_id": topic_id})
        chunks = []
        async for doc in cursor:
            chunks.append(EvidenceChunk.from_dict(doc))
        
        if not chunks:
            logger.warning(f"No chunks to vectorize for topic {topic_id}")
            return {"topic_id": topic_id, "status": "no_chunks"}
        
        # Ensure collection exists
        await self._ensure_collection()
        
        # Generate embeddings
        embeddings = await self._generate_embeddings(chunks)
        
        # Upsert into Qdrant
        vectors_upserted = await self._upsert_vectors(chunks, embeddings)
        
        # Publish event
        event = TopicVectorizedEvent(
            topic_id=topic_id,
            vectors_upserted=vectors_upserted,
            vectorized_at=datetime.utcnow(),
            schema_version="intel.v3.topic.vectorized",
        )
        
        try:
            from intel_core.utils.kafka_helper import publish_event
            publish_event(self.kafka, "intel.topic.vectorized", event, key=topic_id)
        except Exception as e:
            logger.warning(f"Failed to publish vectorized event: {e}")
        
        logger.info(f"Vectorization complete: topic={topic_id}, vectors={vectors_upserted}")
        return {"topic_id": topic_id, "vectors_upserted": vectors_upserted}

    async def search_multi_signal(
        self,
        query: str,
        topic_id: str | None = None,
        top_k: int = 10,
    ) -> list[dict[str, Any]]:
        """Multi-signal retrieval: semantic (50%) + BM25 (25%) + entity (25%)."""
        # Parallel retrieval
        semantic_results, bm25_results, entity_results = await asyncio.gather(
            self._search_semantic(query, topic_id, top_k),
            self._search_bm25(query, topic_id, top_k),
            self._search_entity(query, topic_id, top_k),
            return_exceptions=True,
        )
        
        # Fuse results with weighted scoring
        fused = self._fuse_results(
            semantic=semantic_results if not isinstance(semantic_results, Exception) else [],
            bm25=bm25_results if not isinstance(bm25_results, Exception) else [],
            entity=entity_results if not isinstance(entity_results, Exception) else [],
            weights={"semantic": 0.5, "bm25": 0.25, "entity": 0.25},
        )
        
        return fused[:top_k]

    async def _ensure_collection(self):
        """Ensure Qdrant collection exists."""
        try:
            collections = self.qdrant.get_collections()
            names = [c.name for c in collections.collections]
            if COLLECTION_NAME not in names:
                from qdrant_client.models import Distance, VectorParams
                self.qdrant.create_collection(
                    collection_name=COLLECTION_NAME,
                    vectors_config=VectorParams(size=VECTOR_DIM, distance=Distance.COSINE),
                )
                logger.info(f"Created Qdrant collection: {COLLECTION_NAME}")
        except Exception as e:
            logger.error(f"Failed to ensure collection: {e}")

    async def _generate_embeddings(self, chunks: list[EvidenceChunk]) -> list[list[float]]:
        """Generate real embeddings via embed.audarai.com (Qwen3-Embedding-8B).
        
        Falls back to deterministic pseudo-embeddings if the embedding service is unavailable.
        """
        import numpy as np
        
        texts = [c.content for c in chunks if c.content]
        if not texts:
            return []
        
        try:
            embeddings = await embed_texts_async(texts)
            logger.info(f"Generated {len(embeddings)} real embeddings via embed.audarai.com")
            return embeddings
        except Exception as e:
            logger.error(f"Embedding API failed, using deterministic fallback: {e}")
            dim = get_embedding_dimensions()
            fallback = []
            for text in texts:
                seed = hash(text) % (2**32)
                rng = np.random.RandomState(seed)
                vec = rng.randn(dim).tolist()
                fallback.append(vec)
            return fallback

    async def _upsert_vectors(
        self,
        chunks: list[EvidenceChunk],
        embeddings: list[list[float]],
    ) -> int:
        """Upsert vectors into Qdrant with metadata payloads."""
        from qdrant_client.models import PointStruct
        
        import hashlib
        points = []
        for chunk, embedding in zip(chunks, embeddings):
            # Use positive uint64 ID from hashlib (Qdrant requires non-negative IDs)
            point_id = int(hashlib.md5(chunk.chunk_id.encode()).hexdigest()[:16], 16)
            point = PointStruct(
                id=point_id,
                vector=embedding,
                payload={
                    "chunk_id": chunk.chunk_id,
                    "topic_id": chunk.topic_id,
                    "source_url": chunk.source.url,
                    "source_title": chunk.source.title,
                    "authority": chunk.source.authority.value,
                    "relevance": chunk.relevance_score,
                    "content_preview": chunk.content[:500] if chunk.content else "",
                },
            )
            points.append(point)
        
        try:
            self.qdrant.upsert(
                collection_name=COLLECTION_NAME,
                points=points,
            )
            return len(points)
        except Exception as e:
            logger.error(f"Failed to upsert vectors: {e}")
            return 0

    async def _search_semantic(
        self, query: str, topic_id: str | None, top_k: int
    ) -> list[dict[str, Any]]:
        """Semantic similarity search via Qdrant."""
        # Generate real query embedding via embed.audarai.com
        try:
            query_vecs = embed_texts([query])
            query_vec = query_vecs[0]
        except Exception as e:
            logger.error(f"Query embedding failed: {e}")
            return []
        
        filter_obj = None
        if topic_id:
            from qdrant_client.models import Filter, FieldCondition, MatchValue
            filter_obj = Filter(
                must=[FieldCondition(key="topic_id", match=MatchValue(value=topic_id))]
            )
        
        try:
            results = self.qdrant.query_points(
                collection_name=COLLECTION_NAME,
                query=query_vec,
                limit=top_k,
                query_filter=filter_obj,
            )
            return [
                {"chunk_id": r.payload.get("chunk_id"), "score": r.score, "payload": r.payload}
                for r in results.points
            ]
        except Exception as e:
            logger.error(f"Semantic search failed: {e}")
            return []

    async def _search_bm25(
        self, query: str, topic_id: str | None, top_k: int
    ) -> list[dict[str, Any]]:
        """BM25 keyword search via MongoDB text search."""
        query_filter = {"$text": {"$search": query}}
        if topic_id:
            query_filter["topic_id"] = topic_id
        
        try:
            cursor = (
                self.chunks_collection.find(query_filter, {"score": {"$meta": "textScore"}})
                .sort([("score", {"$meta": "textScore"})])
                .limit(top_k)
            )
            results = []
            async for doc in cursor:
                results.append({
                    "chunk_id": doc.get("chunk_id"),
                    "score": doc.get("score", 0.0),
                    "payload": doc,
                })
            return results
        except Exception as e:
            logger.debug(f"BM25 search failed (may need text index): {e}")
            return []

    async def _search_entity(
        self, query: str, topic_id: str | None, top_k: int
    ) -> list[dict[str, Any]]:
        """Entity matching via MongoDB entity field search."""
        # Simplified: match entities in chunk metadata
        # In production: use NER + entity linking
        query_filter = {}
        if topic_id:
            query_filter["topic_id"] = topic_id
        
        # Search for query terms in content
        query_filter["content"] = {"$regex": re.escape(query), "$options": "i"}
        
        try:
            cursor = self.chunks_collection.find(query_filter).limit(top_k)
            results = []
            async for doc in cursor:
                results.append({
                    "chunk_id": doc.get("chunk_id"),
                    "score": 0.8,
                    "payload": doc,
                })
            return results
        except Exception as e:
            logger.debug(f"Entity search failed: {e}")
            return []

    def _fuse_results(
        self,
        semantic: list[dict],
        bm25: list[dict],
        entity: list[dict],
        weights: dict[str, float],
    ) -> list[dict[str, Any]]:
        """Fuse multi-signal results with weighted scoring."""
        scores = {}
        payload_map = {}
        
        for result_list, signal_name, weight in [
            (semantic, "semantic", weights["semantic"]),
            (bm25, "bm25", weights["bm25"]),
            (entity, "entity", weights["entity"]),
        ]:
            for r in result_list:
                chunk_id = r.get("chunk_id")
                if not chunk_id:
                    continue
                if chunk_id not in scores:
                    scores[chunk_id] = 0.0
                    payload_map[chunk_id] = r.get("payload", {})
                scores[chunk_id] += r.get("score", 0.0) * weight
        
        # Sort by fused score
        sorted_ids = sorted(scores.keys(), key=lambda cid: scores[cid], reverse=True)
        
        return [
            {"chunk_id": cid, "fused_score": scores[cid], "payload": payload_map[cid]}
            for cid in sorted_ids
        ]
