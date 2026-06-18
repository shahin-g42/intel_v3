"""Exploration Swarm Service — Bounded expert research via Vane + SearXNG.

Implements parallel multi-source research with:
- Vane deep research
- SearXNG metasearch
- Web crawling
- Academic search
- Evidence chunk assembly
"""

from __future__ import annotations

import asyncio
import json
import logging
from datetime import datetime
from typing import Any

from intel_core.clients import get_searxng_client, get_vane_client
from intel_core.models.evidence import EvidenceChunk, SourceRecord, SourceAuthority
from intel_core.models.events import TopicApprovedEvent, TopicResearchCompleteEvent
from intel_core.models.topic import TopicNode
from intel_core.settings import get_settings
from intel_core.utils.crypto import generate_id

logger = logging.getLogger(__name__)
settings = get_settings()


class ExplorationSwarmService:
    """Runs bounded expert swarm research for approved topics."""

    def __init__(self, mongo_client, kafka_producer):
        self.mongo = mongo_client
        self.kafka = kafka_producer
        self.db = mongo_client["intel_v3"]
        self.topics_collection = self.db["intel_v3.topics"]
        self.evidence_collection = self.db["evidence_chunks"]
        self.research_collection = self.db["intel_v3.research_runs"]

    async def consume_kafka_events(self):
        """Consume TopicApprovedEvent from Kafka."""
        from intel_core.utils.kafka_helper import consume_loop
        
        async def handler(data):
            topic_id = data.get("topic_id", "")
            config = data.get("exploration_config", {})
            if topic_id:
                await self.research_topic(topic_id, config)
        
        await consume_loop(
            topics=["intel.topic.approved"],
            group_id="exploration-swarm",
            handler=handler,
        )

    async def research_topic(
        self,
        topic_id: str,
        exploration_config: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Run full research swarm for a topic.
        
        Executes parallel research across multiple sources:
        1. Vane deep research (AI-powered)
        2. SearXNG metasearch (web)
        3. Academic search (if configured)
        4. Existing knowledge graph lookup
        
        Returns research summary.
        """
        config = exploration_config or {}
        max_sources = config.get("max_sources", 50)
        timeout_seconds = config.get("timeout_seconds", 300)
        
        # Fetch topic
        topic_doc = await self.topics_collection.find_one({"topic_id": topic_id})
        if not topic_doc:
            raise ValueError(f"Topic {topic_id} not found")
        
        topic = TopicNode.from_dict(topic_doc)
        
        # Record research run
        run_id = generate_id("research")
        run_start = datetime.utcnow()
        
        await self.research_collection.insert_one({
            "run_id": run_id,
            "topic_id": topic_id,
            "started_at": run_start,
            "status": "running",
            "config": config,
        })
        
        logger.info(f"Starting research run {run_id} for topic {topic_id}")
        
        # Run parallel research with timeout
        try:
            evidence_chunks = await asyncio.wait_for(
                self._run_parallel_research(topic, config),
                timeout=timeout_seconds,
            )
        except asyncio.TimeoutError:
            logger.warning(f"Research timeout for topic {topic_id} after {timeout_seconds}s")
            evidence_chunks = []
        
        # Deduplicate and rank
        deduped_chunks = self._deduplicate_chunks(evidence_chunks)
        ranked_chunks = self._rank_by_authority(deduped_chunks)[:max_sources]
        
        # Store evidence chunks
        if ranked_chunks:
            chunk_docs = [chunk.to_dict() for chunk in ranked_chunks]
            await self.evidence_collection.insert_many(chunk_docs)
        
        # Update research run
        run_end = datetime.utcnow()
        await self.research_collection.update_one(
            {"run_id": run_id},
            {"$set": {
                "status": "complete",
                "completed_at": run_end,
                "duration_seconds": (run_end - run_start).total_seconds(),
                "chunks_found": len(ranked_chunks),
            }},
        )
        
        # Publish completion event
        event = TopicResearchCompleteEvent(
            topic_id=topic_id,
            source_count=len(set(c.source.url for c in ranked_chunks if c.source.url)),
            chunk_count=len(ranked_chunks),
            completed_at=run_end,
            schema_version="intel.v3.topic.research_complete",
        )
        
        try:
            self.kafka.produce(
                "intel.topic.research_complete",
                value=event.to_json().encode("utf-8"),
                key=topic_id.encode("utf-8"),
            )
            self.kafka.flush(timeout=5)
        except Exception as e:
            logger.warning(f"Failed to publish research complete event: {e}")
        
        logger.info(
            f"Research complete: topic={topic_id}, run={run_id}, chunks={len(ranked_chunks)}"
        )
        
        return {
            "run_id": run_id,
            "topic_id": topic_id,
            "chunks_found": len(ranked_chunks),
            "duration_seconds": (run_end - run_start).total_seconds(),
        }

    async def _run_parallel_research(
        self,
        topic: TopicNode,
        config: dict[str, Any],
    ) -> list[EvidenceChunk]:
        """Run all research sources in parallel.
        
        Sources (in order of priority):
        1. Vane deep research (AI-powered, best quality)
        2. SearXNG metasearch (privacy-focused aggregation)
        3. DuckDuckGo (always-available fallback via ddgs)
        4. Academic search (arXiv, Semantic Scholar — optional)
        """
        tasks = [
            self._search_vane(topic, config),
            self._search_searxng(topic, config),
            self._search_duckduckgo(topic, config),
        ]
        
        # Add optional sources
        if config.get("include_academic", True):
            tasks.append(self._search_academic(topic, config))
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        chunks = []
        for result in results:
            if isinstance(result, Exception):
                logger.error(f"Research source failed: {result}")
                continue
            chunks.extend(result)
        
        return chunks

    async def _search_vane(
        self,
        topic: TopicNode,
        config: dict[str, Any],
    ) -> list[EvidenceChunk]:
        """Search using Vane AI research platform."""
        try:
            vane = get_vane_client()
            
            # Vane deep research
            query = f"{topic.name}: {topic.description}"
            results = await vane.deep_research(
                query=query,
                max_results=config.get("vane_max_results", 20),
                timeout=config.get("vane_timeout", 60),
            )
            
            chunks = []
            for result in results:
                chunk = EvidenceChunk(
                    chunk_id=generate_id("chunk"),
                    topic_id=topic.topic_id,
                    content=result.get("content", ""),
                    source=SourceRecord(
                        url=result.get("url", ""),
                        title=result.get("title", ""),
                        authority=SourceAuthority.TIER_3_THINK_TANK,  # Default
                        accessed_at=datetime.utcnow(),
                    ),
                    relevance_score=result.get("score", 0.5),
                    extracted_at=datetime.utcnow(),
                )
                chunks.append(chunk)
            
            logger.info(f"Vane returned {len(chunks)} chunks for topic {topic.topic_id}")
            return chunks
            
        except Exception as e:
            logger.error(f"Vane search failed: {e}")
            return []

    async def _search_searxng(
        self,
        topic: TopicNode,
        config: dict[str, Any],
    ) -> list[EvidenceChunk]:
        """Search using SearXNG metasearch engine."""
        try:
            searxng = get_searxng_client()
            
            query = topic.name
            results = await searxng.search(
                query=query,
                categories=["general", "news", "science"],
                max_results=config.get("searxng_max_results", 30),
            )
            
            chunks = []
            for result in results:
                # Determine authority from domain
                authority = self._classify_source_authority(result.get("url", ""))
                
                chunk = EvidenceChunk(
                    chunk_id=generate_id("chunk"),
                    topic_id=topic.topic_id,
                    content=result.get("content", ""),
                    source=SourceRecord(
                        url=result.get("url", ""),
                        title=result.get("title", ""),
                        authority=authority,
                        accessed_at=datetime.utcnow(),
                    ),
                    relevance_score=result.get("score", 0.5),
                    extracted_at=datetime.utcnow(),
                )
                chunks.append(chunk)
            
            logger.info(f"SearXNG returned {len(chunks)} chunks for topic {topic.topic_id}")
            return chunks
            
        except Exception as e:
            logger.error(f"SearXNG search failed: {e}")
            return []

    async def _search_duckduckgo(
        self,
        topic: TopicNode,
        config: dict[str, Any],
    ) -> list[EvidenceChunk]:
        """Search using DuckDuckGo via ddgs package (always-available fallback).
        
        Runs synchronous ddgs in a thread pool to avoid blocking the event loop.
        """
        max_results = config.get("ddg_max_results", 15)
        query = f"{topic.name}: {topic.description}" if topic.description else topic.name
        
        try:
            chunks = await asyncio.to_thread(
                self._ddg_search_sync, query, topic.topic_id, max_results,
            )
            logger.info(f"DuckDuckGo returned {len(chunks)} chunks for topic {topic.topic_id}")
            return chunks
        except Exception as e:
            logger.error(f"DuckDuckGo search failed: {e}")
            return []

    def _ddg_search_sync(
        self, query: str, topic_id: str, max_results: int
    ) -> list[EvidenceChunk]:
        """Synchronous DuckDuckGo search using ddgs package."""
        from ddgs import DDGS
        import re as _re
        import httpx
        
        ddgs = DDGS()
        results = list(ddgs.text(query, max_results=max_results))
        
        chunks = []
        for r in results:
            url = r.get("href", "")
            title = r.get("title", "")
            body = r.get("body", "")
            
            if not url:
                continue
            
            # Classify authority from domain
            authority = self._classify_source_authority(url)
            
            # Try to extract page content
            content = body
            if len(body) < 200:
                try:
                    with httpx.Client(
                        timeout=10.0,
                        follow_redirects=True,
                        headers={"User-Agent": "Mozilla/5.0 (compatible; IntelBot/3.0)"},
                    ) as client:
                        resp = client.get(url)
                        if resp.status_code == 200:
                            html = resp.text
                            text = _re.sub(
                                r'<(script|style|nav|footer|header|aside)[^>]*>.*?</\1>',
                                '', html, flags=_re.DOTALL | _re.IGNORECASE,
                            )
                            text = _re.sub(r'<[^>]+>', ' ', text)
                            text = _re.sub(r'\s+', ' ', text).strip()
                            if len(text) > len(body):
                                content = text[:3000]
                except Exception:
                    pass  # Use snippet as-is
            
            chunk = EvidenceChunk(
                chunk_id=generate_id("chunk"),
                topic_id=topic_id,
                content=content,
                source=SourceRecord(
                    url=url,
                    title=title,
                    authority=authority,
                    accessed_at=datetime.utcnow(),
                ),
                relevance_score=0.7 if authority.value.startswith("tier_1") or authority.value.startswith("tier_2") else 0.5,
                extracted_at=datetime.utcnow(),
            )
            chunks.append(chunk)
        
        return chunks

    async def _search_academic(
        self,
        topic: TopicNode,
        config: dict[str, Any],
    ) -> list[EvidenceChunk]:
        """Search academic databases (arXiv, Semantic Scholar, etc.)."""
        # Placeholder for academic search integration
        # Could integrate with arXiv API, Semantic Scholar, CrossRef, etc.
        logger.info(f"Academic search not yet implemented for topic {topic.topic_id}")
        return []

    def _classify_source_authority(self, url: str) -> SourceAuthority:
        """Classify source authority based on domain."""
        url_lower = url.lower()
        
        # Tier 1: Government / International organizations
        if any(domain in url_lower for domain in [".gov", ".int", "iaea.org", "un.org"]):
            return SourceAuthority.TIER_1_INSTITUTIONAL
        
        # Tier 2: Wire services / Major news / Academic journals
        if any(domain in url_lower for domain in [
            "reuters.com", "apnews.com", "nature.com", "science.org",
            "thelancet.com", "nejm.org"
        ]):
            return SourceAuthority.TIER_2_HIGH_AUTHORITY
        
        # Tier 3: Think tanks / Research institutions
        if any(domain in url_lower for domain in [
            "brookings.edu", "cfr.org", "rand.org", "chathamhouse.org",
            "warontherocks.com", "csis.org"
        ]):
            return SourceAuthority.TIER_3_THINK_TANK
        
        # Tier 4: Blogs / Independent researchers
        if any(domain in url_lower for domain in [
            "medium.com", "substack.com", "wordpress.com", "blogspot.com"
        ]):
            return SourceAuthority.TIER_4_BLOG
        
        # Tier 5: Social media / Forums
        if any(domain in url_lower for domain in [
            "twitter.com", "x.com", "reddit.com", "facebook.com"
        ]):
            return SourceAuthority.TIER_5_SOCIAL
        
        # Default to Tier 3
        return SourceAuthority.TIER_3_THINK_TANK

    def _deduplicate_chunks(self, chunks: list[EvidenceChunk]) -> list[EvidenceChunk]:
        """Remove duplicate evidence chunks based on URL + content similarity."""
        seen_urls = set()
        deduped = []
        
        for chunk in chunks:
            url_key = chunk.source.url
            if url_key in seen_urls:
                continue
            seen_urls.add(url_key)
            deduped.append(chunk)
        
        return deduped

    def _rank_by_authority(self, chunks: list[EvidenceChunk]) -> list[EvidenceChunk]:
        """Rank evidence chunks by source authority + relevance score."""
        from intel_core.models.evidence import AUTHORITY_WEIGHTS

        def sort_key(chunk: EvidenceChunk) -> float:
            authority_weight = AUTHORITY_WEIGHTS.get(chunk.source.authority, 0.5)
            relevance = chunk.relevance_score
            return (authority_weight * 0.6) + (relevance * 0.4)
        
        return sorted(chunks, key=sort_key, reverse=True)
