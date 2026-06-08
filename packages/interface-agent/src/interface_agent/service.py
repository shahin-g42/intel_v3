"""Jarvis Service — 4-layer speed response + AgentOS deployment.

Speed Architecture:
  Layer 0: HotInsight cache (FalkorDB) — <50ms
  Layer 1: Preemptive fast fallback — <500ms (v1's killer pattern)
  Layer 2: Parallel retrieval + Agno Agent — 2-4s
  Layer 3: Deep research workflow — 8-15s

Execution Modes (DeerFlow 2.0 pattern):
  flash: HotInsight only
  standard: GraphRAG
  pro: Deep research workflow
  ultra: Team coordination with sub-agents
"""

from __future__ import annotations

import asyncio
import hashlib
import time
import uuid
from typing import Any, AsyncIterator

import structlog

from intel_core.settings import settings
from intel_core.clients import (
    get_falkordb_graph,
    get_mongodb,
    get_redis,
    warm_connection_pools,
)
from intel_core.toolkits.graph_rag import GraphRAGToolkit
from intel_core.toolkits.reasoning_bank import ReasoningBankToolkit
from intel_core.utils.streaming import ThinkTagStreamFilter, sse_event, sse_block
from intel_core.utils.resilience import LoadShedder
from intel_core.utils.trajectory import TrajectoryRecorder

from interface_agent.agent import (
    build_jarvis_agent,
    build_intelligence_team,
    build_deep_research_workflow,
)

logger = structlog.get_logger()


class JarvisService:
    """Jarvis query service with 4-layer speed architecture."""

    def __init__(self) -> None:
        self.agent = build_jarvis_agent()
        self.team = build_intelligence_team(self.agent)
        self.workflow = build_deep_research_workflow(self.agent)
        self.graph_rag = GraphRAGToolkit()
        self.reasoning_bank = ReasoningBankToolkit()
        self.stream_filter = ThinkTagStreamFilter()
        self.load_shedder = LoadShedder(max_concurrent=settings.jarvis_max_concurrent_queries)
        self.trajectory_recorder = TrajectoryRecorder()

    async def query(
        self,
        query: str,
        topic_id: str = "",
        principal_id: str = "anonymous",
        session_id: str = "",
        execution_mode: str = "standard",
    ) -> AsyncIterator[str]:
        """Process a Jarvis query through the 4-layer speed architecture.

        Yields SSE events as the response is assembled.
        """
        start_time = time.time()
        query_id = str(uuid.uuid4())
        query_hash = hashlib.md5(f"{topic_id}:{query}".encode()).hexdigest()

        logger.info(
            "jarvis.query.start",
            query_id=query_id,
            query=query[:100],
            topic_id=topic_id,
            execution_mode=execution_mode,
        )

        # ── Layer 0: HotInsight cache (<50ms) ──
        if topic_id and execution_mode != "deep":
            hot_result = await self._try_layer0(topic_id, query_hash)
            if hot_result.get("found"):
                latency_ms = int((time.time() - start_time) * 1000)
                logger.info("jarvis.query.layer0_hit", query_id=query_id, latency_ms=latency_ms)
                yield sse_block("text", {"content": hot_result["answer_text"]})
                yield sse_event("done", {"query_id": query_id, "layer": 0, "latency_ms": latency_ms})
                return

        # ── Layer 1: Preemptive fast fallback (<500ms) ──
        if topic_id and execution_mode != "deep":
            fast_result = await self._try_layer1(topic_id)
            if fast_result.get("sufficient"):
                latency_ms = int((time.time() - start_time) * 1000)
                logger.info("jarvis.query.layer1_hit", query_id=query_id, latency_ms=latency_ms)
                yield sse_block("text", {"content": fast_result["answer_text"]})
                for source in fast_result.get("sources", []):
                    yield sse_block("source", source)
                yield sse_event("done", {"query_id": query_id, "layer": 1, "latency_ms": latency_ms})
                return

        # ── Layer 2: Parallel retrieval + Agent (2-4s) ──
        if execution_mode in ("standard", "flash"):
            async for event in self._run_layer2(query, topic_id, query_id, session_id, principal_id):
                yield event
            return

        # ── Layer 3: Deep research workflow (8-15s) ──
        if execution_mode in ("deep", "pro", "ultra"):
            async for event in self._run_layer3(query, topic_id, query_id, session_id, principal_id, execution_mode):
                yield event
            return

    async def _try_layer0(self, topic_id: str, query_hash: str) -> dict[str, Any]:
        """Layer 0: HotInsight lookup from FalkorDB (sub-ms)."""
        try:
            return await self.graph_rag.hot_insight_lookup(topic_id, query_hash)
        except Exception as e:
            logger.warning("jarvis.layer0.failed", error=str(e))
            return {"found": False}

    async def _try_layer1(self, topic_id: str) -> dict[str, Any]:
        """Layer 1: Preemptive fast fallback — check stored evidence (v1's killer pattern).

        Sufficiency test: min 3 sources + 1 provenance claim + summary content.
        """
        try:
            client = await get_mongodb()
            db = client["intel_v3"]
            evidence_pack = await db.evidence_packs.find_one(
                {"topic_id": topic_id},
                sort=[("assembled_at", -1)],
            )
            if not evidence_pack:
                return {"sufficient": False}

            sources = evidence_pack.get("sources", [])
            provenance = evidence_pack.get("provenance_claims", [])
            summary = evidence_pack.get("summary_content", "")

            is_sufficient = (
                len(sources) >= settings.jarvis_fast_fallback_min_sources
                and len(provenance) >= settings.jarvis_fast_fallback_min_provenance_claims
                and bool(summary.strip())
            )

            if is_sufficient:
                return {
                    "sufficient": True,
                    "answer_text": summary,
                    "sources": sources[:5],
                }
            return {"sufficient": False}
        except Exception as e:
            logger.warning("jarvis.layer1.failed", error=str(e))
            return {"sufficient": False}

    async def _run_layer2(
        self,
        query: str,
        topic_id: str,
        query_id: str,
        session_id: str,
        principal_id: str,
    ) -> AsyncIterator[str]:
        """Layer 2: Proactive parallel retrieval + Agno Agent response."""
        start = time.time()

        # Retrieve ReasoningBank strategies (non-blocking)
        strategies = []
        try:
            result = await asyncio.wait_for(
                self.reasoning_bank.retrieve_relevant_strategies(query=query, top_k=settings.reasoning_bank_top_k),
                timeout=settings.jarvis_reasoning_bank_timeout_ms / 1000,
            )
            strategies = result.get("strategies", [])
        except (asyncio.TimeoutError, Exception) as e:
            logger.warning("jarvis.layer2.reasoning_bank_timeout", error=str(e))

        # ── Proactive parallel retrieval ──
        # Run vector_search + graph_search + HotInsight in parallel BEFORE the LLM call
        retrieval_context = ""
        query_hash = hashlib.md5(f"{topic_id}:{query}".encode()).hexdigest() if topic_id else ""
        try:
            retrieval_tasks = {}

            # Qdrant vector search
            retrieval_tasks["vector"] = self.graph_rag.vector_search(
                query=query,
                topic_id=topic_id or None,
                limit=5,
                score_threshold=0.4,
            )

            # HugeGraph canonical search
            retrieval_tasks["hugegraph"] = self.graph_rag.graph_search(
                query=query, store="hugegraph", limit=5
            )

            # FalkorDB hot search
            retrieval_tasks["falkordb"] = self.graph_rag.graph_search(
                query=query, store="falkordb", limit=5
            )

            # HotInsight lookup
            if topic_id and query_hash:
                retrieval_tasks["hot_insight"] = self.graph_rag.hot_insight_lookup(
                    topic_id=topic_id, query_hash=query_hash
                )

            results = await asyncio.gather(*retrieval_tasks.values(), return_exceptions=True)
            result_map = dict(zip(retrieval_tasks.keys(), results))

            # Build retrieval context for the agent
            context_parts = []

            # HotInsight fast path
            hot = result_map.get("hot_insight", {})
            if isinstance(hot, dict) and hot.get("found"):
                context_parts.append(f"## Pre-computed HotInsight (confidence: {hot.get('confidence', '?')})\n{hot.get('answer_text', '')[:1000]}")

            # Vector hits
            vector = result_map.get("vector", {})
            if isinstance(vector, dict) and vector.get("hits"):
                context_parts.append("## Relevant Evidence (semantic similarity)")
                for hit in vector["hits"][:5]:
                    payload = hit.get("payload", {})
                    score = hit.get("score", 0)
                    content = payload.get("content", "")[:400]
                    source = payload.get("source_name", payload.get("source_url", "unknown"))
                    if content:
                        context_parts.append(f"- [Score: {score:.2f}] {content} [Source: {source}]")

            # Graph entities
            for store_name in ["hugegraph", "falkordb"]:
                graph_result = result_map.get(store_name, {})
                if isinstance(graph_result, dict) and graph_result.get("entities"):
                    context_parts.append(f"## Knowledge Graph ({store_name})")
                    for ent in graph_result["entities"][:5]:
                        if isinstance(ent, dict):
                            name = ent.get("name", ent.get("properties", {}).get("name", ""))
                            content = ent.get("content", ent.get("properties", {}).get("content", ""))[:200]
                            if name:
                                context_parts.append(f"- **{name}**: {content}")

            if context_parts:
                retrieval_context = "\n\n## Retrieved Evidence Context:\n" + "\n".join(context_parts)
                logger.info("jarvis.layer2.retrieval_complete",
                           vector_hits=len(vector.get("hits", [])) if isinstance(vector, dict) else 0,
                           graph_entities=sum(len(result_map.get(s, {}).get("entities", [])) if isinstance(result_map.get(s, {}), dict) else 0 for s in ["hugegraph", "falkordb"]),
                           hot_hit=bool(hot.get("found") if isinstance(hot, dict) else False))

        except Exception as e:
            logger.warning("jarvis.layer2.retrieval_failed", error=str(e))

        # Inject strategic context
        strategy_context = ""
        if strategies:
            strategy_context = "\n\n## Strategic Guidance (from experience):\n"
            for s in strategies[:3]:
                strategy_context += f"- {s.get('title', '')}: {s.get('content', '')[:200]}\n"

        # Combine all context
        full_query = query + retrieval_context + strategy_context

        yield sse_event("thinking", {"status": "generating", "strategies_loaded": len(strategies)})

        try:
            async with self.load_shedder:
                # ── STREAMING: yield tokens as they arrive (perceived latency << 1s) ──
                full_content = ""
                first_token_time = None
                stream_start = time.time()

                async for event in self.agent.arun(
                    full_query,
                    session_id=session_id or query_id,
                    stream=True,
                ):
                    content = getattr(event, "content", None)
                    event_type = getattr(event, "event", None)

                    # Only forward RunContent events (actual text tokens)
                    if event_type == "RunContent" and content:
                        if first_token_time is None:
                            first_token_time = time.time() - stream_start
                        full_content += content
                        filtered_chunk = self.stream_filter.filter(content)
                        if filtered_chunk:
                            yield sse_block("text_delta", {"content": filtered_chunk})

                # Final complete text block (for clients that don't assemble deltas)
                if full_content:
                    filtered_full = self.stream_filter.filter(full_content)
                    yield sse_block("text", {"content": filtered_full})
                else:
                    yield sse_block("text", {"content": "I couldn't generate a response."})
                    full_content = ""

                # Yield suggestions
                yield sse_block("suggestion", {
                    "suggestions": [
                        f"Tell me more about {query[:50]}",
                        "What are the key sources?",
                        "Show related topics",
                    ]
                })

                latency_ms = int((time.time() - start) * 1000)
                first_token_ms = int(first_token_time * 1000) if first_token_time else latency_ms
                yield sse_event("done", {
                    "query_id": query_id,
                    "layer": 2,
                    "latency_ms": latency_ms,
                    "first_token_ms": first_token_ms,
                })

                logger.info("jarvis.layer2.stream_complete",
                           query_id=query_id,
                           first_token_ms=first_token_ms,
                           total_ms=latency_ms,
                           chars=len(full_content))

                # Record trajectory (async, non-blocking)
                asyncio.create_task(self._record_trajectory(
                    query_id, query, full_content, latency_ms, True
                ))

        except Exception as e:
            logger.error("jarvis.layer2.failed", error=str(e))
            yield sse_block("text", {"content": f"I encountered an issue processing your query: {str(e)}"})
            yield sse_event("error", {"query_id": query_id, "error": str(e)})

    async def _run_layer3(
        self,
        query: str,
        topic_id: str,
        query_id: str,
        session_id: str,
        principal_id: str,
        execution_mode: str,
    ) -> AsyncIterator[str]:
        """Layer 3: Deep research workflow with token-level streaming."""
        start = time.time()

        yield sse_event("thinking", {"status": "deep_research", "mode": execution_mode})

        try:
            # Select the runner based on mode
            runner = self.team if execution_mode == "ultra" else self.agent

            full_content = ""
            first_token_time = None
            stream_start = time.time()

            async for event in runner.arun(
                query,
                session_id=session_id or query_id,
                stream=True,
            ):
                content = getattr(event, "content", None)
                event_type = getattr(event, "event", None)

                if event_type == "RunContent" and content:
                    if first_token_time is None:
                        first_token_time = time.time() - stream_start
                    full_content += content
                    filtered_chunk = self.stream_filter.filter(content)
                    if filtered_chunk:
                        yield sse_block("text_delta", {"content": filtered_chunk})

            # Final complete text block
            if full_content:
                filtered_full = self.stream_filter.filter(full_content)
                yield sse_block("text", {"content": filtered_full})
            else:
                yield sse_block("text", {"content": "Deep research did not produce a response."})
                full_content = ""

            yield sse_block("research", {
                "steps": ["Query classification", "Parallel retrieval", "Evidence assembly",
                          "Quality gate", "Response generation"],
                "mode": execution_mode,
            })

            latency_ms = int((time.time() - start) * 1000)
            first_token_ms = int(first_token_time * 1000) if first_token_time else latency_ms
            yield sse_event("done", {
                "query_id": query_id,
                "layer": 3,
                "latency_ms": latency_ms,
                "first_token_ms": first_token_ms,
            })

            asyncio.create_task(self._record_trajectory(
                query_id, query, full_content, latency_ms, True
            ))

        except Exception as e:
            logger.error("jarvis.layer3.failed", error=str(e))
            yield sse_block("text", {"content": f"Deep research encountered an issue: {str(e)}"})
            yield sse_event("error", {"query_id": query_id, "error": str(e)})

    async def _record_trajectory(
        self, query_id: str, query: str, response: str, latency_ms: int, is_success: bool
    ) -> None:
        """Record trajectory for ReasoningBank extraction (non-blocking).

        After recording, also triggers ReasoningBank strategy extraction
        as an async post-hook to the self-evolution-engine.
        """
        try:
            trajectory_id = await self.trajectory_recorder.record(
                agent_id="jarvis-v3",
                session_id=query_id,
                query=query,
                response=response[:2000],
                latency_ms=latency_ms,
                is_success=is_success,
            )

            # Wire Jarvis → ReasoningBank extraction (async, non-blocking)
            if settings.feature_self_evolution:
                await self._extract_reasoning_strategy(
                    trajectory_id=trajectory_id,
                    quality_score=0.8 if is_success else 0.3,
                    is_success=is_success,
                )
        except Exception as e:
            logger.warning("jarvis.trajectory_record.failed", error=str(e))

    async def _extract_reasoning_strategy(
        self,
        trajectory_id: str,
        quality_score: float,
        is_success: bool,
    ) -> None:
        """Call self-evolution-engine to extract reasoning strategy from trajectory.

        This is the post-hook that feeds Jarvis trajectories into the ReasoningBank
        for continuous learning (Google ICLR 2026 pattern).
        """
        try:
            import httpx
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.post(
                    f"http://self-evolution-engine:{settings.port_self_evolution_engine}/api/v3/evolution/extract",
                    params={
                        "trajectory_id": trajectory_id,
                        "quality_score": quality_score,
                        "is_success": is_success,
                    },
                )
                if resp.status_code == 200:
                    data = resp.json()
                    logger.debug(
                        "jarvis.reasoning_extracted",
                        trajectory_id=trajectory_id,
                        strategy_id=data.get("strategy_id"),
                    )
                else:
                    logger.warning(
                        "jarvis.reasoning_extract.failed",
                        status=resp.status_code,
                    )
        except Exception as e:
            # Non-critical: extraction failure shouldn't impact user response
            logger.debug("jarvis.reasoning_extract.error", error=str(e))


# ──────────────────────────────────────────────
# AG-UI Block Types
# ──────────────────────────────────────────────

class AGUIBlockTypes:
    """AG-UI custom event block types for Jarvis responses."""
    TEXT = "text"              # Main answer markdown
    SOURCE = "source"          # Citation card with trust tier badge
    SUGGESTION = "suggestion"  # Follow-up query chips
    WIDGET = "widget"          # Contextual widgets (forecast, decision)
    RESEARCH = "research"      # Thinking/research steps (collapsible)
    EVIDENCE_CARD = "evidence_card"  # Evidence pack summary card
    GRAPH_PATH = "graph_path"       # Graph traversal visualization
