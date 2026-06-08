"""LLM model builders for Audarai/Qwen."""

from __future__ import annotations

from functools import lru_cache


@lru_cache
def build_openai_chat_model(
    temperature: float | None = None,
    max_tokens: int | None = None,
):
    """Build an OpenAI-compatible chat model (Audarai/Qwen)."""
    from agno.models.openai import OpenAIChat
    from intel_core.settings import settings

    return OpenAIChat(
        id=settings.llm_model_name,
        api_key=settings.llm_api_key,
        base_url=settings.llm_base_url,
        temperature=temperature if temperature is not None else settings.llm_temperature,
        max_tokens=max_tokens if max_tokens is not None else settings.llm_max_tokens,
        timeout=settings.llm_timeout,
        extra_body={"chat_template_kwargs": {"enable_thinking": False}},
        role_map={"system": "system", "user": "user", "assistant": "assistant", "tool": "tool"},
    )


@lru_cache
def build_embedding_client():
    """Build an OpenAI-compatible embedding client (Audarai/Qwen3-Embedding-8B).

    Uses a dedicated embedding endpoint (https://embed.audarai.com/v1)
    separate from the chat LLM endpoint.
    """
    from openai import OpenAI
    from intel_core.settings import settings

    return OpenAI(
        base_url=settings.embedding_url,
        api_key=settings.embedding_api_key or settings.llm_api_key,
    )


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Generate embedding vectors for a list of texts.

    Uses the dedicated embedding endpoint at embed.audarai.com.
    """
    from intel_core.settings import settings

    client = build_embedding_client()
    response = client.embeddings.create(
        model=settings.embedding_model,
        input=texts,
    )
    return [item.embedding for item in response.data]


async def embed_texts_async(texts: list[str]) -> list[list[float]]:
    """Async wrapper for embed_texts."""
    import asyncio
    return await asyncio.to_thread(embed_texts, texts)


def get_embedding_dimensions() -> int:
    """Get embedding vector dimensions."""
    from intel_core.settings import settings
    return settings.embedding_dimensions
