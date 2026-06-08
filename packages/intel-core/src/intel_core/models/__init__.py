"""Intel V3 — Data models.

70+ frozen dataclasses organized by domain:
- identity: PrincipalContext, RBAC, agent profiles
- evidence: EvidenceChunk, EvidencePack, CitationSpan, sources
- graph: GraphEntity, GraphRelationship, HotInsight, ProjectionEvent
- topic: TopicNode, TopicSubmission, TopicCharacteristics
- intelligence: ForecastRecord, DecisionRoom, ActionDraft
- governance: AuditEvent (hash-chained), Scorecard, DomainPackManifest
- runtime: WorkerQueueRecord, BreakerRecord, CoordinationLock
- reports: DeepIntelligenceReport, QualityGateRecord
- evolution: ReasoningStrategy, EvolutionCycle, SkillDefinition
- simulation: SimulationCandidate, AgentInterviewResult
- evaluation: EvaluationRun, CitationAuditReport
- events: Typed Kafka event contracts
"""

from intel_core.models.identity import (
    AgentRuntimeProfile,
    ApprovalLimits,
    PrincipalContext,
    RiskClass,
    Role,
    Sensitivity,
    TrustTier,
)
from intel_core.models.evidence import (
    ArtifactRecord,
    AUTHORITY_WEIGHTS,
    CitationSpan,
    EvidenceChunk,
    EvidenceClaim,
    EvidencePack,
    SourceAuthority,
    SourceRecord,
)
from intel_core.models.graph import (
    GraphEntity,
    GraphEntityType,
    GraphRelationship,
    GraphSchemaDelta,
    GraphStore,
    HotInsight,
    ProjectionEvent,
)
from intel_core.models.topic import (
    TopicCharacteristics,
    TopicNode,
    TopicPriority,
    TopicStatus,
    TopicSubmission,
    TopicTree,
)
from intel_core.models.intelligence import (
    ActionDraft,
    ActionReceipt,
    DecisionOutcome,
    DecisionRoom,
    DecisionStatus,
    ForecastOutcome,
    ForecastRecord,
    ForecastStatus,
)
from intel_core.models.governance import (
    AuditEvent,
    DomainPackManifest,
    REQUIRED_BLOCK_TYPES,
    REQUIRED_QUALITY_CHECKS,
    Scorecard,
)
from intel_core.models.runtime import (
    BreakerRecord,
    CoordinationLock,
    EventStreamConsumer,
    EventStreamTopic,
    WorkerQueueJob,
    WorkerQueueRecord,
)
from intel_core.models.reports import (
    DeepIntelligenceReport,
    ProactiveBriefingReport,
    QualityGateRecord,
    RequestRouterReport,
)
from intel_core.models.evolution import (
    EvolutionCycle,
    EvolutionStage,
    ExtractionResult,
    MemoryScope,
    ReasoningStrategy,
    SkillDefinition,
    TrajectoryRecord,
)
from intel_core.models.simulation import (
    AgentInterviewResult,
    PlatformType,
    PredictionMarketResult,
    SimulationAgentProfile,
    SimulationCandidate,
    SimulationStatus,
    TriggeredSimulationJob,
)
from intel_core.models.evaluation import (
    CitationAuditReport,
    EvaluationRun,
    TopicEvaluationReport,
)
from intel_core.models.events import (
    EvolutionCycleCompletedEvent,
    GraphBuiltEvent,
    HotInsightProjectedEvent,
    JarvisQueryEvent,
    KAFKA_TOPICS,
    ResearchCompleteEvent,
    SimulationCompletedEvent,
    TopicApprovedEvent,
    TopicEnhancedEvent,
    TopicSubmittedEvent,
    TopicVectorizedEvent,
    TopicVerifiedEvent,
)

__all__ = [
    # Identity
    "PrincipalContext", "Role", "TrustTier", "Sensitivity", "RiskClass",
    "ApprovalLimits", "AgentRuntimeProfile",
    # Evidence
    "EvidenceChunk", "EvidencePack", "EvidenceClaim", "CitationSpan",
    "SourceRecord", "SourceAuthority", "ArtifactRecord", "AUTHORITY_WEIGHTS",
    # Graph
    "GraphEntity", "GraphEntityType", "GraphRelationship", "GraphStore",
    "HotInsight", "ProjectionEvent", "GraphSchemaDelta",
    # Topic
    "TopicNode", "TopicTree", "TopicSubmission", "TopicCharacteristics",
    "TopicStatus", "TopicPriority",
    # Intelligence
    "ForecastRecord", "ForecastOutcome", "ForecastStatus",
    "DecisionRoom", "DecisionOutcome", "DecisionStatus",
    "ActionDraft", "ActionReceipt",
    # Governance
    "AuditEvent", "Scorecard", "DomainPackManifest",
    "REQUIRED_QUALITY_CHECKS", "REQUIRED_BLOCK_TYPES",
    # Runtime
    "WorkerQueueRecord", "WorkerQueueJob", "BreakerRecord",
    "EventStreamTopic", "EventStreamConsumer", "CoordinationLock",
    # Reports
    "DeepIntelligenceReport", "ProactiveBriefingReport",
    "RequestRouterReport", "QualityGateRecord",
    # Evolution
    "ReasoningStrategy", "EvolutionCycle", "EvolutionStage",
    "SkillDefinition", "MemoryScope", "ExtractionResult", "TrajectoryRecord",
    # Simulation
    "SimulationCandidate", "SimulationAgentProfile", "SimulationStatus",
    "TriggeredSimulationJob", "AgentInterviewResult", "PredictionMarketResult",
    "PlatformType",
    # Evaluation
    "EvaluationRun", "CitationAuditReport", "TopicEvaluationReport",
    # Events
    "TopicSubmittedEvent", "TopicApprovedEvent", "ResearchCompleteEvent",
    "TopicEnhancedEvent", "TopicVectorizedEvent", "GraphBuiltEvent",
    "TopicVerifiedEvent", "HotInsightProjectedEvent", "JarvisQueryEvent",
    "EvolutionCycleCompletedEvent", "SimulationCompletedEvent", "KAFKA_TOPICS",
]
