"""Streaming utilities — ThinkTag filter, SSE helpers."""

from __future__ import annotations

import json
import re
from typing import AsyncIterator


class ThinkTagStreamFilter:
    """Filter out <think>...</think> blocks from streaming output (v1 pattern).

    Removes internal reasoning blocks from user-facing streams.
    """

    def __init__(self) -> None:
        self._buffer = ""
        self._in_think_block = False

    def filter(self, chunk: str) -> str:
        """Filter a streaming chunk."""
        self._buffer += chunk
        result = ""

        while self._buffer:
            if self._in_think_block:
                end_idx = self._buffer.find("</think>")
                if end_idx >= 0:
                    self._in_think_block = False
                    self._buffer = self._buffer[end_idx + 8:]
                else:
                    self._buffer = ""
                    break
            else:
                start_idx = self._buffer.find("<think>")
                if start_idx >= 0:
                    result += self._buffer[:start_idx]
                    self._in_think_block = True
                    self._buffer = self._buffer[start_idx + 7:]
                else:
                    result += self._buffer
                    self._buffer = ""

        return result

    def reset(self) -> None:
        self._buffer = ""
        self._in_think_block = False


def sse_event(event_type: str, data: dict | str) -> str:
    """Format a Server-Sent Event."""
    if isinstance(data, dict):
        data = json.dumps(data)
    return f"event: {event_type}\ndata: {data}\n\n"


def sse_block(block_type: str, content: dict) -> str:
    """Format an AG-UI custom block event."""
    return sse_event("block", {"type": block_type, **content})


async def filter_stream(chunks: AsyncIterator[str]) -> AsyncIterator[str]:
    """Apply ThinkTag filter to an async stream."""
    filter_ = ThinkTagStreamFilter()
    async for chunk in chunks:
        filtered = filter_.filter(chunk)
        if filtered:
            yield filtered
