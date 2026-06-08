"""Intel V3 — Shared utilities.

- logging: Structured logging with structlog
- resilience: Circuit breakers, retry, load shedding
- streaming: ThinkTagStreamFilter, SSE helpers
- crypto: Hashing, JWT helpers
- llm: LLM model builders (Audarai/Qwen)
- trajectory: Agent interaction trajectory recorder
- skill_registry: Skill catalog for MCP-Zero discovery
- prompt_registry: Version-controlled prompt storage for self-evolution
"""

from intel_core.utils.logging import setup_logging, get_logger
from intel_core.utils.resilience import CircuitBreaker, LoadShedder
from intel_core.utils.streaming import ThinkTagStreamFilter, sse_event, sse_block
from intel_core.utils.crypto import compute_hash, verify_chain, generate_id
from intel_core.utils.llm import build_openai_chat_model, build_embedding_client, embed_texts, embed_texts_async
from intel_core.utils.trajectory import TrajectoryRecorder
from intel_core.utils.skill_registry import SkillRegistry
from intel_core.utils.prompt_registry import PromptRegistry, PromptBinding

__all__ = [
    "setup_logging",
    "get_logger",
    "CircuitBreaker",
    "LoadShedder",
    "ThinkTagStreamFilter",
    "sse_event",
    "sse_block",
    "compute_hash",
    "verify_chain",
    "generate_id",
    "build_openai_chat_model",
    "build_embedding_client",
    "embed_texts",
    "embed_texts_async",
    "TrajectoryRecorder",
    "SkillRegistry",
    "PromptRegistry",
    "PromptBinding",
]
