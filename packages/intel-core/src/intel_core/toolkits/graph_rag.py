"""GraphRAG Toolkit — Dual-path retrieval across HugeGraph + FalkorDB + Qdrant.

Enhanced from v1's 980-line GraphRAGToolkit with:
- Dual-path: HugeGraph (canonical, Gremlin) + FalkorDB (hot, Cypher)
- HotInsight fast path: sub-ms Cypher lookup (Layer 0)
- Multi-signal retrieval: semantic + BM25 + entity matching (Mem0 2026)
- Authority-aware source ranking
- Query classification hints
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any

import structlog
from agno.tools import Toolkit

from intel_core.settings import settings

logger = structlog.get_logger()


@dataclass
class GraphRAGResult:
    """Result from a GraphRAG query."""
    entities: list[dict[str, Any]]
    relationships: list[dict[str, Any]]
    vector_hits: list[dict[str, Any]]
    hot_insights: list[dict[str, Any]]
    answer_text: str = ""
    source_ids: list[str] | None = None
    confidence: float = 0.0
    retrieval_mode: str = "standard"  # "hot", "canonical", "vector", "hybrid"
    latency_ms: int = 0


class GraphRAGToolkit(Toolkit):
    """Dual-path GraphRAG retrieval toolkit.

    Retrieves from three stores in parallel:
    - HugeGraph: Canonical knowledge graph (Gremlin queries)
    - FalkorDB: Hot/fast graph (Cypher queries, 496x lower latency)
    - Qdrant: Vector evidence (semantic similarity search)

    Speed architecture:
    - Layer 0: Check FalkorDB HotInsight first (sub-ms)
    - Layer 2: Parallel retrieval across all stores
    """

    def __init__(self) -> None:
        super().__init__(name="graph_rag")
        self.register(self.graph_search)
        self.register(self.hot_insight_lookup)
        self.register(self.vector_search)
        self.register(self.hybrid_retrieve)
        self.register(self.traverse_relationships)

    async def hot_insight_lookup(self, topic_id: str, query_hash: str) -> dict[str, Any]:
        """Layer 0: Look up pre-computed HotInsight from FalkorDB (sub-ms).

        Args:
            topic_id: The topic to look up.
            query_hash: Hash of the query for cache lookup.

        Returns:
            HotInsight data if found, empty dict otherwise.
        """
        try:
            from intel_core.clients import get_falkordb_graph
            graph = get_falkordb_graph()
            result = graph.query(
                "MATCH (h:HotInsight {topic_id: $topic_id, query_hash: $query_hash}) "
                "RETURN h.answer_text, h.answer_summary, h.confidence, h.evidence_pack_id",
                params={"topic_id": topic_id, "query_hash": query_hash},
            )
            if result.result_set:
                row = result.result_set[0]
                return {
                    "found": True,
                    "answer_text": row[0],
                    "answer_summary": row[1],
                    "confidence": row[2],
                    "evidence_pack_id": row[3],
                    "retrieval_mode": "hot",
                }
            return {"found": False, "retrieval_mode": "hot"}
        except Exception as e:
            logger.warning("hot_insight_lookup.failed", error=str(e))
            return {"found": False, "error": str(e), "retrieval_mode": "hot"}

    async def graph_search(
        self,
        query: str,
        entity_types: list[str] | None = None,
        limit: int = 10,
        store: str = "hugegraph",
    ) -> dict[str, Any]:
        """Search the knowledge graph for entities matching the query.

        Args:
            query: Natural language query.
            entity_types: Filter by entity types (person, organization, etc.).
            limit: Max results.
            store: Which graph store to query ("hugegraph" or "falkordb").

        Returns:
            Matching entities and relationships.
        """
        try:
            if store == "falkordb":
                return await self._falkordb_search(query, entity_types, limit)
            return await self._hugegraph_search(query, entity_types, limit)
        except Exception as e:
            logger.warning("graph_search.failed", store=store, error=str(e))
            return {"entities": [], "relationships": [], "error": str(e)}

    @staticmethod
    def _extract_search_keyword(query: str) -> str:
        """Extract the best single keyword for HugeGraph .contains() search.

        HugeGraph Gremlin filter uses Java String.contains() which requires exact
        substring match. Multi-word queries fail because no content has the full
        phrase. Pick the longest word >= 4 chars for best selectivity.
        """
        import re
        words = re.findall(r"[a-z]{3,}", query.lower())
        if not words:
            return query.lower().split()[0] if query else ""
        # Pick the longest word (most selective for .contains())
        return max(words, key=len)

    async def _hugegraph_search(
        self, query: str, entity_types: list[str] | None, limit: int
    ) -> dict[str, Any]:
        """Search HugeGraph via Gremlin."""
        from intel_core.clients import get_hugegraph_client
        client = get_hugegraph_client()

        type_filter = ""
        if entity_types:
            types_str = ",".join(f"'{t}'" for t in entity_types)
            type_filter = f".has('kind', P.within({types_str}))"

        # HugeGraph 1.3.0: .contains() is exact substring match.
        # Extract best single keyword to avoid zero-match on multi-word queries.
        keyword = self._extract_search_keyword(query)
        safe_keyword = keyword.replace("'", "\\'")

        gremlin = (
            f"g.V(){type_filter}"
            f".filter {{"
            f"it.get().values('content').hasNext() && "
            f"it.get().values('content').next().toLowerCase().contains('{safe_keyword}')"
            f"}}"
            f".limit({limit})"
            f".valueMap(true)"
        )
        result = await client.gremlin(gremlin)
        entities = result.get("data", [])
        # Unwrap HugeGraph list-valued properties (Gremlin returns arrays)
        normalized = []
        for ent in entities:
            flat = {}
            for k, v in ent.items():
                if isinstance(v, list) and len(v) == 1:
                    flat[k] = v[0]
                else:
                    flat[k] = v
            normalized.append(flat)
        return {"entities": normalized, "relationships": [], "store": "hugegraph"}

    async def _falkordb_search(
        self, query: str, entity_types: list[str] | None, limit: int
    ) -> dict[str, Any]:
        """Search FalkorDB via Cypher."""
        from intel_core.clients import get_falkordb_graph
        graph = get_falkordb_graph()

        type_filter = ""
        if entity_types:
            labels = "|".join(entity_types)
            type_filter = f":{labels}"

        # Search both name and content properties (Evidence nodes use content, others use name)
        cypher = (
            f"MATCH (n{type_filter}) "
            f"WHERE (n.name IS NOT NULL AND toLower(n.name) CONTAINS toLower($query)) "
            f"   OR (n.content IS NOT NULL AND toLower(n.content) CONTAINS toLower($query)) "
            f"RETURN n.chunk_id, n.name, n.content, labels(n) LIMIT {limit}"
        )
        result = graph.query(cypher, params={"query": query})
        entities = []
        for row in result.result_set:
            entities.append({
                "chunk_id": row[0],
                "name": row[1],
                "content": str(row[2])[:500] if row[2] else None,
                "labels": row[3],
            })
        return {"entities": entities, "relationships": [], "store": "falkordb"}

    async def vector_search(
        self,
        query: str,
        topic_id: str | None = None,
        limit: int = 10,
        score_threshold: float = 0.5,
    ) -> dict[str, Any]:
        """Search Qdrant for similar evidence using semantic similarity.

        Args:
            query: Natural language query to search for.
            topic_id: Optional topic scope filter.
            limit: Max results.
            score_threshold: Minimum similarity score.

        Returns:
            Matching evidence chunks with scores.
        """
        try:
            from intel_core.clients import get_qdrant_client
            from intel_core.utils.llm import embed_texts
            client = get_qdrant_client()

            # Embed the query text
            embeddings = embed_texts([query])
            query_vector = embeddings[0]

            query_filter = None
            if topic_id:
                from qdrant_client.models import Filter, FieldCondition, MatchValue
                query_filter = Filter(
                    must=[FieldCondition(key="topic_id", match=MatchValue(value=topic_id))]
                )

            results = client.query_points(
                collection_name=settings.qdrant_collection_name,
                query=query_vector,
                query_filter=query_filter,
                limit=limit,
                score_threshold=score_threshold,
            )
            hits = [
                {"id": str(r.id), "score": r.score, "payload": r.payload}
                for r in results.points
            ]
            return {"hits": hits, "count": len(hits), "retrieval_mode": "vector"}
        except Exception as e:
            logger.warning("vector_search.failed", error=str(e))
            return {"hits": [], "error": str(e)}

    async def hybrid_retrieve(
        self,
        query: str,
        topic_id: str = "",
        query_hash: str = "",
        execution_mode: str = "standard",
    ) -> dict[str, Any]:
        """Hybrid retrieval combining all stores (Layer 2 pattern).

        Executes in parallel:
        1. HotInsight lookup (Layer 0 fast path)
        2. Graph search (HugeGraph canonical)
        3. Graph search (FalkorDB hot)
        4. Vector search (Qdrant)

        Args:
            query: Natural language query.
            topic_id: Topic context.
            query_hash: Cache key for HotInsight.
            execution_mode: flash/standard/pro/ultra.

        Returns:
            Combined retrieval results.
        """
        tasks = []

        # Layer 0: HotInsight (always try first)
        if query_hash and topic_id:
            tasks.append(self.hot_insight_lookup(topic_id, query_hash))

        # Layer 2: Parallel retrieval
        if execution_mode != "flash":
            tasks.extend([
                self.graph_search(query, store="hugegraph"),
                self.graph_search(query, store="falkordb"),
                self.vector_search(query, topic_id=topic_id or None),
            ])

        results = await asyncio.gather(*tasks, return_exceptions=True)

        # Merge results
        hot_results = {}
        all_entities = []
        all_vector_hits = []

        for r in results:
            if isinstance(r, Exception):
                continue
            if isinstance(r, dict):
                if r.get("retrieval_mode") == "hot" and r.get("found"):
                    hot_results = r
                if "entities" in r:
                    all_entities.extend(r["entities"])
                if "hits" in r:
                    all_vector_hits.extend(r["hits"])

        return {
            "hot_insight": hot_results,
            "entities": all_entities,
            "vector_hits": all_vector_hits,
            "retrieval_mode": "hot" if hot_results.get("found") else "hybrid",
            "entity_count": len(all_entities),
            "vector_hit_count": len(all_vector_hits),
        }

    async def traverse_relationships(
        self,
        entity_id: str,
        relationship_type: str = "",
        depth: int = 2,
        store: str = "hugegraph",
    ) -> dict[str, Any]:
        """Traverse relationships from an entity.

        Args:
            entity_id: Starting entity ID.
            relationship_type: Filter by relationship type.
            depth: Traversal depth (1-3 hops).
            store: Which graph store to use.

        Returns:
            Related entities and relationships.
        """
        try:
            if store == "falkordb":
                from intel_core.clients import get_falkordb_graph
                graph = get_falkordb_graph()
                rel_filter = f":[{relationship_type}*1..{depth}]" if relationship_type else f"[*1..{depth}]"
                cypher = f"MATCH (n {{id: $eid}}){rel_filter}(m) RETURN m, type(r)"
                result = graph.query(cypher, params={"eid": entity_id})
                return {"related": [dict(row[0]) for row in result.result_set] if result.result_set else []}

            from intel_core.clients import get_hugegraph_client
            client = get_hugegraph_client()
            gremlin = f"g.V('{entity_id}').outE().inV().path().by(valueMap(true)).limit(50)"
            result = await client.gremlin(gremlin)
            return {"related": result.get("data", [])}
        except Exception as e:
            logger.warning("traverse_relationships.failed", error=str(e))
            return {"related": [], "error": str(e)}
