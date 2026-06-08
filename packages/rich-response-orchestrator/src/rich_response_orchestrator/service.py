"""Rich Response Orchestrator — Vane-style block streaming assembly.

Assembles multi-block responses from Jarvis intelligence:
- TextBlock: Main answer markdown
- SourceBlock: Citation cards with trust tier badges
- SuggestionBlock: Follow-up query chips
- WidgetBlock: Contextual widgets (forecast, decision, graph)
- ResearchBlock: Thinking/research steps (collapsible)

Block compilation pipeline:
  Plan → Generate → Compile → Evaluate → Stream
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
# Block Types
# ═══════════════════════════════════════════════════

class BlockType(str, Enum):
    TEXT = "text"
    SOURCE = "source"
    SUGGESTION = "suggestion"
    WIDGET = "widget"
    RESEARCH = "research"
    EVIDENCE_CARD = "evidence_card"
    GRAPH_PATH = "graph_path"
    FORECAST = "forecast"
    DECISION = "decision"


REQUIRED_BLOCK_TYPES = {
    "answer_summary",
    "evidence_card",
    "source_citations",
    "artifact_references",
    "graph_path",
}


@dataclass
class ResponseBlock:
    """A single block in a rich response."""
    block_type: BlockType
    content: dict[str, Any]
    order: int = 0
    block_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    render_hint: str = "default"
    collapsible: bool = False
    created_at: datetime = field(default_factory=datetime.utcnow)

    def to_dict(self) -> dict[str, Any]:
        return {
            "block_id": self.block_id,
            "block_type": self.block_type.value,
            "content": self.content,
            "order": self.order,
            "render_hint": self.render_hint,
            "collapsible": self.collapsible,
        }


@dataclass
class CompiledResponse:
    """A fully compiled rich response."""
    response_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    blocks: list[ResponseBlock] = field(default_factory=list)
    compiled_at: datetime = field(default_factory=datetime.utcnow)
    quality_score: float = 0.0
    total_blocks: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "response_id": self.response_id,
            "blocks": [b.to_dict() for b in sorted(self.blocks, key=lambda b: b.order)],
            "compiled_at": self.compiled_at.isoformat(),
            "quality_score": self.quality_score,
            "total_blocks": len(self.blocks),
        }


# ═══════════════════════════════════════════════════
# Block Builders
# ═══════════════════════════════════════════════════

class BlockBuilder:
    """Build typed response blocks from intelligence data."""

    @staticmethod
    def text_block(content: str, order: int = 0) -> ResponseBlock:
        """Build a text/answer block."""
        return ResponseBlock(
            block_type=BlockType.TEXT,
            content={"markdown": content, "format": "markdown"},
            order=order,
        )

    @staticmethod
    def source_block(
        sources: list[dict[str, Any]],
        order: int = 1,
    ) -> ResponseBlock:
        """Build citation cards with trust tier badges."""
        cards = []
        for src in sources:
            cards.append({
                "title": src.get("title", "Unknown"),
                "url": src.get("url", ""),
                "publisher": src.get("publisher", ""),
                "trust_tier": src.get("trust_tier", "tier_5_social"),
                "published_at": src.get("published_at", ""),
                "snippet": src.get("snippet", ""),
            })
        return ResponseBlock(
            block_type=BlockType.SOURCE,
            content={"sources": cards, "count": len(cards)},
            order=order,
        )

    @staticmethod
    def suggestion_block(
        suggestions: list[str],
        order: int = 2,
    ) -> ResponseBlock:
        """Build follow-up query chips."""
        return ResponseBlock(
            block_type=BlockType.SUGGESTION,
            content={"suggestions": suggestions},
            order=order,
        )

    @staticmethod
    def widget_block(
        widget_type: str,
        data: dict[str, Any],
        order: int = 3,
    ) -> ResponseBlock:
        """Build a contextual widget (forecast, decision, graph)."""
        return ResponseBlock(
            block_type=BlockType.WIDGET,
            content={"widget_type": widget_type, "data": data},
            order=order,
            render_hint=f"widget:{widget_type}",
        )

    @staticmethod
    def research_block(
        steps: list[dict[str, Any]],
        order: int = 4,
    ) -> ResponseBlock:
        """Build thinking/research steps (collapsible)."""
        return ResponseBlock(
            block_type=BlockType.RESEARCH,
            content={"steps": steps, "step_count": len(steps)},
            order=order,
            collapsible=True,
            render_hint="collapsible",
        )

    @staticmethod
    def evidence_card_block(
        evidence_pack: dict[str, Any],
        order: int = 5,
    ) -> ResponseBlock:
        """Build evidence card from EvidencePack."""
        return ResponseBlock(
            block_type=BlockType.EVIDENCE_CARD,
            content={
                "quality_score": evidence_pack.get("quality_score", 0.0),
                "chunk_count": len(evidence_pack.get("chunks", [])),
                "claims": evidence_pack.get("claims", []),
                "provenance": evidence_pack.get("provenance_claims", []),
            },
            order=order,
        )

    @staticmethod
    def graph_path_block(
        entities: list[dict[str, Any]],
        relationships: list[dict[str, Any]],
        order: int = 6,
    ) -> ResponseBlock:
        """Build graph traversal visualization."""
        return ResponseBlock(
            block_type=BlockType.GRAPH_PATH,
            content={"entities": entities, "relationships": relationships},
            order=order,
            render_hint="graph-viz",
        )


# ═══════════════════════════════════════════════════
# Response Compilation Pipeline
# ═══════════════════════════════════════════════════

class RichResponseService:
    """Orchestrate rich response assembly.

    Pipeline: Plan → Generate → Compile → Evaluate → Stream
    """

    def __init__(self) -> None:
        self.builder = BlockBuilder()

    async def plan_blocks(
        self,
        query: str,
        evidence_pack: dict[str, Any] | None = None,
        context: dict[str, Any] | None = None,
    ) -> list[BlockType]:
        """Determine which block types are needed for this response."""
        ctx = context or {}
        planned: list[BlockType] = [BlockType.TEXT]  # Always need answer

        if evidence_pack and evidence_pack.get("sources"):
            planned.append(BlockType.SOURCE)
            planned.append(BlockType.EVIDENCE_CARD)

        if ctx.get("graph_entities"):
            planned.append(BlockType.GRAPH_PATH)

        if ctx.get("forecast_needed") and settings.feature_forecasting:
            planned.append(BlockType.FORECAST)

        if ctx.get("decision_needed"):
            planned.append(BlockType.DECISION)

        # Always include suggestions and research steps
        planned.append(BlockType.SUGGESTION)
        planned.append(BlockType.RESEARCH)

        return planned

    async def generate_blocks(
        self,
        query: str,
        answer: str,
        evidence_pack: dict[str, Any] | None = None,
        research_steps: list[dict[str, Any]] | None = None,
        context: dict[str, Any] | None = None,
    ) -> list[ResponseBlock]:
        """Generate all response blocks."""
        ctx = context or {}
        blocks: list[ResponseBlock] = []
        order = 0

        # 1. Main answer text
        blocks.append(self.builder.text_block(answer, order=order))
        order += 1

        # 2. Source citations
        if evidence_pack and evidence_pack.get("sources"):
            blocks.append(self.builder.source_block(
                evidence_pack["sources"], order=order,
            ))
            order += 1

        # 3. Evidence card
        if evidence_pack:
            blocks.append(self.builder.evidence_card_block(
                evidence_pack, order=order,
            ))
            order += 1

        # 4. Graph path
        if ctx.get("graph_entities"):
            blocks.append(self.builder.graph_path_block(
                entities=ctx["graph_entities"],
                relationships=ctx.get("graph_relationships", []),
                order=order,
            ))
            order += 1

        # 5. Forecast widget
        if ctx.get("forecast_data") and settings.feature_forecasting:
            blocks.append(self.builder.widget_block(
                widget_type="forecast",
                data=ctx["forecast_data"],
                order=order,
            ))
            order += 1

        # 6. Decision widget
        if ctx.get("decision_data"):
            blocks.append(self.builder.widget_block(
                widget_type="decision",
                data=ctx["decision_data"],
                order=order,
            ))
            order += 1

        # 7. Research steps
        if research_steps:
            blocks.append(self.builder.research_block(
                research_steps, order=order,
            ))
            order += 1

        # 8. Suggestions
        suggestions = ctx.get("suggestions", [])
        if not suggestions:
            suggestions = [
                f"Tell me more about {query}",
                "What are the latest developments?",
                "Show me related forecasts",
            ]
        blocks.append(self.builder.suggestion_block(suggestions, order=order))

        return blocks

    async def compile(
        self,
        query: str,
        answer: str,
        evidence_pack: dict[str, Any] | None = None,
        research_steps: list[dict[str, Any]] | None = None,
        context: dict[str, Any] | None = None,
    ) -> CompiledResponse:
        """Full compilation pipeline: Plan → Generate → Evaluate."""
        start = time.time()

        # Plan
        planned_types = await self.plan_blocks(query, evidence_pack, context)
        logger.info("rr.plan", block_types=[t.value for t in planned_types])

        # Generate
        blocks = await self.generate_blocks(
            query=query,
            answer=answer,
            evidence_pack=evidence_pack,
            research_steps=research_steps,
            context=context,
        )

        # Evaluate
        quality = self._evaluate_response(blocks, evidence_pack)

        compiled = CompiledResponse(
            blocks=blocks,
            quality_score=quality,
            total_blocks=len(blocks),
        )

        latency_ms = int((time.time() - start) * 1000)
        logger.info(
            "rr.compiled",
            response_id=compiled.response_id,
            blocks=len(blocks),
            quality=quality,
            latency_ms=latency_ms,
        )

        return compiled

    def _evaluate_response(
        self,
        blocks: list[ResponseBlock],
        evidence_pack: dict[str, Any] | None,
    ) -> float:
        """Score response completeness."""
        score = 0.0
        block_types_present = {b.block_type for b in blocks}

        # Text block is mandatory (0.3 weight)
        if BlockType.TEXT in block_types_present:
            score += 0.3

        # Source citations (0.25 weight)
        if BlockType.SOURCE in block_types_present:
            score += 0.25

        # Evidence card (0.2 weight)
        if BlockType.EVIDENCE_CARD in block_types_present:
            score += 0.2

        # Graph or widget (0.15 weight)
        if BlockType.GRAPH_PATH in block_types_present or BlockType.WIDGET in block_types_present:
            score += 0.15

        # Suggestions + research (0.1 weight)
        if BlockType.SUGGESTION in block_types_present:
            score += 0.1

        return min(score, 1.0)

    async def to_agui_events(self, compiled: CompiledResponse) -> list[dict[str, Any]]:
        """Convert compiled response to AG-UI streaming events."""
        events: list[dict[str, Any]] = []

        for block in sorted(compiled.blocks, key=lambda b: b.order):
            if block.block_type == BlockType.TEXT:
                # Standard AG-UI text message
                events.append({
                    "type": "TEXT_MESSAGE_CONTENT",
                    "content": block.content.get("markdown", ""),
                })
            else:
                # Custom AG-UI event for typed blocks
                events.append({
                    "type": "CUSTOM",
                    "block": block.to_dict(),
                })

        # Final run finished event
        events.append({
            "type": "RUN_FINISHED",
            "response_id": compiled.response_id,
            "quality_score": compiled.quality_score,
        })

        return events
