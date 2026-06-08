"""Runtime models — workers, circuit breakers, event streams."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class WorkerQueueRecord:
    """Worker queue registration record."""
    queue_name: str
    pool_name: str
    status: str = "active"
    active_tasks: int = 0
    pending_tasks: int = 0
    completed_tasks: int = 0
    failed_tasks: int = 0
    last_heartbeat: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class WorkerQueueJob:
    """A job in a worker queue."""
    job_id: str
    queue_name: str
    task_name: str
    payload: dict[str, str] = field(default_factory=dict)
    status: str = "pending"
    retries: int = 0
    max_retries: int = 3
    created_at: datetime = field(default_factory=datetime.utcnow)
    started_at: datetime | None = None
    completed_at: datetime | None = None
    error: str = ""


@dataclass(frozen=True)
class BreakerRecord:
    """Circuit breaker state record (v2 pattern).

    TTL=300s, trips on dependency failures, auto-resets.
    """
    breaker_name: str
    state: str = "closed"  # "closed", "open", "half-open"
    failure_count: int = 0
    success_count: int = 0
    last_failure_at: datetime | None = None
    last_success_at: datetime | None = None
    ttl_seconds: int = 300
    tripped_at: datetime | None = None

    @property
    def is_open(self) -> bool:
        if self.state != "open":
            return False
        if self.tripped_at is None:
            return True
        elapsed = (datetime.utcnow() - self.tripped_at).total_seconds()
        return elapsed < self.ttl_seconds


@dataclass(frozen=True)
class EventStreamTopic:
    """Kafka event stream topic registration."""
    topic_name: str
    partitions: int = 3
    replication_factor: int = 1
    retention_ms: int = 7 * 24 * 3600 * 1000  # 7 days
    schema_version: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class EventStreamConsumer:
    """Kafka consumer group registration."""
    consumer_group: str
    topic_name: str
    status: str = "active"
    lag: int = 0
    last_poll_at: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class CoordinationLock:
    """Distributed lock for coordination (v2 pattern).

    Used for principal_context, hot_routing_hint with TTL.
    """
    lock_key: str
    holder_id: str
    ttl_seconds: int = 30
    acquired_at: datetime = field(default_factory=datetime.utcnow)

    @property
    def is_expired(self) -> bool:
        elapsed = (datetime.utcnow() - self.acquired_at).total_seconds()
        return elapsed > self.ttl_seconds
