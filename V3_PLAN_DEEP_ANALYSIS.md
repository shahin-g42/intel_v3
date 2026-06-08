# Intel V3 Plan — Deep Iterative Analysis

**Date:** 2026-06-03
**Goal:** Make Intel V3 elegant, efficient, blazing fast, and accurate
**Method:** 5 iterations analyzing the plan from different angles, tracking progress per iteration

---

## Iteration 1: Architecture Complexity Analysis

### Current Plan Snapshot
| Dimension | V3 Plan | V1 Actual (prod) | V2 Design | Assessment |
|---|---|---|---|---|
| Packages | 27 | 22 | 1 (monolith) | **Over-scoped by ~5** |
| App containers | 20 | 15 | 1 API | **Over-scoped by ~5** |
| Worker containers | 42 | ~30 | 6 | **Over-scoped by ~12** |
| Frontend apps | 2 | 1 | 0 | Reasonable (admin + user) |
| Infra containers | 12 | 12 | 7 (emulated) | Aligned with v1 real infra |
| Total containers | ~84 | ~60 | 14 | **40% larger than v1 prod** |

### Red Flags Identified

**1. Package Sprawl — 27 is too many**
Several packages have unclear boundaries or overlap:
- `swarm-intelligence` vs `simulation-engine` vs `social-simulator` — THREE packages for simulation? V1 had ONE (`simulation-engine`).
- `strategic-synthesis` + `metacognition` + `agentic-orchestrator` — THREE meta-level packages. V1 had ONE (`agentic-orchestrator`).
- `reasoning-bank` + `self-evolution-engine` — these should be ONE package (reasoning-bank is a component OF self-evolution).
- `media-intelligence` + `visual-renderer` — niche packages that can start as modules inside `intel-core`.

**2. Worker Queue Overload — 42 worker containers**
v1 runs ~30 workers in production. The v3 plan adds 12 MORE queues (42 total). Each worker container consumes RAM. For a first deployable version, many of these queues can be combined.

**3. Service Communication Overhead**
27 microservices = 27 * (N-1) potential communication paths. With 27 services, the mesh has up to 702 communication edges. V1's 22 services already showed coordination challenges (timeout cascades, gap detection false positives).

### Consolidation Decisions (Iteration 1)

| Merge Into | Absorbed Packages | Rationale |
|---|---|---|
| `simulation-engine` | `social-simulator` | OASIS simulation IS social simulation. One package, two modes. |
| `agentic-orchestrator` | `strategic-synthesis`, `metacognition` | Meta-level intelligence belongs in one orchestrator. Cross-domain analysis + calibration + supervision are facets of the same concern. |
| `self-evolution-engine` | `reasoning-bank` | ReasoningBank is a data layer within self-evolution, not a standalone service. |
| `intel-core` (as modules) | `media-intelligence`, `visual-renderer` | Start as modules in core, promote to packages only when they need independent deployment. |

**Result: 27 → 21 packages** (6 packages consolidated)

### Revised Package Count: 21

```
Core (2):        intel-core, agentic-core
Pipeline (7):    topic-manager, exploration-swarm, knowledge-enhancer,
                 vectorization-service, graph-builder, verification-service,
                 pipeline-orchestrator
Intelligence (4): global-intelligence, news-intelligence, evolution-engine,
                  forecasting-engine
Interface (3):   interface-agent, api-gateway, rich-response-orchestrator
Advanced (2):    simulation-engine, swarm-intelligence
Self-Evolution (1): self-evolution-engine (includes reasoning-bank)
Governance (1):  governance-service
```

**Worker queues reduced: 42 → ~32** (merge simulation/social queues, merge meta-level queues, merge media/visual into core queues)

---

## Iteration 2: Speed Path Optimization — Blazing Fast Responses

### V1 Performance Lessons (from real benchmark reports)

| Metric | V1 Baseline | V1 Optimized | Improvement |
|---|---|---|---|
| Query latency (sync) | 90.04s | 0.47s | **191x faster** |
| Query latency (stream) | 31.58s | 0.47s | **67x faster** |
| Root cause | Retrieval timeout tax | Preemptive fast fallback | — |
| Remaining bottleneck | — | Exploration coverage (30s on no-corpus topics) | — |

**The #1 lesson from v1: speed comes from NOT waiting for what you already have.**

### V3 Speed Architecture — 4-Layer Response Strategy

```
Layer 0: HotInsight Cache (FalkorDB)
  ├── Check: Is this query answerable from pre-computed HotInsight?
  ├── Latency target: <50ms (sub-ms FalkorDB Cypher lookup)
  ├── Hit rate target: 30% of common queries
  └── Strategy: Pre-populate on pipeline completion, TTL-based expiry

Layer 1: Preemptive Fast Fallback (v1's killer pattern)
  ├── Check: Do we have stored evidence pack for this topic + query type?
  ├── Latency target: <500ms
  ├── Hit rate target: 60% of queries on well-researched topics
  └── Strategy: Check stored context BEFORE full retrieval (v1 lesson)
      Sufficiency test: min 3 sources + 1 provenance claim + summary content

Layer 2: Parallel Retrieval + Agno Agent
  ├── Graph traversal (HugeGraph/FalkorDB) — parallel
  ├── Vector search (Qdrant) — parallel
  ├── ReasoningBank recall — parallel
  ├── Web search (Vane/SearXNG) — parallel (with timeout)
  ├── Latency target: 2-5s
  └── Strategy: All 4 retrievals fire in parallel, fastest-wins timeout

Layer 3: Deep Research Workflow (only when needed)
  ├── Team coordination (specialist agents)
  ├── Multi-step reasoning
  ├── Latency target: 10-30s
  └── Strategy: Only triggered by QueryRouter for "deep" classified queries
```

### Critical Speed Optimizations

**S1. Speculative Execution (NEW)**
When user types a query, start Layer 0+1 checks IMMEDIATELY while QueryRouter classifies. If fast path hits, return before router finishes.
```
User query → [Layer 0 check] + [QueryRouter classify]  (parallel)
              ├── HotInsight HIT → Return in <50ms
              ├── Layer 1 check (if Layer 0 miss)
              │    ├── Stored evidence HIT → Return in <500ms
              │    └── Miss → Layer 2 (full retrieval)
              └── Meanwhile: QueryRouter result arrives
```

**S2. Query Classification Caching (NEW)**
Cache QueryRouter classifications for identical/similar queries. Same question on same topic = same route.
- Redis key: `qr:{topic_id}:{query_hash}` → route classification
- TTL: 1 hour (re-classify after evidence changes)

**S3. Connection Pool Warm-Up (v1 lesson)**
v1 had cold-start penalties. V3 must:
- Pre-warm FalkorDB, Qdrant, HugeGraph, MongoDB connection pools at startup
- Use Redis as L1 cache for frequent graph traversals
- Keep Qdrant collection indexes in memory (already default)

**S4. Streaming-First Architecture (v1 pattern enhanced)**
- SSE stream starts IMMEDIATELY with Layer 0/1 result
- Layer 2/3 results stream progressively as they arrive
- TextBlock streams token-by-token, SourceBlock arrives as sources found
- User sees content flowing, never a blank screen

**S5. Aggressive Timeouts (v1 lesson applied)**
| Operation | V1 Default | V3 Target | Rationale |
|---|---|---|---|
| Full retrieval timeout | 30s | 8s | Most useful evidence arrives in <3s |
| Web search timeout | 15s | 5s | Vane/SearXNG top results arrive fast |
| Graph traversal timeout | 10s | 3s | Multi-hop beyond depth 2 rarely adds value |
| ReasoningBank recall | 2s | 500ms | Redis-backed, should be near-instant |
| Deep research timeout | 45s | 25s | Hard cap; stream partial results after |

### Latency Targets (Final)
| Query Type | Target P50 | Target P99 | Path |
|---|---|---|---|
| Common fact queries | <100ms | <500ms | Layer 0 (HotInsight) |
| Topic-grounded queries | <500ms | <2s | Layer 1 (stored evidence) |
| Fresh research queries | 2-4s | <8s | Layer 2 (parallel retrieval) |
| Deep intelligence queries | 8-15s | <25s | Layer 3 (team workflow) |

---

## Iteration 3: Accuracy Analysis — Correctness + Grounding

### V1 Accuracy Lessons

1. **Source authority ranking worked** — institutional sources ranked above social media
2. **Source deduplication was a real problem** — same URL appeared multiple times via different paths
3. **Provenance claims backed by evidence** were more trusted than bare summaries
4. **Low-authority sources leaked through** when corpus was thin (facebook.com in lead sentence)
5. **Gap detection false positives** blocked good answers on thin-but-sufficient topics

### V3 Accuracy Architecture — 5 Pillars

**A1. Evidence-Grounded Generation (hard rule)**
```python
class GroundingPolicy:
    min_sources_required: int = 2
    min_authority_sources: int = 1
    max_social_source_weight: float = 0.1  # Cap social media influence
    require_provenance_claims: bool = True
    hallucination_check_enabled: bool = True
```
- Jarvis CANNOT generate claims not backed by retrieved evidence
- Post-hook verifies every factual statement has a citation span
- Social media sources capped at 10% weight in evidence assembly

**A2. Multi-Signal Retrieval Fusion (Mem0 2026 pattern)**
- Semantic similarity (Qdrant vectors): 50% weight
- BM25 keyword matching: 25% weight
- Entity matching (graph entities): 25% weight
- Fused score = weighted sum, normalized to [0,1]
- Only results above threshold (0.6) enter evidence pack

**A3. Source Authority Hierarchy (v1 enhanced)**
```
Tier 1 (weight 1.0): Government, IAEA, NATO, UN, official reports
Tier 2 (weight 0.8): Reuters, Bloomberg, major wire services, peer-reviewed journals
Tier 3 (weight 0.6): Think tanks, research institutes, established news outlets
Tier 4 (weight 0.4): Specialized blogs, industry publications
Tier 5 (weight 0.1): Social media, forums, user-generated content
```

**A4. Contradiction Detection + Resolution**
- When evidence from different tiers contradicts, HIGHER tier wins
- When same-tier evidence contradicts, flag as "contested" in response
- ContradictionReviewService (from v2) runs in pipeline + at query time
- ReasoningBank stores contradiction patterns to avoid repeating errors

**A5. QualityGate with Minimum Thresholds**
```python
class QualityGateConfig:
    min_citation_coverage: float = 0.7    # 70% of claims need citations
    min_evidence_score: float = 0.6       # Evidence pack quality floor
    min_source_diversity: int = 2          # At least 2 different sources
    max_single_source_dominance: float = 0.7  # No source >70% of evidence
    freshness_weight: float = 0.2          # Recency matters but not dominant
    hallucination_detection_enabled: bool = True
```

### Accuracy Feedback Loop
```
Jarvis Response → QualityGate Score →
  ├── Score >= 0.85: Accept + extract to ReasoningBank (success pattern)
  ├── 0.60 <= Score < 0.85: Refine (up to 2 iterations)
  └── Score < 0.60: Reject + extract to ReasoningBank (failure pattern)
                       → Trigger evidence gap detection
                       → Flag for admin review if persistent
```

---

## Iteration 4: Elegance Analysis — Simplicity + Developer Experience

### Elegance Principles

**E1. One Concept Per Package**
Each package should have a single, clear responsibility. If you can't explain what it does in one sentence, it's too broad OR too narrow.

**E2. Compose, Don't Inherit**
Services communicate via Kafka events + typed contracts (v2's frozen dataclasses). No shared state between services except through infrastructure.

**E3. Convention Over Configuration**
- Standard service template: `server.py` (FastAPI), `workers.py` (Celery), `tasks.py` (task definitions), `models.py` (local models)
- Standard Dockerfile pattern: multi-stage build, health endpoint, graceful shutdown
- Standard config pattern: `Settings(BaseSettings)` with `INTEL_` prefix

**E4. Progressive Complexity**
Don't force users to understand 27 packages on day 1. Design so that:
- `docker compose up` starts core services only (infra + core pipeline + Jarvis)
- Advanced services (simulation, forecasting, self-evolution) are opt-in via env flags
- Full topology is for production only

### Elegance Improvements

**E5. Unified Worker Process (v2 pattern applied)**
Instead of 32 separate Celery worker containers, use v2's pool-based approach:
```yaml
# Instead of:
worker-1: {queues: [tm-priority]}
worker-2: {queues: [es-research]}
worker-3: {queues: [es-priority]}
# ...
worker-32: {queues: [ev-promote]}

# Use worker pools:
worker-pipeline: {queues: [tm-priority, es-research, es-priority, ke-debate, ke-compute, vs-vector, gb-graph, vf-verify]}
worker-intelligence: {queues: [gi-global, ni-io, ni-critical, ee-compute, ee-research, fe-scenario]}
worker-interface: {queues: [jarvis-priority, jarvis-research, rr-plan, rr-generate]}
worker-evolution: {queues: [ev-evaluate, ev-evolve, ev-promote, rb-extract, rb-consolidate]}
worker-governance: {queues: [gv-audit, gv-approval, gv-decision]}
worker-simulation: {queues: [se-simulation, se-judge, si-prediction, si-belief]}
```
**Result: 32 worker containers → 6 worker pool containers** (each can scale horizontally)

**E6. Dev-First Docker Compose Tiers**
```
docker-compose.yml         — Full production topology (~50 containers after consolidation)
docker-compose.dev.yml     — Dev topology (~20 containers): core + Jarvis + infra
docker-compose.ai.yml      — AI-only topology (~10 containers): Jarvis + memory + infra
```

**E7. Single Settings File**
Instead of scattered settings across 27 packages, ONE `Settings` class in `intel-core` with section-based organization:
```python
class Settings(BaseSettings):
    # [Infrastructure]
    kafka_url: str = "kafka:9092"
    redis_url: str = "redis:6379"
    # ...
    
    # [Jarvis]
    jarvis_model: str = "Qwen/Qwen3.6-35B-A3B"
    jarvis_fast_path_enabled: bool = True
    # ...
    
    # [Self-Evolution]
    evolution_enabled: bool = True
    evolution_score_threshold: float = 0.85
    # ...
    
    # [Feature Flags]
    feature_simulation: bool = False
    feature_forecasting: bool = False
    feature_social_sim: bool = False
```

**E8. Typed Event Contracts**
Every Kafka event has a frozen dataclass contract (from v2 pattern):
```python
@dataclass(frozen=True)
class TopicSubmittedEvent:
    topic_id: str
    principal: PrincipalContext
    submitted_at: datetime
    schema_version: str = "intel.v3.topic.submitted"
```

### Developer Experience Summary
| Action | V1 Reality | V3 Target |
|---|---|---|
| `docker compose up` (dev) | Starts 60+ containers | Starts ~20 containers |
| First Jarvis query | ~5 min to full boot | ~2 min to working Jarvis |
| Add a new tool | Modify 3+ packages | Add to `intel-core/toolkits/` only |
| Add a new pipeline stage | Modify 5+ packages | Add to `pipeline-orchestrator` |
| Run tests | 470 tests across 22 packages | Focused test suites per package |

---

## Iteration 5: Final Consolidated Optimizations

### Summary of All Changes

| Category | Original Plan | Optimized Plan | Improvement |
|---|---|---|---|
| Packages | 27 | **21** | -22% complexity |
| App containers | 20 | **16** | -20% |
| Worker containers | 42 | **6 pools** (horizontally scalable) | -86% containers |
| Total containers | ~84 | **~50** | -40% |
| Jarvis P50 latency | Not specified | **<100ms** (hot), **<500ms** (stored), **<4s** (fresh) | Defined SLAs |
| Accuracy floor | Not specified | QualityGate min 0.6, 5-pillar grounding | Measurable |
| Dev startup | All 84 containers | Tiered: 20 / 50 / 10 containers | Dev-friendly |

### Critical Architecture Decisions

**CD1. Speed over Completeness for First Response**
- Always return something fast (Layer 0/1), then enhance asynchronously
- User sees streaming content within 100ms, never a blank screen

**CD2. Consolidated Workers with Pool-Based Scaling**
- 6 worker pools instead of 32+ individual workers
- Each pool handles related queues (pipeline, intelligence, interface, evolution, governance, simulation)
- Scale individual pools horizontally based on queue depth

**CD3. Self-Evolution is a Background Process**
- ReasoningBank extraction happens async (post-hook, non-blocking)
- Self-evolution cycles run on schedule (every hour), not on every query
- Jarvis never waits for self-evolution — it benefits from it passively

**CD4. Feature Flags for Progressive Deployment**
- Core (always on): Jarvis, pipeline, governance, API gateway
- Optional (feature flags): simulation, forecasting, social-sim, self-evolution
- This means Day 1 deployment = ~15 containers, not 50

**CD5. Preemptive Fast Path is Non-Negotiable**
- v1's biggest lesson: NEVER wait for full retrieval when stored evidence is sufficient
- Implement preemptive fast fallback from Day 1 (not as an optimization pass)
- HotInsight cache (FalkorDB) is the primary speed layer

### Implementation Priority Reorder

Based on analysis, the implementation order should be:

1. **Phase 1** — Foundation: 21 packages, intel-core with speed patterns built-in
2. **Phase 2** — Speed Path First: HotInsight cache + preemptive fast fallback + parallel retrieval
3. **Phase 3** — Pipeline: Topic lifecycle → exploration → graph build (Kafka-driven)
4. **Phase 4** — Jarvis: Agent with 4-layer response strategy + guardrails
5. **Phase 5** — API + Governance: Middleware chain + PrincipalContext
6. **Phase 6** — Intelligence: Global intelligence, news, evolution, forecasting
7. **Phase 7** — Advanced: Simulation, swarm intelligence (behind feature flags)
8. **Phase 8** — Self-Evolution: ReasoningBank + evolution loop (background process)
9. **Phase 9** — Frontend: Admin + User UI
10. **Phase 10** — Scripts + Validation

### Risk Mitigation

| Risk | Mitigation |
|---|---|
| 50 containers still too many for dev | Tiered docker-compose (10 for AI-only mode) |
| FalkorDB single point of failure | Redis Sentinel + FalkorDB replica |
| HotInsight cache stale | TTL-based expiry + event-driven invalidation on pipeline completion |
| ReasoningBank grows unbounded | Consolidation job: merge similar strategies, expire unused |
| Worker pool bottleneck | Horizontal scaling per pool + queue depth monitoring |
| QualityGate too strict → no answers | Adaptive thresholds: relax on thin topics, tighten on rich topics |

---

## Appendix: V1 Performance Journey (Reference Data)

| Phase | Latency | Key Optimization |
|---|---|---|
| V1 Baseline | 90.04s | Initial deployment |
| After retrieval parallelization | 31.58s | Parallel Qdrant + graph + web |
| After preemptive fast fallback | 0.89s | Check stored evidence FIRST |
| After degraded-topic fast path | 0.53s | Preemptive on degraded topics too |
| After source dedupe | 0.47s | Cleaner evidence = faster assembly |
| **V3 Target (hot path)** | **<0.1s** | **HotInsight cache (FalkorDB)** |
| **V3 Target (stored)** | **<0.5s** | **Preemptive fast fallback** |
| **V3 Target (fresh)** | **<4s** | **Parallel 4-way retrieval** |
| **V3 Target (deep)** | **<15s** | **Team workflow with early streaming** |

---

## Iteration 6: Framework Skills Deep Dive + V2 Full Audit + Latest 2026 Protocols

**Date:** 2026-06-03
**Method:** Loaded 4 expert skills (agno-framework, agno_skill2, mirofish, oasis-social-simulator), deep-dived all v2 code (27,297-line services.py, 40+ service classes), searched latest 2026 protocol developments.

### Protocol Trilogy Discovery (MCP + A2A + AG-UI)

The **three protocols** form the complete agent communication stack — this is the **#1 architectural enhancement** from this iteration:

| Protocol | Direction | 2026 Status | V3 Integration |
|---|---|---|---|
| **MCP** | Agent ↔ Tools | De facto standard. MCP Registry. MCP Server Cards. | Every toolkit as MCP server. Jarvis discovers via MCP-Zero. |
| **A2A** | Agent ↔ Agent | v1.0 stable (Apr 2026). 150+ orgs. Signed Agent Cards. 22K+ GitHub stars. | Intelligence services publish Agent Cards. Jarvis orchestrates via A2A. |
| **AG-UI** | Agent ↔ Frontend | Open protocol by CopilotKit. Streams JSON events over HTTP. | Jarvis streams AG-UI events. Frontend uses CopilotKit React SDK. |

**Agno native support**: AgentOS has `enable_mcp_server=True` and `a2a_interface=True` built-in. AG-UI is served natively. This means **zero custom protocol code** — all three protocols work out of the box.

### Agno AgentOS as Deployment Runtime (instead of custom FastAPI)

**Key insight from skills**: Instead of building a custom FastAPI server for Jarvis, we deploy via **Agno AgentOS**:
- AgentOS provides: session management, JWT RBAC, OpenTelemetry tracing, approval workflows, MCP/A2A/AG-UI endpoints
- Maps directly to our governance needs: JWT RBAC → PrincipalContext, tracing → Jaeger, approval → HITL
- Endpoints served: `POST /agents/{id}/runs`, `/runs/stream` (AG-UI), `GET /agents` (A2A), `/mcp` (MCP), `/health`, `/traces`

### V2 Complete Service Audit (40+ services discovered)

Full ServiceContainer inventory from v2's `services.py` (27,297 lines):

| Service Class | Lines | V3 Package | Key Pattern |
|---|---|---|---|
| GraphFabricService | 4,066-6,067 | graph-builder | 4 target stores, event stream bootstrap, index definitions |
| DeepIntelligenceService | 9,202-9,806 | interface-agent | 11 required stages + 4 optional, stage recording |
| AutonomousResearchService | 19,530-21,691 | evolution-engine | run_due_cycle + run_due_agentic_brain |
| SelfEvolutionService | 21,692-22,033 | self-evolution-engine | ALLOWED/FORBIDDEN change keys, proposal lifecycle |
| MemoryService | 13,447-13,900 | intel-core | 6 typed memories with store routing + TTL |
| PromptRegistryService | 7,425-7,714 | intel-core | Version-controlled prompts with bindings |
| ToolRegistryService | 7,715-8,262 | intel-core | Tool grants per agent profile |
| AgentRuntimeService | 12,018-12,782 | agentic-core | Traces, reasoning records, cost tracking |
| QualityGateService | 10,395-10,745 | intel-core | 4 required checks: citation, policy, safety, completeness |
| RichResponseService | 10,200-10,394 | rich-response-orchestrator | 5 required block types |
| ResponseStreamService | 10,746-10,985 | interface-agent | SSE with 7 event types: start→route→evidence→... |
| ContradictionReviewService | 10,986-11,512 | evolution-engine | Source posture + contradiction markers + synthesis |
| CitationAuditService | 11,513-12,017 | governance-service | MINIMUM_OVERALL_SCORE = 0.9 |
| ForecastService | 12,783-13,446 | forecasting-engine | Brier scoring, refresh triggers |
| DecisionRoomService | 14,370-15,310 | governance-service | Advisory: executive_answer, recommendation, confidence, uncertainty |
| AttentionService | 15,311-15,763 | evolution-engine | Priority tracking: low/medium/high/critical |
| SimulationService | 15,764-16,229 | simulation-engine | PASS_THRESHOLD=0.66, MAX_TRIGGERED_JOBS=8 |
| EvaluationService | 16,464-20,921 | self-evolution-engine | Scorecards, rubrics |
| PerformanceBenchmarkService | 20,922-21,300 | intel-core | Latency + cost benchmarks |
| FeedbackService | 21,301-21,589 | intel-core | Feedback on rich_response + request_plan |
| WorkerQueueService | 22,404-22,679 | intel-core | Queue management with backpressure |
| WorkflowService | 22,680-23,100 | pipeline-orchestrator | action_approval + deep_research workflows |
| CircuitBreakerService | 22,277-22,403 | intel-core | TTL=300s, auto-reset |
| CoordinationService | 22,062-22,276 | intel-core | Distributed locks with TTL |
| GovernanceResilienceService | 23,601+ | governance-service | Tenant-scoped table keys, restore drills |

### V2 Worker Pool Architecture (confirmed alignment)

V2 has 6 worker pools in `docker-compose.prod.yml`:
```
worker-governance: governance-workers (approval-workflows, self-evolution)
worker-evidence:   evidence-workers (artifact-ingestion)
worker-research:   research-workers (deep-research) + autonomous_research + agentic_brain
worker-forecast:   forecast-workers (forecast-refresh)
worker-advisory:   advisory-workers (decision-rooms)
worker-graph:      graph-workers (graph-projection)
```

V3's pool design (pipeline/intelligence/interface/evolution/governance/simulation) is an **evolution** of v2's pattern — grouping by function rather than service. This is correct.

### OASIS Skill Deep Dive (for simulation-engine)

Key patterns discovered:
- **Agent generation from profiles**: `generate_reddit_agent_graph()` / `generate_twitter_agent_graph()`
- **VLLM for local models**: `ModelFactory.create(model_platform=ModelPlatformType.VLLM, ...)`
- **Semaphore control**: `semaphore=128` for API rate limit prevention
- **Multiple model load balancing**: Pass list of models for auto-distribution
- **30+ action types** including INTERVIEW (query agents about beliefs)
- **Recommendation algorithms**: reddit, twitter, twhin, random
- **Database analysis**: `fetch_table_from_db()` for post-simulation queries

### MiroFish Skill Deep Dive (for simulation-engine)

5-stage workflow confirmed:
1. **Graph Building**: Seed docs → ontology → KG (V3: HugeGraph instead of Zep)
2. **Simulation Setup**: Read entities → OASIS profiles → auto-config
3. **Simulation Execution**: Dual-platform (Twitter + Reddit) parallel
4. **Report Generation**: ReACT agent with 4 tools (deep_insight, panorama, quick, interview)
5. **Deep Interaction**: Chat with ReportAgent or interview individual agents

### Plan Updates Applied (this iteration)

1. **Added Protocol Trilogy section** (MCP + A2A + AG-UI) to plan
2. **Updated Jarvis Service Layer** to use AgentOS instead of custom FastAPI
3. **Added V2 Service Patterns** (TypedMemoryService, PromptRegistry, Cost Budget, Circuit Breaker, QualityGate extensions, Rich Response block types)
4. **Enhanced Simulation section** with actual OASIS code patterns + MiroFish 5-stage workflow
5. **Updated Frontend** to use CopilotKit AG-UI consumer
6. **Updated Design Decisions** with Protocol Trilogy + AgentOS
7. **Updated Implementation Order** with AgentOS + AG-UI + CopilotKit
