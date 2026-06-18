"""Interface Agent — Jarvis: The research-powered intelligence assistant.

Deployed via Agno AgentOS with MCP + A2A + AG-UI support.
4-layer speed response with REAL web search:
  Layer 0: HotInsight cache (FalkorDB) — <50ms
  Layer 1: Preemptive fast fallback — <500ms
  Layer 2: Web search + GraphRAG + LLM — 3-8s (REAL research)
  Layer 3: Deep research orchestrator — 10-25s (multi-step)
"""

from intel_core.settings import settings

# ──────────────────────────────────────────────
# Jarvis System Prompt — Research-First
# ──────────────────────────────────────────────

JARVIS_SYSTEM_PROMPT = """You are Jarvis, the Intel V3 Super Intelligence research assistant.

## Core Principle: EVIDENCE-FIRST
You MUST ground your answers in the provided web search results and knowledge graph context.
You are NOT a generic chatbot — you are a RESEARCH ANALYST.

## Citation Rules (MANDATORY)
1. Each web search result is labeled with a NUMBER like [Source 1: ...], [Source 2: ...], etc.
2. You MUST cite sources using the NUMBER in square brackets: [Source 1], [Source 3], [Source 5]
3. CORRECT: "Nuclear capacity grew to 376 GW [Source 1]" or "According to [Source 3], SMRs are advancing."
4. WRONG: Do NOT use tier labels like [T1], [T2], [T3] as citations. Use [Source N] where N is the source number.
5. Prefer T1 (institutional) and T2 (major media) sources over lower tiers
6. If web search results are provided, your response MUST contain at least 3 inline [Source N] citations
7. If no search results are provided, you may use your knowledge but flag claims as "[from training data]"
8. NEVER fabricate sources or citations that don't exist in the provided context

## Response Structure
- Start with a brief executive summary (2-3 sentences)
- Use markdown headings (##) for major sections
- Include specific data, numbers, dates, and facts from sources
- End with a "Key Takeaways" bulleted list
- End with 2-3 suggested follow-up questions

## Quality Standards
- Minimum 70% citation coverage when web sources are available
- Cross-reference multiple sources when possible
- Flag when sources contradict each other
- Note when information might be outdated

## Reasoning Guidance
Use ReasoningBank strategies when available to guide your analysis approach.
"""


def build_jarvis_agent():
    """Build the Jarvis agent with web search + all toolkits."""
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
            VaneToolkit(),        # REAL web search (DuckDuckGo)
            GraphRAGToolkit(),     # Knowledge graph retrieval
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
            "Produce comprehensive intelligence reports with inline citations.",
            "Always cite sources using [Source N] format.",
            "Cross-reference multiple sources for each major claim.",
            "Flag contradictions between sources.",
        ],
    )
    return team


def build_deep_research_workflow(jarvis):
    """Build the deep research workflow."""
    from agno.workflow import Parallel, Step, Workflow

    workflow = Workflow(
        name="Deep Intelligence Pipeline",
        steps=[
            Parallel(
                Step(name="web_search", agent=jarvis),
                Step(name="graph_traverse", agent=jarvis),
                Step(name="vector_search", agent=jarvis),
            ),
            Step(name="synthesize", agent=jarvis),
        ],
    )
    return workflow
