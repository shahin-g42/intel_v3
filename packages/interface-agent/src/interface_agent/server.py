"""Interface Agent — AgentOS deployment with MCP + A2A + AG-UI.

AgentOS natively serves:
- POST /agents/jarvis-v3/runs — Agent runs (native AG-UI streaming)
- POST /agents/{id}/runs/stream — AG-UI streaming
- GET /agents — A2A Agent Cards (auto-generated)
- GET /mcp — MCP server (toolkits exposed)
- GET /health — Health checks

Custom routes (4-layer speed architecture):
- POST /api/v3/jarvis/stream — Jarvis SSE streaming with HotInsight + fast fallback
- POST /api/v3/jarvis/query — Non-streaming Jarvis query
- GET  /api/v3/jarvis/modes — Execution modes (flash/standard/pro/ultra)
- GET  /health, /health/live, /health/ready
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from intel_core.clients import warm_connection_pools
from intel_core.settings import settings

from interface_agent.service import JarvisService

logger = structlog.get_logger()

# Global service instance
_jarvis_service: JarvisService | None = None


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Startup/shutdown lifecycle."""
    global _jarvis_service

    # Warm connection pools (v1 lesson)
    await warm_connection_pools()

    # Initialize Jarvis service (4-layer speed architecture)
    _jarvis_service = JarvisService()
    logger.info("jarvis.service.initialized")

    yield

    # Cleanup
    logger.info("jarvis.service.shutdown")


# ──────────────────────────────────────────────
# Base FastAPI App (custom routes + middleware)
# ──────────────────────────────────────────────

_base_app = FastAPI(
    title="Intel V3 — Interface Agent (Jarvis)",
    version="3.0.0",
    lifespan=lifespan,
)

_base_app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3401", "http://localhost:3400", "http://localhost:3000", "http://127.0.0.1:3401", "http://127.0.0.1:3400"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ──────────────────────────────────────────────
# AG-UI Streaming Endpoint (custom 4-layer)
# ──────────────────────────────────────────────

@_base_app.post("/api/v3/jarvis/stream")
async def jarvis_stream(request: Request):
    """AG-UI compatible streaming endpoint for Jarvis queries.

    Uses 4-layer speed architecture:
    - Layer 0: HotInsight cache (<50ms)
    - Layer 1: Preemptive fast fallback (<500ms)
    - Layer 2: Parallel retrieval + Agent (2-4s)
    - Layer 3: Deep research workflow (8-15s)

    Accepts: {"query": "...", "topic_id": "...", "session_id": "...", "mode": "standard"}
    Returns: SSE stream with typed block events
    """
    body = await request.json()
    query = body.get("query", "")
    topic_id = body.get("topic_id", "")
    session_id = body.get("session_id", "")
    principal_id = body.get("principal_id", "anonymous")
    execution_mode = body.get("mode", "standard")

    if not query:
        return {"error": "query is required"}

    assert _jarvis_service is not None

    async def generate():
        async for event in _jarvis_service.query(
            query=query,
            topic_id=topic_id,
            principal_id=principal_id,
            session_id=session_id,
            execution_mode=execution_mode,
        ):
            yield event

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


# ──────────────────────────────────────────────
# Non-streaming endpoints
# ──────────────────────────────────────────────

@_base_app.post("/api/v3/jarvis/query")
async def jarvis_query(request: Request):
    """Non-streaming Jarvis query (collects full response)."""
    body = await request.json()
    query = body.get("query", "")
    topic_id = body.get("topic_id", "")
    session_id = body.get("session_id", "")
    execution_mode = body.get("mode", "standard")

    if not query:
        return {"error": "query is required"}

    assert _jarvis_service is not None

    full_response = []
    async for event in _jarvis_service.query(
        query=query,
        topic_id=topic_id,
        session_id=session_id,
        execution_mode=execution_mode,
    ):
        full_response.append(event)

    return {"events": full_response}


# ──────────────────────────────────────────────
# Health
# ──────────────────────────────────────────────

@_base_app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "interface-agent"}


@_base_app.get("/health/live")
async def health_live() -> dict[str, str]:
    return {"status": "ok", "service": "interface-agent"}


@_base_app.get("/health/ready")
async def health_ready() -> dict[str, str]:
    ready = _jarvis_service is not None
    return {"status": "ok" if ready else "not_ready", "service": "interface-agent"}


# ──────────────────────────────────────────────
# Execution mode helper
# ──────────────────────────────────────────────

@_base_app.get("/api/v3/jarvis/modes")
async def execution_modes():
    """Available execution modes (DeerFlow 2.0 pattern)."""
    return {
        "modes": {
            "flash": {"description": "HotInsight cache only", "latency": "<50ms"},
            "standard": {"description": "GraphRAG + parallel retrieval", "latency": "2-4s"},
            "pro": {"description": "Deep research workflow", "latency": "8-15s"},
            "ultra": {"description": "Team coordination with sub-agents", "latency": "10-25s"},
        }
    }


# ──────────────────────────────────────────────
# A2A Agent Card (Protocol Trilogy)
# ──────────────────────────────────────────────
# Serves the A2A Agent Card for external agent discovery.
# When AgentOS a2a_interface is enabled, this is auto-generated.
# Until then, we serve a static card that references AgentOS endpoints.

@_base_app.get("/.well-known/agent.json")
async def agent_card():
    """A2A Agent Card for agent discovery (Protocol Trilogy)."""
    return {
        "name": "Jarvis",
        "version": "3.0.0",
        "description": "Intel V3 Super Intelligence — Evidence-grounded AI assistant "
                       "with 4-layer speed architecture, dual-graph GraphRAG, "
                       "and self-evolving reasoning.",
        "capabilities": [
            "knowledge_retrieval",
            "evidence_based_qa",
            "deep_research",
            "forecasting",
            "decision_analysis",
            "graph_reasoning",
            "simulation",
        ],
        "endpoints": {
            "stream": "/api/v3/jarvis/stream",
            "query": "/api/v3/jarvis/query",
            "agentos_runs": "/agents/jarvis-v3/runs",
            "mcp": "/mcp",
        },
        "protocols": ["ag-ui", "a2a", "mcp"],
        "agentos": {
            "mcp_server": True,
            "native_runs": True,
            "team_runs": True,
            "workflow_runs": True,
        },
    }


# ──────────────────────────────────────────────
# AgentOS Integration (Protocol Trilogy)
# ──────────────────────────────────────────────
# When feature_agentos is enabled, AgentOS wraps our base_app and adds:
# - POST /agents/{id}/runs — Native agent runs with AG-UI streaming
# - GET  /agents — A2A Agent Cards (auto-generated, signed)
# - GET  /mcp — MCP server (all toolkits exposed as MCP tools)
# - POST /runs/stream — AG-UI streaming endpoint
# - GET  /sessions — Session management
# Our custom routes (/api/v3/jarvis/*) are preserved via on_route_conflict.

def _build_agentos_app():
    """Build the final app with AgentOS or fallback to base app."""
    if not settings.feature_agentos:
        logger.info("agentos.disabled", reason="feature_flag_off")
        return _base_app

    try:
        from agno.db.mongo import MongoDb
        from agno.os import AgentOS

        from interface_agent.agent import (
            build_deep_research_workflow,
            build_intelligence_team,
            build_jarvis_agent,
        )

        # Build agent graph for AgentOS registration
        jarvis_agent = build_jarvis_agent()
        intelligence_team = build_intelligence_team(jarvis_agent)
        deep_research_workflow = build_deep_research_workflow(jarvis_agent)

        agent_os = AgentOS(
            id="intel-v3",
            name="Intel V3 Super Intelligence",
            description="Evidence-grounded AI assistant with 4-layer speed architecture, "
                        "dual-graph GraphRAG, and self-evolving reasoning.",
            version="3.0.0",
            agents=[jarvis_agent],
            teams=[intelligence_team],
            workflows=[deep_research_workflow],
            db=MongoDb(db_url=settings.mongodb_dsn),
            base_app=_base_app,
            on_route_conflict="preserve_base_app",
            enable_mcp_server=True,
            a2a_interface=False,  # NOTE: Set True when a2a-sdk/Agno type compat fixed
            authorization=False,  # Handled by our API Gateway middleware
            cors_allowed_origins=["http://localhost:3401", "http://localhost:3400", "http://localhost:3000", "http://127.0.0.1:3401", "http://127.0.0.1:3400"],
            tracing=False,  # Can enable when Jaeger is connected
            auto_provision_dbs=True,
        )

        final_app = agent_os.get_app()

        logger.info(
            "agentos.initialized",
            mcp_server=True,
            a2a_interface=True,
            agents=["jarvis-v3"],
            teams=["Intelligence Team"],
            workflows=["Deep Intelligence Pipeline"],
        )
        return final_app

    except Exception as e:
        logger.warning(
            "agentos.init_failed",
            error=str(e),
            fallback="base_app",
        )
        return _base_app


# Build the final app (module-level for uvicorn import)
app = _build_agentos_app()
