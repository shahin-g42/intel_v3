"""Identity and access models — PrincipalContext, RBAC."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime


class Role(str, Enum):
    """User roles."""
    ADMIN = "admin"
    ANALYST = "analyst"
    VIEWER = "viewer"
    AGENT = "agent"
    SYSTEM = "system"


class TrustTier(str, Enum):
    """Trust levels for data access."""
    UNCLASSIFIED = "unclassified"
    INTERNAL = "internal"
    CONFIDENTIAL = "confidential"
    RESTRICTED = "restricted"


class Sensitivity(str, Enum):
    """Data sensitivity classification."""
    PUBLIC = "public"
    INTERNAL = "internal"
    SENSITIVE = "sensitive"
    HIGHLY_SENSITIVE = "highly_sensitive"


class RiskClass(str, Enum):
    """Risk classification for actions."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass(frozen=True)
class ApprovalLimits:
    """Approval authority limits for a principal."""
    max_auto_approve_risk: RiskClass = RiskClass.LOW
    requires_co_signer: bool = False
    co_signer_roles: tuple[Role, ...] = ()
    escalation_path: str = "admin"


@dataclass(frozen=True)
class PrincipalContext:
    """Every request carries this identity context (v2 pattern).

    Core identity object that flows through all services,
    enabling RBAC, audit, and tenant isolation.
    """
    principal_id: str
    tenant_id: str
    role: Role = Role.VIEWER
    trust_tier: TrustTier = TrustTier.INTERNAL
    domain_scopes: tuple[str, ...] = ()
    data_scopes: tuple[str, ...] = ()
    tool_scopes: tuple[str, ...] = ()
    approval_limits: ApprovalLimits = field(default_factory=ApprovalLimits)
    session_id: str = ""
    org_id: str = ""
    created_at: datetime = field(default_factory=datetime.utcnow)

    @property
    def is_admin(self) -> bool:
        return self.role == Role.ADMIN

    @property
    def is_system(self) -> bool:
        return self.role == Role.SYSTEM

    def has_domain_scope(self, domain: str) -> bool:
        return domain in self.domain_scopes or "*" in self.domain_scopes

    def can_approve(self, risk: RiskClass) -> bool:
        risk_order = [RiskClass.LOW, RiskClass.MEDIUM, RiskClass.HIGH, RiskClass.CRITICAL]
        return risk_order.index(risk) <= risk_order.index(self.approval_limits.max_auto_approve_risk)


@dataclass(frozen=True)
class AgentRuntimeProfile:
    """Agent execution profile with cost budgets (v2 pattern)."""
    profile_id: str
    agent_kind: str
    domain_pack: str
    model_name: str
    max_cost_units: float = 0.05
    latency_budget_ms: int = 250
    allowed_tools: tuple[str, ...] = ()
    max_iterations: int = 10
    temperature: float = 0.3
    system_prompt_version: str = "1.0"
    created_at: datetime = field(default_factory=datetime.utcnow)
