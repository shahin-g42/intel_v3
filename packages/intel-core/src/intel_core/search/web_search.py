"""Real web search via DuckDuckGo with content extraction.

Provides the missing "actually search the web" capability that makes
research responses evidence-grounded instead of pure LLM hallucination.
"""

from __future__ import annotations

import asyncio
import re
import time
from dataclasses import dataclass, field
from typing import Any

import httpx
import structlog

logger = structlog.get_logger()


@dataclass
class SearchResult:
    """A single web search result with extracted content."""
    title: str
    url: str
    snippet: str = ""
    content: str = ""  # Extracted page text
    domain: str = ""
    authority_tier: str = "T3"  # T1=institutional, T2=major media, T3=general, T4=blog, T5=social
    published_date: str = ""

    def __post_init__(self):
        if not self.domain and self.url:
            from urllib.parse import urlparse
            try:
                self.domain = urlparse(self.url).netloc.replace("www.", "")
            except Exception:
                self.domain = ""
        # Always classify authority based on domain (default "T3" is a placeholder)
        self.authority_tier = classify_authority(self.domain)


@dataclass
class SearchResponse:
    """Response from a web search operation."""
    results: list[SearchResult] = field(default_factory=list)
    query: str = ""
    total_results: int = 0
    latency_ms: int = 0
    search_engine: str = "duckduckgo"
    error: str = ""


# ── Authority classification ──

T1_DOMAINS = {
    "gov", "edu", "who.int", "un.org", "worldbank.org", "imf.org",
    "nature.com", "science.org", "ieee.org", "acm.org", "nih.gov",
    "nasa.gov", "nist.gov", "federalreserve.gov", "ecb.europa.eu",
    "iaea.org", "iea.org", "ipcc.ch",
}

T2_DOMAINS = {
    "reuters.com", "bloomberg.com", "ft.com", "wsj.com", "nytimes.com",
    "economist.com", "bbc.com", "bbc.co.uk", "apnews.com", "theguardian.com",
    "arstechnica.com", "techcrunch.com", "wired.com", "theverge.com",
    "csis.org", "brookings.edu", "cfr.org", "rand.org", "chathamhouse.org",
    "wikipedia.org", "technologyreview.com", "world-nuclear.org", "nei.org",
    "worldnuclearreport.org", "nuclearbusiness-platform.com",
}

T5_DOMAINS = {
    "twitter.com", "x.com", "reddit.com", "facebook.com", "instagram.com",
    "tiktok.com", "youtube.com", "medium.com", "substack.com",
}


def classify_authority(domain: str) -> str:
    """Classify a domain into trust tiers."""
    if not domain:
        return "T3"
    domain_lower = domain.lower()
    for t1 in T1_DOMAINS:
        if t1 in domain_lower:
            return "T1"
    for t2 in T2_DOMAINS:
        if t2 in domain_lower:
            return "T2"
    for t5 in T5_DOMAINS:
        if t5 in domain_lower:
            return "T5"
    if any(domain_lower.endswith(ext) for ext in (".gov", ".edu", ".org", ".int")):
        return "T1"
    return "T3"


class WebSearch:
    """DuckDuckGo-powered web search with content extraction."""

    def __init__(
        self,
        max_results: int = 10,
        extract_content: bool = True,
        content_max_chars: int = 2000,
        timeout: float = 15.0,
    ):
        self.max_results = max_results
        self.extract_content = extract_content
        self.content_max_chars = content_max_chars
        self.timeout = timeout

    async def search(self, query: str, *, region: str = "wt-wt", freshness: str = "") -> SearchResponse:
        """Search the web using DuckDuckGo.

        Args:
            query: Search query string.
            region: Region code (e.g., "us-en", "wt-wt" for worldwide).
            freshness: Time filter ("d" = day, "w" = week, "m" = month, "y" = year).

        Returns:
            SearchResponse with results.
        """
        start = time.time()
        try:
            results = await self._ddg_search(query, region=region, freshness=freshness)
            latency = int((time.time() - start) * 1000)

            if self.extract_content and results:
                await self._extract_content_parallel(results[:5])

            return SearchResponse(
                results=results,
                query=query,
                total_results=len(results),
                latency_ms=latency,
            )
        except Exception as e:
            latency = int((time.time() - start) * 1000)
            logger.warning("web_search.failed", query=query[:50], error=str(e))
            return SearchResponse(query=query, latency_ms=latency, error=str(e))

    async def _ddg_search(
        self, query: str, region: str = "wt-wt", freshness: str = ""
    ) -> list[SearchResult]:
        """Execute DuckDuckGo text search (sync wrapped in asyncio)."""
        from ddgs import DDGS

        def _do_search():
            ddgs = DDGS()
            return list(ddgs.text(
                query,
                region=region,
                timelimit=freshness or None,
                max_results=self.max_results,
            ))

        ddg_results = await asyncio.to_thread(_do_search)
        results = []
        for r in ddg_results:
            results.append(SearchResult(
                title=r.get("title", ""),
                url=r.get("href", ""),
                snippet=r.get("body", ""),
                domain="",
            ))
        return results

    async def _extract_content_parallel(self, results: list[SearchResult]) -> None:
        """Extract text content from web pages in parallel."""
        async def extract_one(result: SearchResult):
            try:
                async with httpx.AsyncClient(
                    timeout=self.timeout,
                    follow_redirects=True,
                    headers={"User-Agent": "Mozilla/5.0 (compatible; IntelBot/3.0)"},
                ) as client:
                    resp = await client.get(result.url)
                    if resp.status_code == 200:
                        result.content = _extract_text(resp.text, self.content_max_chars)
            except Exception:
                pass  # Content extraction is best-effort

        await asyncio.gather(
            *[extract_one(r) for r in results],
            return_exceptions=True,
        )


def _extract_text(html: str, max_chars: int = 2000) -> str:
    """Extract readable text from HTML, stripping scripts/styles/nav."""
    # Remove script, style, nav, footer elements
    text = re.sub(r'<(script|style|nav|footer|header|aside)[^>]*>.*?</\1>', '', html, flags=re.DOTALL | re.IGNORECASE)
    # Remove HTML tags
    text = re.sub(r'<[^>]+>', ' ', text)
    # Remove entities
    text = re.sub(r'&(?:nbsp|amp|lt|gt|quot|#\d+);', ' ', text)
    # Collapse whitespace
    text = re.sub(r'\s+', ' ', text).strip()
    # Truncate
    if len(text) > max_chars:
        text = text[:max_chars] + "..."
    return text


# ── Convenience functions ──

async def search_web(query: str, **kwargs) -> SearchResponse:
    """One-shot web search convenience function."""
    engine = WebSearch(**{k: v for k, v in kwargs.items() if k in ("max_results", "extract_content", "timeout")})
    return await engine.search(query, **{k: v for k, v in kwargs.items() if k in ("region", "freshness")})


async def search_multiple(queries: list[str], **kwargs) -> list[SearchResponse]:
    """Run multiple searches in parallel and return all results."""
    engine = WebSearch(**{k: v for k, v in kwargs.items() if k in ("max_results", "extract_content", "timeout")})
    tasks = [engine.search(q) for q in queries]
    return await asyncio.gather(*tasks, return_exceptions=False)
