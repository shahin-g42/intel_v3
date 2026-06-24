"""Jarvis Service — Real research with web search + deep orchestration.

Speed Architecture:
  Layer 0: HotInsight cache (FalkorDB) — <50ms
  Layer 1: Preemptive fast fallback — <500ms (stored evidence)
  Layer 2: Web search + GraphRAG + LLM — 3-8s (REAL research)
  Layer 3: Deep research orchestrator — 10-25s (multi-step)

Execution Modes:
  flash: HotInsight only (<50ms)
  standard: Web search + agent synthesis (3-8s)
  pro: Deep research with decomposition (10-20s)
  ultra: Team coordination (15-30s)
"""

from __future__ import annotations

import asyncio
import hashlib
import json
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
from intel_core.search.web_search import WebSearch, SearchResponse, classify_authority
from intel_core.search.deep_research import DeepResearchEngine

from interface_agent.agent import (
    build_jarvis_agent,
    build_intelligence_team,
    build_deep_research_workflow,
)

logger = structlog.get_logger()


class JarvisService:
    """Jarvis query service with REAL web search + 4-layer speed architecture."""

    def __init__(self) -> None:
        self.agent = build_jarvis_agent()
        self.team = build_intelligence_team(self.agent)
        self.workflow = build_deep_research_workflow(self.agent)
        self.graph_rag = GraphRAGToolkit()
        self.reasoning_bank = ReasoningBankToolkit()
        self.stream_filter = ThinkTagStreamFilter()
        self.load_shedder = LoadShedder(max_concurrent=settings.jarvis_max_concurrent_queries)
        self.trajectory_recorder = TrajectoryRecorder()
        self.web_search = WebSearch(max_results=8, extract_content=True, timeout=12.0)
        self.deep_research = DeepResearchEngine(max_sub_queries=5, results_per_query=5)

    async def query(
        self,
        query: str,
        topic_id: str = "",
        principal_id: str = "anonymous",
        session_id: str = "",
        execution_mode: str = "standard",
    ) -> AsyncIterator[str]:
        """Process a Jarvis query through the 4-layer speed architecture."""
        start_time = time.time()
        query_id = str(uuid.uuid4())
        query_hash = hashlib.md5(f"{topic_id}:{query}".encode()).hexdigest()

        logger.info(
            "jarvis.query.start",
            query_id=query_id,
            query=query[:100],
            execution_mode=execution_mode,
        )

        # ── Layer 0: HotInsight cache (<50ms) ──
        if topic_id and execution_mode == "flash":
            hot_result = await self._try_layer0(topic_id, query_hash)
            if hot_result.get("found"):
                latency_ms = int((time.time() - start_time) * 1000)
                yield sse_block("text", {"content": hot_result["answer_text"]})
                yield sse_event("done", {"query_id": query_id, "layer": 0, "latency_ms": latency_ms})
                return

        # ── Layer 1: Preemptive fast fallback (<500ms) ──
        if topic_id and execution_mode == "flash":
            fast_result = await self._try_layer1(topic_id)
            if fast_result.get("sufficient"):
                latency_ms = int((time.time() - start_time) * 1000)
                yield sse_block("text", {"content": fast_result["answer_text"]})
                for source in fast_result.get("sources", []):
                    yield sse_block("source", source)
                yield sse_event("done", {"query_id": query_id, "layer": 1, "latency_ms": latency_ms})
                return

        # ── Layer 2: Web search + Agent (3-8s) — THE REAL STUFF ──
        if execution_mode in ("standard", "flash"):
            async for event in self._run_layer2_with_search(query, topic_id, query_id, session_id, principal_id):
                yield event
            return

        # ── Layer 3: Deep research orchestrator (10-25s) ──
        if execution_mode in ("deep", "pro", "ultra"):
            async for event in self._run_layer3_deep(query, topic_id, query_id, session_id, principal_id, execution_mode):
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
        """Layer 1: Preemptive fast fallback from stored evidence."""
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
            is_sufficient = len(sources) >= 3 and len(provenance) >= 1 and bool(summary.strip())
            if is_sufficient:
                return {"sufficient": True, "answer_text": summary, "sources": sources[:5]}
            return {"sufficient": False}
        except Exception as e:
            logger.warning("jarvis.layer1.failed", error=str(e))
            return {"sufficient": False}

    async def _fetch_stored_evidence(self, topic_id: str) -> list[dict]:
        """Fetch pre-stored evidence packs for a topic from MongoDB."""
        if not topic_id:
            return []
        try:
            client = await get_mongodb()
            db = client["intel_v3"]
            pack = await db.evidence_packs.find_one({"topic_id": topic_id})
            if not pack:
                return []
            sources = []
            for s in pack.get("sources", []):
                sources.append({
                    "title": s.get("title", ""),
                    "url": s.get("url", ""),
                    "snippet": s.get("snippet", ""),
                    "content": s.get("content", s.get("snippet", "")),
                    "domain": s.get("domain", ""),
                    "tier": s.get("authority_tier", "T3"),
                    "from_store": True,
                })
            logger.info("jarvis.stored_evidence.loaded", topic_id=topic_id, sources=len(sources))
            return sources
        except Exception as e:
            logger.warning("jarvis.stored_evidence.failed", error=str(e))
            return []

    async def _run_layer2_with_search(
        self,
        query: str,
        topic_id: str,
        query_id: str,
        session_id: str,
        principal_id: str,
    ) -> AsyncIterator[str]:
        """Layer 2: REAL web search + stored evidence + GraphRAG + LLM synthesis.

        This is the core research path that actually searches the web.
        """
        start = time.time()

        yield sse_event("thinking", {"status": "searching", "step": "Searching the web..."})

        # ── Step 1: Run web search + stored evidence + GraphRAG in parallel ──
        web_results: list[dict] = []
        stored_evidence: list[dict] = []
        graph_context = ""

        try:
            # Parallel: web search + stored evidence + vector search + graph search
            tasks = {
                "web": self.web_search.search(query),
                "stored": self._fetch_stored_evidence(topic_id),
                "vector": self.graph_rag.vector_search(query, topic_id=topic_id or None, limit=5, score_threshold=0.3),
                "hugegraph": self.graph_rag.graph_search(query, store="hugegraph", limit=5),
                "falkordb": self.graph_rag.graph_search(query, store="falkordb", limit=5),
            }
            results = await asyncio.gather(*tasks.values(), return_exceptions=True)
            result_map = dict(zip(tasks.keys(), results))

            # Process web search results
            web_resp = result_map.get("web")
            if isinstance(web_resp, SearchResponse) and web_resp.results:
                web_results = [
                    {
                        "title": r.title,
                        "url": r.url,
                        "snippet": r.snippet,
                        "content": r.content[:500] if r.content else r.snippet,
                        "domain": r.domain,
                        "tier": r.authority_tier,
                    }
                    for r in web_resp.results
                ]
                logger.info("jarvis.layer2.web_search_ok", results=len(web_results))
            elif isinstance(web_resp, SearchResponse) and web_resp.error:
                logger.warning("jarvis.layer2.web_search_error", error=web_resp.error)

            # Process stored evidence from previous research runs
            stored_resp = result_map.get("stored")
            if isinstance(stored_resp, list) and stored_resp:
                stored_evidence = stored_resp
                logger.info("jarvis.layer2.stored_evidence_ok", sources=len(stored_evidence))

            # Process graph context
            context_parts = []
            for store_name in ["hugegraph", "falkordb"]:
                graph_result = result_map.get(store_name, {})
                if isinstance(graph_result, dict) and graph_result.get("entities"):
                    for ent in graph_result["entities"][:5]:
                        if isinstance(ent, dict):
                            name = ent.get("name", ent.get("properties", {}).get("name", ""))
                            content = ent.get("content", ent.get("properties", {}).get("content", ""))
                            if isinstance(content, list):
                                content = content[0] if content else ""
                            content = str(content)[:200]
                            # Skip chunk-ID names; use content as the primary display
                            is_descriptive = name and not str(name).startswith("chunk_")
                            if is_descriptive and content:
                                context_parts.append(f"- **{name}**: {content}")
                            elif content:
                                context_parts.append(f"- {content}")

            vector = result_map.get("vector", {})
            if isinstance(vector, dict) and vector.get("hits"):
                for hit in vector["hits"][:5]:
                    payload = hit.get("payload", {})
                    content = payload.get("content", payload.get("content_preview", ""))[:300]
                    source = payload.get("source_title", payload.get("source_name", payload.get("source_url", "")))
                    if content:
                        context_parts.append(f"- [Score: {hit.get('score', 0):.2f}] {content} [Source: {source}]")

            if context_parts:
                graph_context = "\n".join(context_parts)

        except Exception as e:
            logger.warning("jarvis.layer2.retrieval_failed", error=str(e))

        # ── Step 2: Merge stored evidence + web search results ──
        # Prioritize stored evidence (topic-specific, pre-vetted) over fresh web search
        all_sources = []
        seen_urls = set()
        # Add stored evidence first (deduplicated)
        for s in stored_evidence:
            if s["url"] and s["url"] not in seen_urls:
                seen_urls.add(s["url"])
                all_sources.append(s)
        # Then add fresh web search results
        for s in web_results:
            if s["url"] and s["url"] not in seen_urls:
                seen_urls.add(s["url"])
                all_sources.append(s)

        # Sort by authority tier (T1 first)
        tier_order = {"T1": 0, "T2": 1, "T3": 2, "T4": 3, "T5": 4}
        all_sources.sort(key=lambda x: tier_order.get(x.get("tier", "T3"), 2))

        # Limit to top 12 sources
        all_sources = all_sources[:12]

        logger.info("jarvis.layer2.merged_sources",
                     stored=len(stored_evidence), web=len(web_results), total=len(all_sources))

        # ── Step 3: Build context-augmented query for the agent ──
        web_context = ""
        if all_sources:
            web_parts = []
            for i, r in enumerate(all_sources, 1):
                content = r.get("content") or r.get("snippet", "")
                source_label = "STORED" if r.get("from_store") else "LIVE"
                web_parts.append(
                    f"[Source {i}: {r['title']} | {r['domain']} | {r['tier']} | {source_label}]\n"
                    f"{content[:400]}\n"
                    f"URL: {r['url']}"
                )
            web_context = "\n\n## Research Sources (stored evidence + live web search):\n" + "\n---\n".join(web_parts)

        graph_section = ""
        if graph_context:
            graph_section = "\n\n## Knowledge Graph Context:\n" + graph_context

        full_query = query + web_context + graph_section

        # Emit search progress
        yield sse_event("thinking", {"status": "generating", "step": f"Synthesizing from {len(all_sources)} sources ({len(stored_evidence)} stored + {len(web_results)} fresh)..."})

        # Emit sources immediately so frontend can show them
        for i, r in enumerate(all_sources):
            yield sse_block("source", {
                "index": i + 1,
                "title": r["title"],
                "url": r["url"],
                "domain": r["domain"],
                "tier": r["tier"],
                "snippet": r.get("snippet", "")[:150],
                "from_store": r.get("from_store", False),
            })

        # ── Step 3: Stream LLM response with grounded context ──
        try:
            async with self.load_shedder:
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

                    if event_type == "RunContent" and content:
                        if first_token_time is None:
                            first_token_time = time.time() - stream_start
                        full_content += content
                        filtered_chunk = self.stream_filter.filter(content)
                        if filtered_chunk:
                            yield sse_block("text_delta", {"content": filtered_chunk})

                if full_content:
                    filtered_full = self.stream_filter.filter(full_content)
                    yield sse_block("text", {"content": filtered_full})
                else:
                    # Fallback: just present the web results
                    fallback = self._format_web_results(query, web_results)
                    yield sse_block("text", {"content": fallback})
                    full_content = fallback

                # Suggestions
                yield sse_block("suggestion", {
                    "suggestions": [
                        f"Latest developments in {query[:40]}",
                        "What are the key sources?",
                        f"Deep dive: {query[:40]}",
                    ]
                })

                latency_ms = int((time.time() - start) * 1000)
                first_token_ms = int(first_token_time * 1000) if first_token_time else latency_ms
                yield sse_event("done", {
                    "query_id": query_id,
                    "layer": 2,
                    "latency_ms": latency_ms,
                    "first_token_ms": first_token_ms,
                    "web_sources": len(web_results),
                })

                logger.info("jarvis.layer2.complete",
                           query_id=query_id,
                           web_sources=len(web_results),
                           latency_ms=latency_ms,
                           chars=len(full_content))

                asyncio.create_task(self._record_trajectory(
                    query_id, query, full_content, latency_ms, True
                ))

        except Exception as e:
            logger.error("jarvis.layer2.failed", error=str(e))
            # Still try to return web results even if LLM fails
            if web_results:
                fallback = self._format_web_results(query, web_results)
                yield sse_block("text", {"content": fallback})
            else:
                yield sse_block("text", {"content": f"I encountered an issue: {str(e)}"})
            yield sse_event("error", {"query_id": query_id, "error": str(e)})

    async def _run_layer3_deep(
        self,
        query: str,
        topic_id: str,
        query_id: str,
        session_id: str,
        principal_id: str,
        execution_mode: str,
    ) -> AsyncIterator[str]:
        """Layer 3: Deep research with multi-step decomposition + search + synthesis."""
        start = time.time()

        yield sse_event("thinking", {"status": "deep_research", "step": "Starting deep research..."})

        try:
            async for event in self.deep_research.research(
                query,
                model=self.agent.model if hasattr(self.agent, 'model') else None,
                session_id=session_id or query_id,
            ):
                event_type = event.get("event", "")
                data = event.get("data", {})

                if event_type == "thinking":
                    yield sse_event("thinking", data)
                elif event_type == "text_delta":
                    yield sse_block("text_delta", data)
                elif event_type == "text":
                    yield sse_block("text", data)
                elif event_type == "source":
                    yield sse_block("source", data)
                elif event_type == "done":
                    data["query_id"] = query_id
                    yield sse_event("done", data)

            latency_ms = int((time.time() - start) * 1000)
            asyncio.create_task(self._record_trajectory(
                query_id, query, "", latency_ms, True
            ))

        except Exception as e:
            logger.error("jarvis.layer3.failed", error=str(e))
            yield sse_block("text", {"content": f"Deep research encountered an issue: {str(e)}"})
            yield sse_event("error", {"query_id": query_id, "error": str(e)})

    def _format_web_results(self, query: str, results: list[dict]) -> str:
        """Format web search results as a readable report when LLM is unavailable."""
        lines = [f"## Web Search Results: {query}\n"]
        for i, r in enumerate(results[:8], 1):
            lines.append(f"### [{i}] {r['title']}")
            lines.append(f"**{r['domain']}** ({r['tier']}) — [{r['url']}]({r['url']})\n")
            snippet = r.get("content") or r.get("snippet", "")
            lines.append(f"{snippet[:300]}\n")
        lines.append(f"\n---\n*{len(results)} sources found via web search*")
        return "\n".join(lines)

    async def _record_trajectory(
        self, query_id: str, query: str, response: str, latency_ms: int, is_success: bool
    ) -> None:
        """Record trajectory for ReasoningBank extraction."""
        try:
            trajectory_id = await self.trajectory_recorder.record(
                agent_id="jarvis-v3",
                session_id=query_id,
                query=query,
                response=response[:2000],
                latency_ms=latency_ms,
                is_success=is_success,
            )
        except Exception as e:
            logger.warning("jarvis.trajectory_record.failed", error=str(e))


class AGUIBlockTypes:
    """AG-UI custom event block types for Jarvis responses."""
    TEXT = "text"
    SOURCE = "source"
    SUGGESTION = "suggestion"
    WIDGET = "widget"
    RESEARCH = "research"
    EVIDENCE_CARD = "evidence_card"
    GRAPH_PATH = "graph_path"
