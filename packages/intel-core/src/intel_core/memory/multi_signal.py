"""MultiSignalRetrieval — Semantic + BM25 + Entity matching (Mem0 2026).

Fused scoring across three retrieval signals for optimal accuracy.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import structlog

logger = structlog.get_logger()


@dataclass
class RetrievalResult:
    """A retrieval result with fused score."""
    item_id: str
    content: str
    fused_score: float
    semantic_score: float = 0.0
    bm25_score: float = 0.0
    entity_score: float = 0.0
    source_store: str = ""


class MultiSignalRetrieval:
    """Multi-signal retrieval with fused scoring.

    Combines three retrieval signals:
    - Semantic similarity (embedding cosine distance)
    - BM25 keyword matching (text relevance)
    - Entity matching (named entity overlap)

    Weights are configurable (default: 50% semantic, 25% BM25, 25% entity).
    """

    def __init__(
        self,
        semantic_weight: float = 0.5,
        bm25_weight: float = 0.25,
        entity_weight: float = 0.25,
        threshold: float = 0.6,
    ) -> None:
        self.semantic_weight = semantic_weight
        self.bm25_weight = bm25_weight
        self.entity_weight = entity_weight
        self.threshold = threshold

    def fuse_scores(
        self, semantic: float, bm25: float, entity: float
    ) -> float:
        """Compute fused score from three signals."""
        return (
            self.semantic_weight * semantic
            + self.bm25_weight * bm25
            + self.entity_weight * entity
        )

    async def search(
        self,
        query: str,
        query_embedding: list[float],
        entities: list[str] | None = None,
        top_k: int = 10,
    ) -> list[RetrievalResult]:
        """Search across all signals and fuse results.

        Args:
            query: Text query.
            query_embedding: Pre-computed embedding.
            entities: Extracted named entities.
            top_k: Number of results.

        Returns:
            Fused retrieval results above threshold.
        """
        # Semantic search via Qdrant
        semantic_results = await self._semantic_search(query_embedding, top_k * 2)

        # BM25 search (simplified — production uses Elasticsearch/Tantivy)
        bm25_results = await self._bm25_search(query, top_k * 2)

        # Entity matching
        entity_results = await self._entity_search(entities or [], top_k * 2)

        # Fuse all results
        all_results: dict[str, RetrievalResult] = {}
        for r in semantic_results:
            all_results[r.item_id] = RetrievalResult(
                item_id=r.item_id, content=r.content,
                semantic_score=r.semantic_score, fused_score=0,
            )
        for r in bm25_results:
            if r.item_id in all_results:
                all_results[r.item_id].bm25_score = r.bm25_score
            else:
                all_results[r.item_id] = RetrievalResult(
                    item_id=r.item_id, content=r.content,
                    bm25_score=r.bm25_score, fused_score=0,
                )
        for r in entity_results:
            if r.item_id in all_results:
                all_results[r.item_id].entity_score = r.entity_score
            else:
                all_results[r.item_id] = RetrievalResult(
                    item_id=r.item_id, content=r.content,
                    entity_score=r.entity_score, fused_score=0,
                )

        # Compute fused scores and filter
        for item in all_results.values():
            item.fused_score = self.fuse_scores(
                item.semantic_score, item.bm25_score, item.entity_score
            )

        results = sorted(all_results.values(), key=lambda r: r.fused_score, reverse=True)
        return [r for r in results if r.fused_score >= self.threshold][:top_k]

    async def _semantic_search(self, embedding: list[float], limit: int) -> list[RetrievalResult]:
        """Semantic similarity search via Qdrant."""
        try:
            from intel_core.clients import get_qdrant_client
            from intel_core.settings import settings
            client = get_qdrant_client()
            hits = client.search(
                collection_name=settings.qdrant_collection_name,
                query_vector=embedding,
                limit=limit,
            )
            return [
                RetrievalResult(
                    item_id=str(h.id), content=str(h.payload.get("content", "")),
                    semantic_score=h.score,
                )
                for h in hits
            ]
        except Exception as e:
            logger.warning("semantic_search.failed", error=str(e))
            return []

    async def _bm25_search(self, query: str, limit: int) -> list[RetrievalResult]:
        """BM25 keyword search (placeholder — needs Elasticsearch/Tantivy)."""
        # TODO: Implement with proper BM25 backend
        return []

    async def _entity_search(self, entities: list[str], limit: int) -> list[RetrievalResult]:
        """Entity-based search against graph entities."""
        # TODO: Implement entity matching against HugeGraph/FalkorDB
        return []
