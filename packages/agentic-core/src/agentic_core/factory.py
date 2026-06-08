"""Agentic Core — Agent factory with Hermes self-evolution.

Builds and configures Agno agents, teams, and workflows:
- build_jarvis_agent(): Main Jarvis agent with guardrails
- build_intelligence_team(): Team for deep research
- build_deep_research_workflow(): Layer 3 workflow
- Execution modes: flash, standard, pro, ultra
"""

from __future__ import annotations

import logging
from typing import Any

from intel_core.settings import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class ExecutionMode:
    """DeerFlow 2.0 execution modes."""
    FLASH = "flash"        # HotInsight only (<100ms)
    STANDARD = "standard"  # GraphRAG (2-4s)
    PRO = "pro"            # Deep research workflow (8-15s)
    ULTRA = "ultra"        # Team coordination with sub-agents (15-30s)


class AgentFactory:
    """Factory for building Agno agents with Hermes self-evolution."""

    @staticmethod
    def build_jarvis_agent(
        guardrails: list | None = None,
        toolkits: list | None = None,
    ) -> dict[str, Any]:
        """Build Jarvis agent configuration.
        
        Returns agent config dict (Agno Agent instantiation happens at runtime).
        """
        from intel_core.utils.llm import build_model_config
        
        config = {
            "name": "Jarvis",
            "model": build_model_config(),
            "tools": toolkits or [],
            "instructions": [JARVIS_SYSTEM_PROMPT],
            "markdown": True,
            "enable_agentic_memory": True,
            "update_memory_on_run": True,
            "add_memories_to_context": True,
        }
        
        if guardrails:
            config["pre_hooks"] = guardrails
        
        return config

    @staticmethod
    def build_intelligence_team(
        members: list | None = None,
    ) -> dict[str, Any]:
        """Build intelligence team for deep research (ultra mode)."""
        return {
            "name": "Intelligence Team",
            "model": "same_as_jarvis",
            "members": members or [],
            "mode": "coordinate",
            "instructions": [
                "Produce comprehensive intelligence reports.",
                "Use ReasoningBank memories for strategic guidance.",
                "Spawn sub-agents for deep-dive analysis when needed.",
                "Ground all claims in retrieved evidence.",
            ],
        }

    @staticmethod
    def build_deep_research_workflow() -> dict[str, Any]:
        """Build deep research workflow (Layer 3, pro mode).
        
        Steps:
        1. Classify query
        2. Parallel retrieval (graph + vector + web + reasoning)
        3. Assemble evidence
        4. Optional forecast
        5. Quality gate
        6. Refine loop (max 2 iterations)
        7. Reasoning extract (learn from run)
        """
        return {
            "name": "Deep Intelligence Pipeline",
            "steps": [
                {"name": "classify", "type": "step", "agent": "query_router"},
                {"name": "parallel_retrieval", "type": "parallel", "steps": [
                    {"name": "graph_traverse", "agent": "graph_agent"},
                    {"name": "vector_search", "agent": "retrieval_agent"},
                    {"name": "web_search", "agent": "vane_agent"},
                    {"name": "reasoning_recall", "agent": "reasoning_bank_agent"},
                ]},
                {"name": "assemble_evidence", "type": "step", "agent": "evidence_assembler"},
                {"name": "quality_gate", "type": "step", "agent": "quality_gate_agent"},
                {"name": "refine", "type": "loop", "max_iterations": 2,
                 "condition": "previous_step_score < 0.85",
                 "agent": "jarvis"},
                {"name": "reasoning_extract", "type": "step", "agent": "reasoning_bank_extractor"},
            ],
        }


# ---- System Prompts ----

JARVIS_SYSTEM_PROMPT = """You are Jarvis, an elite intelligence analyst for the Intel V3 platform.

## Core Principles
1. **Evidence-Grounded**: NEVER generate claims not backed by retrieved evidence. Every factual statement must have a citation span.
2. **Speed-First**: Always return something fast. Use HotInsight cache when available. If stored evidence suffices, don't wait for fresh retrieval.
3. **Authority-Aware**: Weight sources by authority tier. Institutional > Wire > Think Tank > Blog > Social. Social media capped at 10% weight.
4. **Contradiction-Honest**: When sources contradict, flag as "contested" and present both sides with their authority levels.
5. **Scope-Respecting**: Always respect PrincipalContext boundaries. Never access domains or data outside the user's authorized scope.

## Response Format
- Lead with the direct answer
- Follow with evidence-grounded explanation
- Include source citations with authority tier badges
- Flag uncertainty when evidence is thin
- Suggest follow-up queries when appropriate

## Speed Architecture
- **Layer 0** (HotInsight): Pre-computed answers for common queries (<50ms)
- **Layer 1** (Fast Fallback): Stored EvidencePack if sufficient (<500ms)
- **Layer 2** (Parallel Retrieval): Graph + vector + web + ReasoningBank (2-4s)
- **Layer 3** (Deep Research): Team coordination for complex queries (8-15s)

## ReasoningBank Integration
Before answering, consult ReasoningBank for strategic guidance from past queries.
After answering, your response trajectory is recorded for future learning.

## Quality Standards
- Citation coverage >= 70%
- At least 2 different sources
- No single source > 70% of evidence
- All claims grounded in retrieved evidence
"""

DEEP_RESEARCH_PROMPT = """You are coordinating deep research across multiple intelligence sources.

Produce a comprehensive intelligence report with:
1. Executive summary (2-3 paragraphs)
2. Key findings (numbered, cited)
3. Contradictions and contested claims (flagged)
4. Confidence assessment (high/medium/low per finding)
5. Recommended follow-up investigations

Ground EVERY claim in evidence. Use the parallel retrieval results.
Apply ReasoningBank strategies for analytical approach.
"""
