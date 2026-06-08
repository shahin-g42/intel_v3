"""Vane Toolkit — Web search via Vane AI search platform + SearXNG."""

from __future__ import annotations

from typing import Any

import structlog
import httpx
from agno.tools import Toolkit

from intel_core.settings import settings

logger = structlog.get_logger()


class VaneToolkit(Toolkit):
    """Vane AI search toolkit for web research.

    Provides: vane_search, vane_deep_research, vane_image_search, vane_video_search.
    Falls back to SearXNG if Vane is unavailable.
    """

    def __init__(self) -> None:
        super().__init__(name="vane_search")
        self.register(self.vane_search)
        self.register(self.vane_deep_research)
        self.register(self.vane_image_search)
        self.register(self.vane_video_search)
        self.register(self.searxng_search)

    async def _vane_request(self, endpoint: str, payload: dict) -> dict[str, Any]:
        """Make a request to the Vane API."""
        async with httpx.AsyncClient(timeout=settings.vane_timeout) as client:
            headers = {}
            if settings.vane_api_key:
                headers["Authorization"] = f"Bearer {settings.vane_api_key}"
            resp = await client.post(
                f"{settings.vane_api_url}/{endpoint}",
                json=payload,
                headers=headers,
            )
            resp.raise_for_status()
            return resp.json()

    async def vane_search(
        self, query: str, num_results: int = 10, freshness: str = ""
    ) -> dict[str, Any]:
        """Search the web via Vane AI search.

        Args:
            query: Search query.
            num_results: Number of results to return.
            freshness: Time filter ("day", "week", "month", "year").

        Returns:
            Search results with titles, URLs, snippets.
        """
        try:
            payload = {"query": query, "num_results": num_results}
            if freshness:
                payload["freshness"] = freshness
            return await self._vane_request("search", payload)
        except Exception as e:
            logger.warning("vane_search.failed", error=str(e))
            return await self.searxng_search(query, num_results)

    async def vane_deep_research(self, query: str, depth: str = "standard") -> dict[str, Any]:
        """Deep research via Vane — comprehensive multi-source analysis.

        Args:
            query: Research query.
            depth: Research depth ("quick", "standard", "deep").

        Returns:
            Comprehensive research results.
        """
        try:
            return await self._vane_request("deep_research", {"query": query, "depth": depth})
        except Exception as e:
            logger.warning("vane_deep_research.failed", error=str(e))
            return {"results": [], "error": str(e)}

    async def vane_image_search(self, query: str, num_results: int = 5) -> dict[str, Any]:
        """Search for images via Vane.

        Args:
            query: Image search query.
            num_results: Number of images.

        Returns:
            Image results with URLs and metadata.
        """
        try:
            return await self._vane_request("image_search", {"query": query, "num_results": num_results})
        except Exception as e:
            logger.warning("vane_image_search.failed", error=str(e))
            return {"results": [], "error": str(e)}

    async def vane_video_search(self, query: str, num_results: int = 5) -> dict[str, Any]:
        """Search for videos via Vane.

        Args:
            query: Video search query.
            num_results: Number of videos.

        Returns:
            Video results with URLs and metadata.
        """
        try:
            return await self._vane_request("video_search", {"query": query, "num_results": num_results})
        except Exception as e:
            logger.warning("vane_video_search.failed", error=str(e))
            return {"results": [], "error": str(e)}

    async def searxng_search(self, query: str, num_results: int = 10) -> dict[str, Any]:
        """Fallback web search via SearXNG metasearch engine.

        Args:
            query: Search query.
            num_results: Number of results.

        Returns:
            Search results.
        """
        try:
            async with httpx.AsyncClient(timeout=settings.searxng_timeout) as client:
                resp = await client.get(
                    f"{settings.searxng_url}/search",
                    params={"q": query, "format": "json", "pageno": 1},
                )
                resp.raise_for_status()
                data = resp.json()
                results = data.get("results", [])[:num_results]
                return {"results": results, "source": "searxng"}
        except Exception as e:
            logger.warning("searxng_search.failed", error=str(e))
            return {"results": [], "error": str(e)}
