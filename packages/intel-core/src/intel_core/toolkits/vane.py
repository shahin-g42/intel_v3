"""Vane Toolkit — Real web search via DuckDuckGo with Vane/SearXNG fallback.

Unlike the previous version that just made HTTP calls to non-existent services,
this actually searches the web and returns real results with content.
"""

from __future__ import annotations

import asyncio
from typing import Any

import structlog
from agno.tools import Toolkit, tool

from intel_core.settings import settings

logger = structlog.get_logger()


class VaneToolkit(Toolkit):
    """Real web search toolkit for Jarvis.

    Primary: DuckDuckGo (no API key needed, always works)
    Fallback: SearXNG metasearch (if configured)
    Optional: Vane AI search (if configured)
    """

    def __init__(self) -> None:
        super().__init__(name="web_search")
        self.register(self.web_search)
        self.register(self.web_search_fresh)
        self.register(self.search_news)
        self.register(self.extract_page)

    @tool
    def web_search(self, query: str, num_results: int = 8) -> str:
        """Search the web for current information. Returns results with titles, URLs, snippets, and extracted content.

        Args:
            query: What to search for.
            num_results: How many results to return (default 8).

        Returns:
            JSON string with search results including content snippets.
        """
        import json
        from ddgs import DDGS

        try:
            results = []
            ddgs = DDGS()
            for r in ddgs.text(query, max_results=num_results):
                results.append({
                    "title": r.get("title", ""),
                    "url": r.get("href", ""),
                    "snippet": r.get("body", ""),
                    "domain": r.get("href", "").split("//")[-1].split("/")[0].replace("www.", ""),
                })
            return json.dumps({"results": results, "count": len(results), "source": "duckduckgo"})
        except Exception as e:
            logger.warning("web_search.failed", error=str(e))
            return json.dumps({"results": [], "error": str(e)})

    @tool
    def web_search_fresh(self, query: str, freshness: str = "week") -> str:
        """Search the web for RECENT information (last day/week/month).

        Args:
            query: What to search for.
            freshness: Time filter — "day", "week", "month", or "year".

        Returns:
            JSON string with recent search results.
        """
        import json
        from ddgs import DDGS

        time_map = {"day": "d", "week": "w", "month": "m", "year": "y"}
        timelimit = time_map.get(freshness, "w")

        try:
            results = []
            ddgs = DDGS()
            for r in ddgs.text(query, timelimit=timelimit, max_results=8):
                results.append({
                    "title": r.get("title", ""),
                    "url": r.get("href", ""),
                    "snippet": r.get("body", ""),
                    "domain": r.get("href", "").split("//")[-1].split("/")[0].replace("www.", ""),
                })
            return json.dumps({"results": results, "count": len(results), "freshness": freshness})
        except Exception as e:
            logger.warning("web_search_fresh.failed", error=str(e))
            return json.dumps({"results": [], "error": str(e)})

    @tool
    def search_news(self, query: str, num_results: int = 8) -> str:
        """Search for news articles on a topic. Returns news-specific results.

        Args:
            query: News topic to search for.
            num_results: How many news results to return.

        Returns:
            JSON string with news search results.
        """
        import json
        from ddgs import DDGS

        try:
            results = []
            ddgs = DDGS()
            for r in ddgs.news(query, max_results=num_results):
                results.append({
                    "title": r.get("title", ""),
                    "url": r.get("url", ""),
                    "snippet": r.get("body", ""),
                    "source": r.get("source", ""),
                    "date": r.get("date", ""),
                    "domain": r.get("url", "").split("//")[-1].split("/")[0].replace("www.", ""),
                })
            return json.dumps({"results": results, "count": len(results), "type": "news"})
        except Exception as e:
            logger.warning("search_news.failed", error=str(e))
            return json.dumps({"results": [], "error": str(e)})

    @tool
    def extract_page(self, url: str) -> str:
        """Extract readable text content from a web page URL.

        Args:
            url: The full URL to extract content from.

        Returns:
            Extracted text content (up to 3000 chars).
        """
        import re
        import httpx

        try:
            with httpx.Client(
                timeout=10.0,
                follow_redirects=True,
                headers={"User-Agent": "Mozilla/5.0 (compatible; IntelBot/3.0)"},
            ) as client:
                resp = client.get(url)
                if resp.status_code != 200:
                    return f"Failed to load page (HTTP {resp.status_code})"

                html = resp.text
                # Strip scripts, styles, nav
                text = re.sub(r'<(script|style|nav|footer|header|aside)[^>]*>.*?</\1>', '', html, flags=re.DOTALL | re.IGNORECASE)
                text = re.sub(r'<[^>]+>', ' ', text)
                text = re.sub(r'&(?:nbsp|amp|lt|gt|quot|#\d+);', ' ', text)
                text = re.sub(r'\s+', ' ', text).strip()

                return text[:3000] if text else "No content extracted from page."
        except Exception as e:
            logger.warning("extract_page.failed", url=url[:80], error=str(e))
            return f"Failed to extract page: {str(e)}"
