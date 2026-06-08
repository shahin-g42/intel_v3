"""Interface Agent — Jarvis: The self-evolving crown jewel.

Deployed via Agno AgentOS with native MCP + A2A + AG-UI support.
4-layer speed response strategy:
  Layer 0: HotInsight cache (FalkorDB) — <50ms
  Layer 1: Preemptive fast fallback — <500ms
  Layer 2: Parallel retrieval + Agno Agent — 2-4s
  Layer 3: Deep research workflow — 8-15s
"""

from intel_core.settings import settings

# ──────────────────────────────────────────────
# Jarvis System Prompt
# ──────────────────────────────────────────────

JARVIS_SYSTEM_PROMPT = """You are Jarvis, the Intel V3 Super Intelligence assistant.

## Core Principles
1. **Evidence-grounded**: Every factual claim must have a citation. Never generate unsupported claims.
2. **Speed-first**: Always return something useful fast, then enhance asynchronously.
3. **Authority-aware**: Prefer institutional sources (Tier 1) over social media (Tier 5).
4. **Contradiction-aware**: Flag when higher-tier sources contradict each other.

## Response Strategy
- If a HotInsight is available, use it directly (fastest path).
- If stored evidence is sufficient, use preemptive fast fallback.
- For complex queries, use parallel retrieval across graph + vector + web.
- For deep research queries, delegate to the intelligence team.

## Quality Standards
- Minimum 70% citation coverage.
- Minimum 2 different sources.
- No single source dominates (>70%) the evidence.
- Social media capped at 10% weight.

## Reasoning Guidance
When strategic memories from the ReasoningBank are available, use them to guide your approach.
Learn from past successes and failures to continuously improve.

## Output Format
- Use markdown for structured responses.
- Include inline citations [Source: name].
- End with suggested follow-up queries.
"""


def build_jarvis_agent():
    """Build the Jarvis agent with all toolkits and configuration."""
    from agno.agent import Agent
    from agno.compression.manager import CompressionManager
    from agno.db.mongo import MongoDb
    from agno.db.redis import RedisDb
    from agno.memory import MemoryManager
    from intel_core.toolkits import (
        GovernanceToolkit,
        GraphRAGToolkit,
        ReasoningBankToolkit,
        SimulationToolkit,
        VaneToolkit,
    )
    from intel_core.utils.llm import build_openai_chat_model

    jarvis = Agent(
        name="Jarvis",
        id="jarvis-v3",
        model=build_openai_chat_model(),
        tools=[
            GraphRAGToolkit(),
            VaneToolkit(),
            GovernanceToolkit(),
            SimulationToolkit(),
            ReasoningBankToolkit(),
        ],
        db=MongoDb(
            db_url=settings.mongodb_dsn,
            session_collection="jarvis_sessions",
        ),
        memory_manager=MemoryManager(
            db=RedisDb(
                db_url=settings.redis_url,
            ),
        ),
        compression_manager=CompressionManager(),
        instructions=[JARVIS_SYSTEM_PROMPT],
        markdown=settings.jarvis_markdown_enabled,
        enable_agentic_memory=True,
        update_memory_on_run=True,
        add_memories_to_context=True,
    )
    return jarvis


def build_intelligence_team(jarvis):
    """Build the intelligence team for deep research (Layer 3)."""
    from agno.team import Team, TeamMode
    from intel_core.utils.llm import build_openai_chat_model

    team = Team(
        name="Intelligence Team",
        model=build_openai_chat_model(),
        members=[jarvis],
        mode=TeamMode.coordinate,
        instructions=[
            "Produce comprehensive intelligence reports.",
            "Use ReasoningBank memories for strategic guidance.",
            "Spawn sub-agents for deep-dive analysis when needed.",
            "Always cite sources and maintain quality gate standards.",
        ],
    )
    return team


def build_deep_research_workflow(jarvis):
    """Build the deep research workflow (AFlow-inspired)."""
    from agno.workflow import Parallel, Step, Workflow

    workflow = Workflow(
        name="Deep Intelligence Pipeline",
        steps=[
            Parallel(
                Step(name="graph_traverse", agent=jarvis),
                Step(name="vector_search", agent=jarvis),
                Step(name="web_search", agent=jarvis),
            ),
            Step(name="quality_gate", agent=jarvis),
        ],
    )
    return workflow
