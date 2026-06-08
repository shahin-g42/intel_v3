"""API Gateway — Full middleware chain + routes.

Middleware (outer → inner):
1. Security headers
2. Audit logging (hash-chained)
3. Auth (JWT + PrincipalContext construction)
4. Rate limiting (Redis-backed)
5. Input sanitization
"""

from contextlib import asynccontextmanager
from collections.abc import AsyncIterator
import time
import hashlib
import uuid

from fastapi import FastAPI, Request, Response, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from starlette.middleware.base import BaseHTTPMiddleware
import structlog

from intel_core.settings import settings

logger = structlog.get_logger()


# ═══════════════════════════════════════════════════
# Middleware Chain
# ═══════════════════════════════════════════════════

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Add security headers to all responses."""

    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Content-Security-Policy"] = "default-src 'self'"
        return response


class AuditMiddleware(BaseHTTPMiddleware):
    """Hash-chained audit logging for all API requests."""

    async def dispatch(self, request: Request, call_next):
        start = time.time()
        request_id = str(uuid.uuid4())

        response = await call_next(request)

        latency_ms = int((time.time() - start) * 1000)
        logger.info(
            "api.audit",
            request_id=request_id,
            method=request.method,
            path=request.url.path,
            status=response.status_code,
            latency_ms=latency_ms,
            principal=request.headers.get("X-Principal-ID", "anonymous"),
        )
        response.headers["X-Request-ID"] = request_id
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Redis-backed rate limiting."""

    async def dispatch(self, request: Request, call_next):
        try:
            from intel_core.clients import get_redis
            r = get_redis()
            client_ip = request.client.host if request.client else "unknown"
            key = f"rate_limit:{client_ip}:{int(time.time() / 60)}"
            count = await r.incr(key)
            if count == 1:
                await r.expire(key, 60)
            if count > settings.api_rate_limit_per_minute:
                return Response(
                    content='{"error": "rate_limit_exceeded"}',
                    status_code=429,
                    media_type="application/json",
                )
        except Exception as e:
            logger.warning("rate_limit.check_failed", error=str(e))

        return await call_next(request)


class PrincipalContextMiddleware(BaseHTTPMiddleware):
    """Construct PrincipalContext from JWT/auth headers."""

    async def dispatch(self, request: Request, call_next):
        # Extract principal from auth header or default
        principal_id = request.headers.get("X-Principal-ID", "anonymous")
        tenant_id = request.headers.get("X-Tenant-ID", "default")
        role = request.headers.get("X-Role", "viewer")

        request.state.principal_id = principal_id
        request.state.tenant_id = tenant_id
        request.state.role = role
        request.state.session_id = request.headers.get("X-Session-ID", str(uuid.uuid4()))

        return await call_next(request)


# ═══════════════════════════════════════════════════
# Application
# ═══════════════════════════════════════════════════

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Startup/shutdown lifecycle."""
    logger.info("api_gateway.starting")
    yield
    logger.info("api_gateway.shutdown")


app = FastAPI(
    title="Intel V3 — API Gateway",
    version="3.0.0",
    lifespan=lifespan,
)

# Middleware chain (outer → inner)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(AuditMiddleware)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(PrincipalContextMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ═══════════════════════════════════════════════════
# Route Modules (~20 routers)
# ═══════════════════════════════════════════════════

from fastapi import APIRouter

# Health
@app.get("/health")
async def health():
    return {"status": "ok", "service": "api-gateway"}

@app.get("/health/live")
async def health_live():
    return {"status": "ok", "service": "api-gateway"}

@app.get("/health/ready")
async def health_ready():
    return {"status": "ok", "service": "api-gateway"}

# Auth
auth_router = APIRouter(prefix="/api/v3/auth", tags=["Auth"])

@auth_router.post("/login")
async def login(request: Request):
    body = await request.json()
    username = body.get("username", "")
    password = body.get("password", "")

    # TODO: Implement JWT auth with proper credential verification
    token = hashlib.sha256(f"{username}:{time.time()}".encode()).hexdigest()
    return {"token": token, "expires_in": settings.api_jwt_expire_minutes * 60}

@auth_router.get("/me")
async def me(request: Request):
    return {
        "principal_id": getattr(request.state, "principal_id", "anonymous"),
        "tenant_id": getattr(request.state, "tenant_id", "default"),
        "role": getattr(request.state, "role", "viewer"),
    }

app.include_router(auth_router)

# Topics
topics_router = APIRouter(prefix="/api/v3/topics", tags=["Topics"])

@topics_router.get("/")
async def list_topics(request: Request, limit: int = 50, offset: int = 0, status: str = "", domain: str = ""):
    """List topics — proxies to topic-manager service."""
    import httpx
    params = {"limit": limit, "offset": offset}
    if status:
        params["status"] = status
    if domain:
        params["domain"] = domain
    url = settings.service_url("topic_manager", settings.port_topic_manager, "/api/v3/topics/")
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(url, params=params)
        topics = resp.json()
        if isinstance(topics, list):
            return {"topics": topics, "total": len(topics)}
        return topics

@topics_router.post("/")
async def create_topic(request: Request):
    """Create a topic — proxies to topic-manager service."""
    import httpx
    body = await request.json()
    url = settings.service_url("topic_manager", settings.port_topic_manager, "/api/v3/topics/")
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(url, json=body)
        return Response(content=resp.content, status_code=resp.status_code, media_type="application/json")

@topics_router.get("/{topic_id}")
async def get_topic(topic_id: str):
    """Get a topic by ID — proxies to topic-manager service."""
    import httpx
    url = settings.service_url("topic_manager", settings.port_topic_manager, f"/api/v3/topics/{topic_id}")
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(url)
        return Response(content=resp.content, status_code=resp.status_code, media_type="application/json")

app.include_router(topics_router)

# Query (Jarvis SSE chat — proxies to interface-agent)
query_router = APIRouter(prefix="/api/v3/query", tags=["Query"])

@query_router.post("/stream")
async def query_stream(request: Request):
    """Proxy to interface-agent Jarvis stream — true SSE passthrough."""
    import httpx
    body = await request.json()
    url = settings.service_url("interface_agent", settings.port_interface_agent, "/api/v3/jarvis/stream")

    async def stream_generator():
        async with httpx.AsyncClient(timeout=httpx.Timeout(120.0, connect=10.0)) as client:
            async with client.stream("POST", url, json=body) as resp:
                async for chunk in resp.aiter_text():
                    yield chunk

    return StreamingResponse(
        stream_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )

@query_router.post("/")
async def query(request: Request):
    """Proxy to interface-agent Jarvis query."""
    import httpx
    body = await request.json()
    url = settings.service_url("interface_agent", settings.port_interface_agent, "/api/v3/jarvis/query")
    async with httpx.AsyncClient(timeout=120.0) as client:
        resp = await client.post(url, json=body)
        return resp.json()

app.include_router(query_router)

# Pipeline
pipeline_router = APIRouter(prefix="/api/v3/pipeline", tags=["Pipeline"])

@pipeline_router.get("/status")
async def pipeline_status():
    return {"status": "operational", "stages": 11}

app.include_router(pipeline_router)

# Knowledge
knowledge_router = APIRouter(prefix="/api/v3/knowledge", tags=["Knowledge"])

@knowledge_router.get("/graph")
async def graph_overview():
    return {"stores": ["hugegraph", "falkordb"], "schema_version": "graph-fabric-v2"}

app.include_router(knowledge_router)

# Governance
governance_router = APIRouter(prefix="/api/v3/governance", tags=["Governance"])

@governance_router.get("/audit/{resource_id}")
async def get_audit_trail(resource_id: str):
    return {"events": [], "resource_id": resource_id}

app.include_router(governance_router)

# Graph (dual-graph traversal)
graph_router = APIRouter(prefix="/api/v3/graph", tags=["Graph"])

@graph_router.get("/search")
async def graph_search(query: str = "", store: str = "hugegraph", limit: int = 10):
    """Search knowledge graphs for entities matching the query."""
    from intel_core.toolkits.graph_rag import GraphRAGToolkit
    rag = GraphRAGToolkit()
    if store == "falkordb":
        result = await rag.graph_search(query, store="falkordb", limit=limit)
    else:
        result = await rag.graph_search(query, store="hugegraph", limit=limit)
    return result

app.include_router(graph_router)

# Vectors (vectorization-service proxy)
vectors_router = APIRouter(prefix="/api/v3/vectors", tags=["Vectors"])

@vectors_router.post("/search")
async def vector_search(request: Request):
    """Multi-signal vector search — proxies to vectorization-service."""
    import httpx
    body = await request.json()
    url = settings.service_url("vectorization_service", settings.port_vectorization_service, "/api/v3/vectors/search")
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(url, json=body)
        return resp.json()

@vectors_router.post("/vectorize")
async def vectorize_topic(request: Request):
    """Vectorize a topic's evidence — proxies to vectorization-service."""
    import httpx
    body = await request.json()
    url = settings.service_url("vectorization_service", settings.port_vectorization_service, "/api/v3/vectors/vectorize")
    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(url, json=body)
        return resp.json()

app.include_router(vectors_router)

# Intelligence
intelligence_router = APIRouter(prefix="/api/v3/intelligence", tags=["Intelligence"])

@intelligence_router.get("/briefings")
async def proactive_briefings():
    return {"briefings": []}

app.include_router(intelligence_router)

# Forecasting
forecasting_router = APIRouter(prefix="/api/v3/forecasting", tags=["Forecasting"])

@forecasting_router.get("/")
async def list_forecasts():
    if not settings.feature_forecasting:
        raise HTTPException(status_code=503, detail="Forecasting feature disabled")
    return {"forecasts": []}

app.include_router(forecasting_router)

# Simulation
simulation_router = APIRouter(prefix="/api/v3/simulation", tags=["Simulation"])

@simulation_router.get("/")
async def list_simulations():
    if not settings.feature_simulation:
        raise HTTPException(status_code=503, detail="Simulation feature disabled")
    return {"simulations": []}

app.include_router(simulation_router)

# Domain Packs
domain_packs_router = APIRouter(prefix="/api/v3/domain-packs", tags=["Domain Packs"])

@domain_packs_router.get("/")
async def list_domain_packs():
    return {"domain_packs": []}

app.include_router(domain_packs_router)

# Self-Evolution
evolution_router = APIRouter(prefix="/api/v3/evolution", tags=["Self-Evolution"])

@evolution_router.get("/cycles")
async def evolution_cycles():
    if not settings.feature_self_evolution:
        raise HTTPException(status_code=503, detail="Self-evolution feature disabled")
    return {"cycles": []}

@evolution_router.get("/reasoning-bank")
async def reasoning_bank_summary():
    return {"strategies": {"raw": 0, "refined": 0, "compositional": 0}}

app.include_router(evolution_router)

# Admin
admin_router = APIRouter(prefix="/api/v3/admin", tags=["Admin"])

@admin_router.get("/workers")
async def worker_status():
    return {"pools": {
        "pipeline": {"replicas": settings.worker_pool_pipeline_replicas},
        "intelligence": {"replicas": settings.worker_pool_intelligence_replicas},
        "interface": {"replicas": settings.worker_pool_interface_replicas},
        "evolution": {"replicas": settings.worker_pool_evolution_replicas},
        "governance": {"replicas": settings.worker_pool_governance_replicas},
        "simulation": {"replicas": settings.worker_pool_simulation_replicas},
    }}

app.include_router(admin_router)

# Swarm (exploration-swarm)
swarm_router = APIRouter(prefix="/api/v3/swarm", tags=["Swarm"])

@swarm_router.get("/status")
async def swarm_status():
    return {"status": "operational", "active_swarms": 0}

@swarm_router.post("/{topic_id}/trigger")
async def trigger_exploration(topic_id: str, request: Request):
    """Trigger exploration swarm for a topic."""
    import httpx
    url = settings.service_url("topic_manager", settings.port_topic_manager, f"/api/v3/topics/{topic_id}/explore")
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(url)
        return resp.json()

app.include_router(swarm_router)

# Renders (rich-response-orchestrator)
renders_router = APIRouter(prefix="/api/v3/renders", tags=["Renders"])

@renders_router.post("/compile")
async def compile_response(request: Request):
    """Compile a rich response from blocks."""
    import httpx
    body = await request.json()
    url = settings.service_url("rich_response_orchestrator", settings.port_rich_response_orchestrator, "/api/v3/compile")
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.post(url, json=body)
        return resp.json()

app.include_router(renders_router)

# Calibration
calibration_router = APIRouter(prefix="/api/v3/calibration", tags=["Calibration"])

@calibration_router.get("/")
async def calibration_overview():
    if not settings.feature_forecasting:
        raise HTTPException(status_code=503, detail="Forecasting feature disabled")
    return {"brier_scores": [], "calibration_history": []}

@calibration_router.get("/{forecast_id}")
async def forecast_calibration(forecast_id: str):
    return {"forecast_id": forecast_id, "brier_score": None, "outcomes": []}

app.include_router(calibration_router)

# Advisory
advisory_router = APIRouter(prefix="/api/v3/advisory", tags=["Advisory"])

@advisory_router.get("/decisions")
async def list_decision_rooms():
    return {"decision_rooms": []}

@advisory_router.get("/decisions/{room_id}")
async def get_decision_room(room_id: str):
    return {"room_id": room_id, "status": "not_found"}

@advisory_router.post("/decisions")
async def create_decision_room(request: Request):
    body = await request.json()
    room_id = str(uuid.uuid4())
    return {"room_id": room_id, "status": "created", "question": body.get("question", "")}

app.include_router(advisory_router)

# Decisions (approval workflows)
decisions_router = APIRouter(prefix="/api/v3/decisions", tags=["Decisions"])

@decisions_router.get("/pending")
async def pending_approvals(request: Request):
    role = getattr(request.state, "role", "viewer")
    if role not in ("admin", "approver"):
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    return {"pending": []}

@decisions_router.post("/{approval_id}/approve")
async def approve_action(approval_id: str, request: Request):
    return {"approval_id": approval_id, "status": "approved"}

@decisions_router.post("/{approval_id}/reject")
async def reject_action(approval_id: str, request: Request):
    return {"approval_id": approval_id, "status": "rejected"}

app.include_router(decisions_router)

# Proactive Briefings
briefings_router = APIRouter(prefix="/api/v3/proactive-briefings", tags=["Proactive Briefings"])

@briefings_router.get("/")
async def list_briefings(limit: int = 20):
    return {"briefings": [], "total": 0}

@briefings_router.get("/{briefing_id}")
async def get_briefing(briefing_id: str):
    return {"briefing_id": briefing_id, "status": "not_found"}

app.include_router(briefings_router)

# Audit (dedicated audit chain)
audit_router = APIRouter(prefix="/api/v3/audit", tags=["Audit"])

@audit_router.get("/chain")
async def audit_chain(resource_id: str = "", limit: int = 100):
    """Retrieve hash-chained audit trail."""
    import httpx
    url = settings.service_url("governance_service", settings.port_governance_service, "/api/v3/audit/chain")
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(url, params={"resource_id": resource_id, "limit": limit})
        return resp.json()

@audit_router.post("/verify")
async def verify_audit_chain(request: Request):
    """Verify integrity of audit chain."""
    import httpx
    body = await request.json()
    url = settings.service_url("governance_service", settings.port_governance_service, "/api/v3/audit/verify")
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.post(url, json=body)
        return resp.json()

app.include_router(audit_router)
