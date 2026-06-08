"""SkillRegistry — Skill catalog for MCP-Zero discovery (DeerFlow + MemSkill patterns).

Supports:
- Progressive loading: Skills loaded only when needed (context-efficient)
- Skill evolution: Agents create, patch, and evolve skills
- MCP-Zero 2-stage semantic search for active tool discovery
- Skill-conditioned generation (MemSkill span-level pattern)
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

import structlog

logger = structlog.get_logger()


@dataclass
class SkillEntry:
    """A registered skill in the catalog."""
    skill_id: str
    name: str
    description: str
    version: str = "1.0"
    trigger_signatures: list[str] = field(default_factory=list)
    tool_references: list[str] = field(default_factory=list)
    workflow_steps: list[str] = field(default_factory=list)
    best_practices: list[str] = field(default_factory=list)
    success_metrics: list[str] = field(default_factory=list)
    created_by: str = "system"  # "system" | "agent:{id}" | "human:{id}"
    evolution_history: list[str] = field(default_factory=list)
    loaded: bool = False
    load_count: int = 0
    last_used_at: datetime | None = None
    created_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict[str, Any]:
        return {
            "skill_id": self.skill_id,
            "name": self.name,
            "description": self.description,
            "version": self.version,
            "trigger_signatures": self.trigger_signatures,
            "tool_references": self.tool_references,
            "workflow_steps": self.workflow_steps,
            "best_practices": self.best_practices,
            "loaded": self.loaded,
            "load_count": self.load_count,
            "created_by": self.created_by,
        }


class SkillRegistry:
    """Skill catalog indexed by capability description.

    Supports MCP-Zero-style active tool discovery:
    1. Agent identifies capability gap
    2. 2-stage semantic search against skill descriptions
    3. Load only needed skills (progressive loading)
    4. Skills evolve via agent patches and creation
    """

    def __init__(self) -> None:
        self._skills: dict[str, SkillEntry] = {}
        self._register_builtin_skills()

    def _register_builtin_skills(self) -> None:
        """Register built-in skills with full metadata."""
        builtins = [
            (
                "research", "Deep web research and analysis",
                ["research", "investigate", "analyze", "find"],
                ["vane_search", "vane_deep_research", "searxng_search"],
                ["Define research scope", "Search multiple sources", "Cross-reference findings", "Synthesize evidence"],
                ["Always verify sources", "Prefer tier 1-2 sources"],
            ),
            (
                "forecasting", "Prediction and forecasting with Brier scoring",
                ["predict", "forecast", "probability", "scenario"],
                ["forecasting_engine", "graph_rag"],
                ["Define outcomes", "Assign probabilities", "Run scenarios", "Calibrate with Brier score"],
                ["Use base rates", "Consider multiple scenarios"],
            ),
            (
                "decision-analysis", "Structured decision analysis",
                ["decide", "compare options", "tradeoffs", "decision"],
                ["graph_rag", "governance"],
                ["Frame decision", "List options", "Evaluate tradeoffs", "Draft recommendation"],
                ["Consider risk register", "Document dissent"],
            ),
            (
                "graph-exploration", "Knowledge graph exploration",
                ["graph", "entities", "relationships", "knowledge graph"],
                ["graph_rag", "hugegraph", "falkordb"],
                ["Identify entity types", "Traverse relationships", "Find patterns", "Project hot insight"],
                ["Use dual-path: HugeGraph canonical + FalkorDB hot"],
            ),
            (
                "verification", "Claim verification and fact-checking",
                ["verify", "fact-check", "validate", "calibrate"],
                ["verification_service", "graph_rag"],
                ["Extract claims", "Check sources", "Cross-reference", "Score confidence"],
                ["Higher tier sources override lower", "Flag contradictions"],
            ),
            (
                "report-generation", "Comprehensive report generation",
                ["report", "briefing", "summary", "document"],
                ["rich_response", "graph_rag", "vane"],
                ["Outline structure", "Gather evidence", "Draft sections", "Compile with citations"],
                ["Use Vane-style blocks", "Ensure citation coverage >= 0.7"],
            ),
            (
                "simulation", "Social simulation and modeling (OASIS)",
                ["simulate", "model", "scenario", "social simulation"],
                ["oasis", "graph_rag"],
                ["Generate agent profiles", "Setup environments", "Run simulation", "Extract insights"],
                ["Use dual-platform: Twitter + Reddit", "Limit agent count for dev"],
            ),
        ]
        for skill_id, desc, triggers, tools, steps, practices in builtins:
            self._skills[skill_id] = SkillEntry(
                skill_id=skill_id,
                name=skill_id,
                description=desc,
                trigger_signatures=triggers,
                tool_references=tools,
                workflow_steps=steps,
                best_practices=practices,
            )

    def register(self, skill: SkillEntry) -> None:
        """Register a new skill."""
        self._skills[skill.skill_id] = skill
        logger.info("skill.registered", skill_id=skill.skill_id, created_by=skill.created_by)

    def discover(self, query: str, top_k: int = 3) -> list[SkillEntry]:
        """2-stage MCP-Zero semantic discovery.

        Stage 1: Keyword trigger match
        Stage 2: Description semantic overlap
        Combined scoring for ranking.
        """
        scored: list[tuple[float, SkillEntry]] = []
        query_lower = query.lower()
        query_tokens = set(query_lower.split())

        for skill in self._skills.values():
            score = 0.0

            # Stage 1: Trigger keyword match
            for trigger in skill.trigger_signatures:
                if trigger.lower() in query_lower:
                    score += 1.5
                # Partial token match
                trigger_tokens = set(trigger.lower().split())
                overlap = len(query_tokens & trigger_tokens)
                if overlap > 0:
                    score += overlap * 0.5

            # Stage 2: Description semantic overlap
            desc_tokens = set(skill.description.lower().split())
            desc_overlap = len(query_tokens & desc_tokens)
            score += desc_overlap * 0.3

            # Boost loaded skills (already in context)
            if skill.loaded:
                score += 0.5

            if score > 0:
                scored.append((score, skill))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [s[1] for s in scored[:top_k]]

    def load_skill(self, skill_id: str) -> SkillEntry | None:
        """Progressive loading: load a skill into active context."""
        skill = self._skills.get(skill_id)
        if skill:
            skill.loaded = True
            skill.load_count += 1
            skill.last_used_at = datetime.utcnow()
            logger.debug("skill.loaded", skill_id=skill_id, load_count=skill.load_count)
        return skill

    def unload_skill(self, skill_id: str) -> None:
        """Unload a skill from active context (free context window)."""
        skill = self._skills.get(skill_id)
        if skill:
            skill.loaded = False

    def get_skill(self, skill_id: str) -> SkillEntry | None:
        """Get a specific skill by ID."""
        return self._skills.get(skill_id)

    def list_all(self) -> list[SkillEntry]:
        """List all registered skills."""
        return list(self._skills.values())

    def list_loaded(self) -> list[SkillEntry]:
        """List currently loaded skills."""
        return [s for s in self._skills.values() if s.loaded]

    def create_skill(
        self,
        name: str,
        description: str,
        created_by: str = "agent:unknown",
        trigger_signatures: list[str] | None = None,
        workflow_steps: list[str] | None = None,
        tool_references: list[str] | None = None,
    ) -> SkillEntry:
        """Create a new skill (Hermes skill_creation pattern)."""
        skill_id = name.lower().replace(" ", "-")
        skill = SkillEntry(
            skill_id=skill_id,
            name=name,
            description=description,
            created_by=created_by,
            trigger_signatures=trigger_signatures or [],
            workflow_steps=workflow_steps or [],
            tool_references=tool_references or [],
        )
        self.register(skill)
        return skill

    def patch_skill(
        self,
        skill_id: str,
        patch_description: str,
        **kwargs: Any,
    ) -> SkillEntry | None:
        """Patch an existing skill (MemSkill evolution pattern)."""
        skill = self._skills.get(skill_id)
        if not skill:
            return None

        # Apply patches
        for key, value in kwargs.items():
            if hasattr(skill, key):
                setattr(skill, key, value)

        # Record evolution
        skill.evolution_history.append(
            f"{datetime.utcnow().isoformat()}: {patch_description}"
        )
        # Bump version
        parts = skill.version.split(".")
        parts[-1] = str(int(parts[-1]) + 1)
        skill.version = ".".join(parts)

        logger.info("skill.patched", skill_id=skill_id, version=skill.version)
        return skill

    def context_budget(self, max_tokens: int = 4096) -> list[SkillEntry]:
        """Select skills that fit within context budget.

        Prioritizes by: loaded > trigger match > recency.
        Each skill costs ~200 tokens (description + workflow).
        """
        TOKENS_PER_SKILL = 200
        max_skills = max(max_tokens // TOKENS_PER_SKILL, 1)

        # Sort: loaded first, then by load_count, then by last_used
        candidates = sorted(
            self._skills.values(),
            key=lambda s: (
                0 if s.loaded else 1,
                -s.load_count,
                -(s.last_used_at.timestamp() if s.last_used_at else 0),
            ),
        )

        return candidates[:max_skills]
