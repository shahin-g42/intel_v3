"""Intel V3 — Single Settings class for the entire platform.

All INTEL_* environment variables in one place with section-based organization.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized settings for Intel V3 Super Intelligence Platform."""

    model_config = SettingsConfigDict(
        env_prefix="INTEL_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # ──────────────────────────────────────────────
    # Application
    # ──────────────────────────────────────────────
    app_name: str = "Intel V3"
    app_version: str = "3.0.0"
    debug: bool = False
    log_level: str = "INFO"
    environment: str = "development"

    # ──────────────────────────────────────────────
    # Infrastructure — MongoDB
    # ──────────────────────────────────────────────
    mongodb_host: str = "mongodb"
    mongodb_port: int = 27017
    mongodb_username: str = ""
    mongodb_password: str = ""
    mongodb_database: str = "intel_v3"
    mongodb_replica_set: str = "rs0"
    mongodb_auth_enabled: bool = False

    @property
    def mongodb_dsn(self) -> str:
        if self.mongodb_auth_enabled and self.mongodb_username:
            return (
                f"mongodb://{self.mongodb_username}:{self.mongodb_password}"
                f"@{self.mongodb_host}:{self.mongodb_port}/{self.mongodb_database}"
                f"?replicaSet={self.mongodb_replica_set}&authSource=admin"
            )
        return (
            f"mongodb://{self.mongodb_host}:{self.mongodb_port}/{self.mongodb_database}"
            f"?replicaSet={self.mongodb_replica_set}&directConnection=true"
        )

    # ──────────────────────────────────────────────
    # Infrastructure — Redis
    # ──────────────────────────────────────────────
    redis_host: str = "redis"
    redis_port: int = 6379
    redis_password: str = ""
    redis_db: int = 0

    @property
    def redis_url(self) -> str:
        if self.redis_password:
            return f"redis://:{self.redis_password}@{self.redis_host}:{self.redis_port}/{self.redis_db}"
        return f"redis://{self.redis_host}:{self.redis_port}/{self.redis_db}"

    # ──────────────────────────────────────────────
    # Infrastructure — Kafka
    # ──────────────────────────────────────────────
    kafka_bootstrap_servers: str = "kafka:9092"
    kafka_consumer_group: str = "intel-v3"
    kafka_auto_offset_reset: str = "earliest"

    # ──────────────────────────────────────────────
    # Infrastructure — HugeGraph (Canonical Graph)
    # ──────────────────────────────────────────────
    hugegraph_host: str = "hugegraph"
    hugegraph_port: int = 8080
    hugegraph_graph_name: str = "hugegraph"
    hugegraph_schema_version: str = "graph-fabric-v2"

    @property
    def hugegraph_url(self) -> str:
        return f"http://{self.hugegraph_host}:{self.hugegraph_port}"

    # ──────────────────────────────────────────────
    # Infrastructure — FalkorDB (Hot Graph, 496x faster)
    # ──────────────────────────────────────────────
    falkordb_host: str = "falkordb"
    falkordb_port: int = 6379
    falkordb_graph_name: str = "intel_hot"
    falkordb_connection_timeout: int = 5000

    @property
    def falkordb_url(self) -> str:
        return f"redis://{self.falkordb_host}:{self.falkordb_port}"

    # ──────────────────────────────────────────────
    # Infrastructure — Qdrant (Vector Store)
    # ──────────────────────────────────────────────
    qdrant_host: str = "qdrant"
    qdrant_port: int = 6333
    qdrant_grpc_port: int = 6334
    qdrant_api_key: str = ""
    qdrant_collection_name: str = "evidence_vectors"
    qdrant_vector_size: int = 4096

    @property
    def qdrant_url(self) -> str:
        return f"http://{self.qdrant_host}:{self.qdrant_port}"

    # ──────────────────────────────────────────────
    # Infrastructure — MinIO (Artifact Storage)
    # ──────────────────────────────────────────────
    minio_endpoint: str = "minio:9000"
    minio_access_key: str = "intel_minio"
    minio_secret_key: str = "intel_minio_secret"
    minio_bucket: str = "intel-artifacts"
    minio_secure: bool = False

    # ──────────────────────────────────────────────
    # Infrastructure — SearXNG (Metasearch)
    # ──────────────────────────────────────────────
    searxng_url: str = "http://searxng:8080"
    searxng_timeout: int = 10

    # ──────────────────────────────────────────────
    # Infrastructure — Vane (AI Search Platform)
    # ──────────────────────────────────────────────
    vane_api_url: str = "http://vane:8888"
    vane_api_key: str = ""
    vane_timeout: int = 15

    # ──────────────────────────────────────────────
    # LLM — Audarai / Qwen
    # ──────────────────────────────────────────────
    llm_provider: str = "openai"
    llm_base_url: str = "http://audarai:8000/v1"
    llm_api_key: str = "audarai-local-key"
    llm_model_name: str = "qwen3.6-35b-a3b"
    llm_temperature: float = 0.3
    llm_max_tokens: int = 8192
    llm_timeout: int = 60

    # ──────────────────────────────────────────────
    # Embedding — Audarai / Qwen3-Embedding-8B
    # ──────────────────────────────────────────────
    embedding_url: str = "https://embed.audarai.com/v1"
    embedding_api_key: str = ""
    embedding_model: str = "Qwen/Qwen3-Embedding-8B"
    embedding_dimensions: int = 4096

    # ──────────────────────────────────────────────
    # Observability — Jaeger / Prometheus
    # ──────────────────────────────────────────────
    jaeger_endpoint: str = "http://jaeger:4317"
    prometheus_port: int = 9090
    otel_enabled: bool = True
    otel_service_name: str = "intel-v3"

    # ──────────────────────────────────────────────
    # Jarvis — Agent Configuration
    # ──────────────────────────────────────────────
    jarvis_system_prompt_name: str = "jarvis_v3"
    jarvis_markdown_enabled: bool = True
    jarvis_max_concurrent_queries: int = 50

    # Speed architecture — timeouts (ms)
    jarvis_full_retrieval_timeout_ms: int = 8000
    jarvis_web_search_timeout_ms: int = 5000
    jarvis_graph_traversal_timeout_ms: int = 3000
    jarvis_reasoning_bank_timeout_ms: int = 500
    jarvis_deep_research_timeout_ms: int = 25000

    # Speed architecture — fast fallback thresholds
    jarvis_fast_fallback_min_sources: int = 3
    jarvis_fast_fallback_min_provenance_claims: int = 1
    jarvis_hotinsight_ttl_seconds: int = 3600
    jarvis_query_classification_cache_ttl: int = 3600

    # Quality gate thresholds
    jarvis_min_citation_coverage: float = 0.7
    jarvis_min_evidence_score: float = 0.6
    jarvis_min_source_diversity: int = 2
    jarvis_max_single_source_dominance: float = 0.7

    # Multi-signal retrieval weights
    jarvis_semantic_weight: float = 0.5
    jarvis_bm25_weight: float = 0.25
    jarvis_entity_weight: float = 0.25
    jarvis_retrieval_threshold: float = 0.6

    # ──────────────────────────────────────────────
    # Governance
    # ──────────────────────────────────────────────
    governance_audit_chain_enabled: bool = True
    governance_approval_enabled: bool = True
    governance_tenant_isolation_enabled: bool = True
    governance_default_cost_budget: float = 0.05
    governance_latency_budget_ms: int = 250

    # ──────────────────────────────────────────────
    # Guardrails
    # ──────────────────────────────────────────────
    agent_pii_guardrail_enabled: bool = True
    agent_injection_guardrail_enabled: bool = True
    agent_evidence_coverage_guardrail_enabled: bool = True
    agent_principal_scope_guardrail_enabled: bool = True

    # ──────────────────────────────────────────────
    # Self-Evolution
    # ──────────────────────────────────────────────
    reasoning_bank_enabled: bool = True
    reasoning_bank_top_k: int = 5
    reasoning_bank_matts_enabled: bool = True
    reasoning_bank_learn_from_failures: bool = True
    reasoning_bank_self_judge: bool = True

    self_evolution_enabled: bool = True
    self_evolution_score_threshold: float = 0.85
    self_evolution_max_retries: int = 10
    self_evolution_cadence_seconds: int = 3600

    # ──────────────────────────────────────────────
    # Multi-Scope Memory
    # ──────────────────────────────────────────────
    memory_scopes_enabled: bool = True
    memory_multi_signal_retrieval_enabled: bool = True
    memory_semantic_weight: float = 0.5
    memory_bm25_weight: float = 0.25
    memory_entity_weight: float = 0.25
    memory_staleness_detection_enabled: bool = True
    memory_actor_aware_enabled: bool = True
    memory_procedural_enabled: bool = True

    # ──────────────────────────────────────────────
    # Skill System
    # ──────────────────────────────────────────────
    skills_directory: str = "skills"
    skills_progressive_loading_enabled: bool = True
    skills_mcp_zero_discovery_enabled: bool = True

    # ──────────────────────────────────────────────
    # OASIS Simulation
    # ──────────────────────────────────────────────
    oasis_simulation_enabled: bool = False
    oasis_max_agents: int = 100
    oasis_semaphore: int = 128
    oasis_platform_type: str = "dual"  # "twitter", "reddit", "dual"
    oasis_vllm_model: str = "qwen-2"
    oasis_num_rounds: int = 10

    # ──────────────────────────────────────────────
    # Worker Pools
    # ──────────────────────────────────────────────
    worker_pool_pipeline_replicas: int = 2
    worker_pool_intelligence_replicas: int = 2
    worker_pool_interface_replicas: int = 3
    worker_pool_evolution_replicas: int = 1
    worker_pool_governance_replicas: int = 1
    worker_pool_simulation_replicas: int = 1

    # Autonomous research
    autonomous_research_enabled: bool = True
    autonomous_research_interval_seconds: int = 300
    agentic_brain_enabled: bool = True

    # ──────────────────────────────────────────────
    # Feature Flags
    # ──────────────────────────────────────────────
    feature_forecasting: bool = False
    feature_simulation: bool = False
    feature_self_evolution: bool = True
    feature_agentos: bool = True  # AgentOS native MCP + A2A + AG-UI

    # ──────────────────────────────────────────────
    # API Gateway
    # ──────────────────────────────────────────────
    api_gateway_port: int = 8000
    api_gateway_workers: int = 4
    api_jwt_secret: str = "intel-v3-jwt-secret-change-me"
    api_jwt_algorithm: str = "HS256"
    api_jwt_expire_minutes: int = 1440  # 24 hours
    api_rate_limit_per_minute: int = 100

    # ──────────────────────────────────────────────
    # Service Ports
    # ──────────────────────────────────────────────
    # Service hostname: "docker" for Docker Compose, "localhost" for local dev
    service_host: str = "docker"

    # Docker service name mapping (used when SERVICE_HOST is not "localhost")
    host_interface_agent: str = "interface-agent"
    host_topic_manager: str = "topic-manager"
    host_exploration_swarm: str = "exploration-swarm"
    host_knowledge_enhancer: str = "knowledge-enhancer"
    host_vectorization_service: str = "vectorization-service"
    host_graph_builder: str = "graph-builder"
    host_verification_service: str = "verification-service"
    host_pipeline_orchestrator: str = "pipeline-orchestrator"
    host_rich_response_orchestrator: str = "rich-response-orchestrator"
    host_governance_service: str = "governance-service"

    port_interface_agent: int = 8001
    port_topic_manager: int = 8002
    port_exploration_swarm: int = 8003
    port_knowledge_enhancer: int = 8004
    port_vectorization_service: int = 8005
    port_graph_builder: int = 8006
    port_verification_service: int = 8007
    port_pipeline_orchestrator: int = 8008
    port_global_intelligence: int = 8009
    port_news_intelligence: int = 8010
    port_evolution_engine: int = 8011
    port_forecasting_engine: int = 8012
    port_rich_response_orchestrator: int = 8013
    port_simulation_engine: int = 8014
    port_agentic_orchestrator: int = 8015
    port_self_evolution_engine: int = 8016
    port_governance_service: int = 8017
    port_ui_admin: int = 3400
    port_ui_user: int = 3401

    # ──────────────────────────────────────────────
    # Typed Memory (V2 pattern)
    # ──────────────────────────────────────────────
    typed_memory_profile_ttl: int = 365 * 86400
    typed_memory_domain_ttl: int = 365 * 86400
    typed_memory_working_ttl: int = 86400
    typed_memory_evidence_ttl: int = 180 * 86400
    typed_memory_forecast_ttl: int = 180 * 86400
    typed_memory_action_ttl: int = 180 * 86400

    def service_url(self, service_name: str, port: int, path: str = "") -> str:
        """Build URL for a downstream service.
        
        In local dev (service_host=localhost): http://localhost:{port}/{path}
        In Docker Compose: http://{host_service_name}:{port}/{path}
        """
        if self.service_host == "localhost":
            host = "localhost"
        else:
            host = getattr(self, f"host_{service_name}", service_name.replace("-", "_"))
        return f"http://{host}:{port}/{path.lstrip('/')}"


@lru_cache
def get_settings() -> Settings:
    """Cached settings singleton."""
    return Settings()


settings = get_settings()
