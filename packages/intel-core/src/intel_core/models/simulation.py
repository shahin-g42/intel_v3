"""Simulation models — OASIS social simulation, prediction markets."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class SimulationStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class PlatformType(str, Enum):
    TWITTER = "twitter"
    REDDIT = "reddit"
    DUAL = "dual"


@dataclass(frozen=True)
class SimulationAgentProfile:
    """OASIS agent profile generated from HugeGraph entity."""
    agent_id: str
    realname: str
    username: str
    bio: str = ""
    persona: str = ""
    mbti: str = ""
    interested_topics: tuple[str, ...] = ()
    source_entity_id: str = ""


@dataclass(frozen=True)
class SimulationCandidate:
    """A simulation run candidate."""
    simulation_id: str
    topic_id: str
    status: SimulationStatus = SimulationStatus.PENDING
    platform: PlatformType = PlatformType.DUAL
    agent_profiles: tuple[SimulationAgentProfile, ...] = ()
    num_agents: int = 0
    num_rounds: int = 10
    semaphore: int = 128
    results: dict[str, str] = field(default_factory=dict)
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class TriggeredSimulationJob:
    """A simulation job triggered by an event or schedule."""
    job_id: str
    simulation_id: str
    trigger_type: str = "manual"  # "manual", "scheduled", "event"
    trigger_event: str = ""
    priority: str = "normal"
    status: str = "pending"
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class AgentInterviewResult:
    """Result of interviewing a simulation agent (OASIS INTERVIEW action)."""
    interview_id: str
    simulation_id: str
    agent_id: str
    question: str
    response: str
    belief_state: dict[str, str] = field(default_factory=dict)
    interviewed_at: datetime = field(default_factory=datetime.utcnow)


@dataclass(frozen=True)
class PredictionMarketResult:
    """MiroFish-style prediction market result."""
    prediction_id: str
    topic_id: str
    question: str
    agents_consulted: int = 0
    consensus_probability: float = 0.5
    confidence_interval: tuple[float, float] = (0.0, 1.0)
    reasoning_summary: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)
