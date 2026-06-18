"""Intel V3 Search — Real web search + deep research orchestration."""

from intel_core.search.web_search import WebSearch, SearchResult, search_web, search_multiple
from intel_core.search.deep_research import DeepResearchEngine

__all__ = ["WebSearch", "SearchResult", "search_web", "search_multiple", "DeepResearchEngine"]
