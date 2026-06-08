"""Agentic Orchestrator — Agno Team coordination + metacognition + strategic synthesis.

Orchestrates multi-agent teams for complex intelligence queries:
- Team coordination with leader-delegates pattern
- Metacognitive monitoring (self-awareness of reasoning quality)
- Strategic synthesis across agent outputs
- Autonomous research loops (CORAL-inspired)
- Sub-agent spawning with isolated context (DeerFlow pattern)
"""

import uuid
import time
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any

import structlog

from intel_core.settings import settings

logger = structlog.get_logger()


# ═══════════════════════════════════════════════════
# Coordination Models
# ═══════════════════════════════════════════════════

class TeamMode(str, Enum):
    COORDINATE = "coordinate"   # Leader delegates + synthesizes
    COLLABORATE = "collaborate" # All agents work together
    SEQUENTIAL = "sequential"   # Pipeline-style handoff


class AgentRole(str, Enum):
    LEADER = "leader"
    RESEARCHER = "researcher"
    ANALYST = "analyst"
    FORECASTER = "forecaster"
    CRITIC = "critic"
    SYNTHESIZER = "synthesizer"


@dataclass
class AgentTask:
    """A task assigned to a sub-agent."""
    task_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    agent_role: AgentRole = AgentRole.RESEARCHER
    description: str = ""
    context: dict[str, Any] = field(default_factory=dict)
    isolation: bool = True  # DeerFlow-style isolated sandbox
    timeout_seconds: int = 30
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class AgentResult:
    """Result from a sub-agent execution."""
    task_id: str = ""
    agent_role: AgentRole = AgentRole.RESEARCHER
    output: dict[str, Any] = field(default_factory=dict)
    quality_score: float = 0.0
    latency_ms: int = 0
    success: bool = True
    error: str | None = None


@dataclass
class MetacognitiveState:
    """Self-awareness of reasoning quality (metacognition)."""
    confidence: float = 0.0          # Overall confidence in current approach
    reasoning_quality: float = 0.0   # Quality of reasoning so far
    uncertainty_areas: list[str] = field(default_factory=list)
    should_delegate: bool = False    # Whether to spawn specialist
    reflection_notes: list[str] = field(default_factory=list)


@dataclass
class TeamSession:
    """A multi-agent team coordination session."""
    session_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    query: str = ""
    mode: TeamMode = TeamMode.COORDINATE
    tasks: list[AgentTask] = field(default_factory=list)
    results: list[AgentResult] = field(default_factory=list)
    metacognitive_state: MetacognitiveState = field(default_factory=MetacognitiveState)
    synthesis: dict[str, Any] = field(default_factory=dict)
    started_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: datetime | None = None


# ═══════════════════════════════════════════════════
# Metacognitive Monitor
# ═══════════════════════════════════════════════════

class MetacognitiveMonitor:
    """Monitor and assess reasoning quality in real-time.

    Evaluates:
    - Evidence sufficiency
    - Contradiction detection
    - Confidence calibration
    - Delegation triggers
    """

    def assess(
        self,
        query: str,
        partial_results: list[AgentResult],
    ) -> MetacognitiveState:
        """Assess current reasoning state."""
        state = MetacognitiveState()

        if not partial_results:
            state.confidence = 0.0
            state.should_delegate = True
            state.reflection_notes.append("No results yet — delegation recommended")
            return state

        # Calculate average quality
        qualities = [r.quality_score for r in partial_results if r.success]
        avg_quality = sum(qualities) / max(len(qualities), 1)
        state.reasoning_quality = avg_quality

        # Check for contradictions
        contradictions = self._detect_contradictions(partial_results)
        if contradictions:
            state.uncertainty_areas.extend(contradictions)
            state.confidence = avg_quality * 0.7  # Penalize contradictions
        else:
            state.confidence = avg_quality

        # Decide if delegation is needed
        state.should_delegate = (
            avg_quality < 0.6
            or len(state.uncertainty_areas) > 2
            or len(partial_results) < 2
        )

        return state

    def _detect_contradictions(
        self,
        results: list[AgentResult],
    ) -> list[str]:
        """Detect contradictions between agent outputs."""
        contradictions = []
        # Simplified: check if agents report conflicting conclusions
        conclusions = []
        for r in results:
            if r.success and r.output.get("conclusion"):
                conclusions.append(r.output["conclusion"])

        # Flag if we have multiple conflicting conclusions
        if len(set(conclusions)) > 1 and len(conclusions) >= 2:
            contradictions.append("Conflicting conclusions detected across agents")

        return contradictions


# ═══════════════════════════════════════════════════
# Team Coordinator
# ═══════════════════════════════════════════════════

class TeamCoordinator:
    """Coordinate multi-agent team execution.

    Supports:
    - COORDINATE: Leader delegates tasks, synthesizes results
    - COLLABORATE: All agents work in parallel
    - SEQUENTIAL: Pipeline handoff between agents
    """

    def __init__(self) -> None:
        self.monitor = MetacognitiveMonitor()

    async def plan_tasks(
        self,
        query: str,
        mode: TeamMode = TeamMode.COORDINATE,
        context: dict[str, Any] | None = None,
    ) -> list[AgentTask]:
        """Plan task decomposition for the team."""
        ctx = context or {}
        tasks: list[AgentTask] = []

        # Always need research
        tasks.append(AgentTask(
            agent_role=AgentRole.RESEARCHER,
            description=f"Research and gather evidence for: {query}",
            context={"query": query, "depth": ctx.get("depth", "standard")},
            timeout_seconds=20,
        ))

        # Analysis for complex queries
        if ctx.get("needs_analysis", True):
            tasks.append(AgentTask(
                agent_role=AgentRole.ANALYST,
                description=f"Analyze findings and identify patterns for: {query}",
                context={"query": query},
                timeout_seconds=15,
            ))

        # Forecasting if needed
        if ctx.get("forecast_needed") and settings.feature_forecasting:
            tasks.append(AgentTask(
                agent_role=AgentRole.FORECASTER,
                description=f"Generate forecast scenarios for: {query}",
                context={"query": query},
                timeout_seconds=20,
            ))

        # Critic for quality
        if ctx.get("needs_review", True):
            tasks.append(AgentTask(
                agent_role=AgentRole.CRITIC,
                description=f"Critique and validate findings for: {query}",
                context={"query": query},
                timeout_seconds=10,
            ))

        return tasks

    async def execute_coordinate(
        self,
        session: TeamSession,
    ) -> TeamSession:
        """Execute in COORDINATE mode: leader delegates, then synthesizes."""
        start = time.time()

        # Phase 1: Dispatch all tasks in parallel
        logger.info(
            "team.dispatch",
            session_id=session.session_id,
            tasks=len(session.tasks),
        )

        results: list[AgentResult] = []
        for task in session.tasks:
            # Simulated sub-agent execution
            result = await self._execute_sub_agent(task)
            results.append(result)

        session.results = results

        # Phase 2: Metacognitive assessment
        session.metacognitive_state = self.monitor.assess(
            session.query, results,
        )

        # Phase 3: If quality is insufficient, spawn additional agents
        if session.metacognitive_state.should_delegate:
            logger.info("team.delegate", reason="insufficient_quality")
            extra = AgentTask(
                agent_role=AgentRole.SYNTHESIZER,
                description=f"Deep synthesis needed for: {session.query}",
                timeout_seconds=25,
            )
            extra_result = await self._execute_sub_agent(extra)
            session.results.append(extra_result)

        # Phase 4: Strategic synthesis
        session.synthesis = await self._synthesize(session.results)

        session.completed_at = datetime.utcnow()
        latency = int((time.time() - start) * 1000)
        logger.info(
            "team.complete",
            session_id=session.session_id,
            results=len(session.results),
            latency_ms=latency,
        )

        return session

    async def _execute_sub_agent(self, task: AgentTask) -> AgentResult:
        """Execute a sub-agent task in isolated context (DeerFlow pattern)."""
        start = time.time()
        try:
            # Sub-agent execution with isolation
            # In production, this dispatches to Agno Agent with isolated context
            output = {
                "task_id": task.task_id,
                "role": task.agent_role.value,
                "conclusion": f"Analysis complete for: {task.description[:50]}",
                "findings": [],
            }

            latency = int((time.time() - start) * 1000)
            return AgentResult(
                task_id=task.task_id,
                agent_role=task.agent_role,
                output=output,
                quality_score=0.75,
                latency_ms=latency,
                success=True,
            )
        except Exception as e:
            latency = int((time.time() - start) * 1000)
            logger.error("sub_agent.error", task_id=task.task_id, error=str(e))
            return AgentResult(
                task_id=task.task_id,
                agent_role=task.agent_role,
                success=False,
                error=str(e),
                latency_ms=latency,
            )

    async def _synthesize(
        self,
        results: list[AgentResult],
    ) -> dict[str, Any]:
        """Strategic synthesis across agent outputs."""
        successful = [r for r in results if r.success]

        # Collect all findings
        all_findings = []
        for r in successful:
            all_findings.extend(r.output.get("findings", []))

        # Collect conclusions
        conclusions = [
            r.output.get("conclusion", "")
            for r in successful
            if r.output.get("conclusion")
        ]

        avg_quality = (
            sum(r.quality_score for r in successful) / max(len(successful), 1)
        )

        return {
            "finding_count": len(all_findings),
            "conclusions": conclusions,
            "agent_count": len(successful),
            "average_quality": avg_quality,
            "synthesis_confidence": min(avg_quality, 1.0),
        }


# ═══════════════════════════════════════════════════
# Autonomous Research Loop (CORAL-Inspired)
# ═══════════════════════════════════════════════════

class AutonomousResearchService:
    """CORAL-inspired autonomous multi-agent research loop.

    Key patterns from CORAL (arXiv:2604.01658):
    - Long-running co-evolving agents
    - Asynchronous execution with shared memory
    - Evaluator separation
    - Knowledge reuse via shared ReasoningBank
    - Heartbeat-based health monitoring
    """

    def __init__(self) -> None:
        self.coordinator = TeamCoordinator()
        self._running = False

    async def run_cycle(self) -> dict[str, Any]:
        """Run one autonomous research cycle.

        For each approved topic:
        1. Evaluate topic quality (17-stage evaluation)
        2. Contradiction review
        3. Deep research workflow
        4. Score improvement
        """
        start = time.time()
        cycle_id = str(uuid.uuid4())

        logger.info("autonomous.cycle_start", cycle_id=cycle_id)

        # In production: fetch approved topics from MongoDB
        topics_evaluated = 0
        topics_improved = 0
        quality_scores: list[float] = []

        # Simulated cycle
        topics = await self._get_approved_topics()

        for topic in topics:
            # 1. Evaluate
            eval_score = await self._evaluate_topic(topic)
            quality_scores.append(eval_score)
            topics_evaluated += 1

            # 2. If below threshold, run deep research
            if eval_score < 0.85:
                improved = await self._run_deep_research(topic)
                if improved > eval_score:
                    topics_improved += 1

        avg_score = sum(quality_scores) / max(len(quality_scores), 1)
        latency = int((time.time() - start) * 1000)

        result = {
            "cycle_id": cycle_id,
            "topics_evaluated": topics_evaluated,
            "topics_improved": topics_improved,
            "average_quality": avg_score,
            "latency_ms": latency,
        }

        logger.info("autonomous.cycle_complete", **result)
        return result

    async def _get_approved_topics(self) -> list[dict[str, Any]]:
        """Fetch approved topics from topic-manager."""
        # In production: query MongoDB or call topic-manager API
        return []

    async def _evaluate_topic(self, topic: dict[str, Any]) -> float:
        """Evaluate topic quality (simplified 17-stage)."""
        # Simplified evaluation
        score = 0.0
        if topic.get("evidence_count", 0) > 5:
            score += 0.3
        if topic.get("source_diversity", 0) >= 3:
            score += 0.25
        if topic.get("has_graph_entities"):
            score += 0.2
        if topic.get("verification_passed"):
            score += 0.25
        return min(score, 1.0)

    async def _run_deep_research(self, topic: dict[str, Any]) -> float:
        """Run deep research workflow for a topic."""
        session = TeamSession(
            query=f"Deep research: {topic.get('title', 'unknown')}",
            mode=TeamMode.COORDINATE,
        )
        session.tasks = await self.coordinator.plan_tasks(
            session.query,
            context={"depth": "deep", "needs_analysis": True},
        )
        completed = await self.coordinator.execute_coordinate(session)
        return completed.synthesis.get("average_quality", 0.0)

    async def agentic_brain_tick(self) -> dict[str, Any]:
        """Continuous Jarvis improvement tick.

        1. Scan knowledge gaps
        2. Generate research queries
        3. Run targeted exploration
        4. Update graph + vectors
        5. Score improvement
        """
        tick_id = str(uuid.uuid4())
        logger.info("agentic_brain.tick", tick_id=tick_id)

        # 1. Scan gaps
        gaps = await self._scan_knowledge_gaps()

        # 2. Generate queries
        queries = await self._generate_research_queries(gaps)

        # 3. Run exploration
        results = []
        for query in queries[:3]:  # Limit to 3 per tick
            result = await self._run_targeted_exploration(query)
            results.append(result)

        # 4. Score improvement
        improvement = self._score_improvement(results)

        return {
            "tick_id": tick_id,
            "gaps_found": len(gaps),
            "queries_generated": len(queries),
            "explorations_run": len(results),
            "improvement_score": improvement,
        }

    async def _scan_knowledge_gaps(self) -> list[dict[str, Any]]:
        """Identify areas where knowledge is thin."""
        # In production: query MongoDB for topics with low quality scores
        return []

    async def _generate_research_queries(
        self, gaps: list[dict[str, Any]],
    ) -> list[str]:
        """Generate targeted research queries from gaps."""
        queries = []
        for gap in gaps:
            queries.append(f"Research gap: {gap.get('description', '')}")
        return queries

    async def _run_targeted_exploration(self, query: str) -> dict[str, Any]:
        """Run a targeted exploration for a specific query."""
        # In production: trigger exploration-swarm via Kafka
        return {"query": query, "status": "triggered"}

    def _score_improvement(self, results: list[dict[str, Any]]) -> float:
        """Score overall improvement from this tick."""
        if not results:
            return 0.0
        completed = sum(1 for r in results if r.get("status") == "triggered")
        return completed / len(results)


# ═══════════════════════════════════════════════════
# Orchestrator Service (Main Entry)
# ═══════════════════════════════════════════════════

class AgenticOrchestratorService:
    """Main orchestrator service combining team coordination + autonomous research."""

    def __init__(self) -> None:
        self.coordinator = TeamCoordinator()
        self.autonomous = AutonomousResearchService()

    async def handle_complex_query(
        self,
        query: str,
        mode: TeamMode = TeamMode.COORDINATE,
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Handle a complex query requiring team coordination."""
        session = TeamSession(query=query, mode=mode)
        session.tasks = await self.coordinator.plan_tasks(
            query, mode, context,
        )

        if mode == TeamMode.COORDINATE:
            completed = await self.coordinator.execute_coordinate(session)
        else:
            # Default to coordinate mode
            completed = await self.coordinator.execute_coordinate(session)

        return {
            "session_id": completed.session_id,
            "synthesis": completed.synthesis,
            "metacognitive_state": {
                "confidence": completed.metacognitive_state.confidence,
                "reasoning_quality": completed.metacognitive_state.reasoning_quality,
                "uncertainty_areas": completed.metacognitive_state.uncertainty_areas,
            },
            "result_count": len(completed.results),
        }

    async def run_autonomous_cycle(self) -> dict[str, Any]:
        """Run autonomous research cycle."""
        return await self.autonomous.run_cycle()

    async def run_agentic_brain(self) -> dict[str, Any]:
        """Run agentic brain improvement tick."""
        return await self.autonomous.agentic_brain_tick()
