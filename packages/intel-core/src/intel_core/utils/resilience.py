"""Resilience patterns — Circuit Breaker, Load Shedder (v2 pattern)."""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from typing import Any, Callable

import structlog

logger = structlog.get_logger()


@dataclass
class CircuitBreakerState:
    state: str = "closed"
    failure_count: int = 0
    success_count: int = 0
    last_failure_time: float = 0
    tripped_at: float = 0


class CircuitBreaker:
    """Circuit breaker with TTL-based auto-reset (v2 pattern).

    - closed: normal operation
    - open: failures exceeded threshold, reject calls
    - half-open: after TTL, allow one test call

    TTL=300s, trips on dependency failures, auto-resets.
    """

    def __init__(
        self,
        name: str,
        failure_threshold: int = 5,
        ttl_seconds: int = 300,
        success_threshold: int = 2,
    ) -> None:
        self.name = name
        self.failure_threshold = failure_threshold
        self.ttl_seconds = ttl_seconds
        self.success_threshold = success_threshold
        self._state = CircuitBreakerState()

    @property
    def is_open(self) -> bool:
        if self._state.state != "open":
            return False
        elapsed = time.time() - self._state.tripped_at
        if elapsed > self.ttl_seconds:
            self._state.state = "half-open"
            return False
        return True

    async def call(self, func: Callable, *args: Any, **kwargs: Any) -> Any:
        """Execute function through the circuit breaker."""
        if self.is_open:
            logger.warning("circuit_breaker.open", name=self.name)
            raise RuntimeError(f"Circuit breaker {self.name} is open")

        try:
            result = await func(*args, **kwargs)
            self._on_success()
            return result
        except Exception as e:
            self._on_failure()
            raise

    def _on_success(self) -> None:
        self._state.success_count += 1
        self._state.failure_count = 0
        if self._state.state == "half-open":
            if self._state.success_count >= self.success_threshold:
                self._state.state = "closed"
                logger.info("circuit_breaker.closed", name=self.name)

    def _on_failure(self) -> None:
        self._state.failure_count += 1
        self._state.last_failure_time = time.time()
        if self._state.failure_count >= self.failure_threshold:
            self._state.state = "open"
            self._state.tripped_at = time.time()
            logger.warning("circuit_breaker.tripped", name=self.name, failures=self._state.failure_count)


class LoadShedder:
    """Backpressure manager for API endpoints (v1 pattern).

    Rejects requests when concurrent count exceeds threshold.
    """

    def __init__(self, max_concurrent: int = 50) -> None:
        self.max_concurrent = max_concurrent
        self._semaphore = asyncio.Semaphore(max_concurrent)

    async def acquire(self) -> bool:
        """Try to acquire a slot."""
        return self._semaphore.locked() is False

    async def __aenter__(self):
        await self._semaphore.acquire()
        return self

    async def __aexit__(self, *args):
        self._semaphore.release()
