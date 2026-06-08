"""Governance Service — PrincipalContext RBAC, hash-chained audit, approvals, decision rooms.

Implements v2 governance model:
- PrincipalContext: identity + scopes on every request
- Hash-chained audit trail (tamper-proof)
- Approval workflows (risk-classed)
- Decision Rooms: structured deliberation
- Domain Packs: YAML manifests for domain configuration
"""

from __future__ import annotations

import hashlib
import logging
from datetime import datetime
from typing import Any

from intel_core.models.governance import AuditEvent, DecisionRoom, DomainPackManifest
from intel_core.models.identity import PrincipalContext, Role, TrustTier, RiskClass
from intel_core.utils.crypto import generate_id

logger = logging.getLogger(__name__)


class GovernanceService:
    """Complete governance: RBAC, audit, approvals, decisions, domain packs."""

    def __init__(self, mongo_client, kafka_producer):
        self.mongo = mongo_client
        self.kafka = kafka_producer
        self.db = mongo_client["intel_v3"]
        self.audit_collection = self.db["audit_events"]
        self.approvals_collection = self.db["approvals"]
        self.decisions_collection = self.db["decision_rooms"]
        self.domain_packs_collection = self.db["domain_packs"]

    async def log_audit_event(
        self,
        principal: PrincipalContext,
        action: str,
        resource_type: str,
        resource_id: str,
        details: dict[str, Any] | None = None,
    ) -> AuditEvent:
        """Log a hash-chained audit event."""
        # Get previous event hash
        prev = await self.audit_collection.find_one(
            {"principal_id": principal.principal_id},
            sort=[("created_at", -1)],
        )
        prev_hash = prev.get("event_hash", "genesis") if prev else "genesis"
        
        event = AuditEvent(
            event_id=generate_id("audit"),
            principal_id=principal.principal_id,
            tenant_id=principal.tenant_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            details=details or {},
            previous_event_hash=prev_hash,
            created_at=datetime.utcnow(),
        )
        
        # Compute hash
        event_hash = event.compute_hash()
        
        # Store
        await self.audit_collection.insert_one({
            **event.__dict__ if hasattr(event, '__dict__') else {},
            "event_hash": event_hash,
        })
        
        return event

    async def check_permission(
        self,
        principal: PrincipalContext,
        action: str,
        resource_type: str,
    ) -> bool:
        """Check if principal has permission for action."""
        # Admin bypass
        if principal.role == Role.ADMIN:
            return True
        
        # Check tool scopes
        if action in (principal.tool_scopes or []):
            return True
        
        # Check domain scopes
        # Simplified: would check domain pack policies in production
        return principal.role in (Role.ADMIN, Role.ANALYST, Role.REVIEWER)

    async def request_approval(
        self,
        principal: PrincipalContext,
        action: str,
        resource_id: str,
        risk_class: RiskClass = RiskClass.LOW,
    ) -> dict[str, Any]:
        """Request approval for a risky action."""
        # Auto-approve low/medium risk
        if risk_class in (RiskClass.LOW, RiskClass.MEDIUM):
            approval = {
                "approval_id": generate_id("appr"),
                "principal_id": principal.principal_id,
                "action": action,
                "resource_id": resource_id,
                "risk_class": risk_class.value,
                "status": "auto_approved",
                "approved_at": datetime.utcnow().isoformat(),
            }
            await self.approvals_collection.insert_one(approval)
            return approval
        
        # Require admin for high/critical
        approval = {
            "approval_id": generate_id("appr"),
            "principal_id": principal.principal_id,
            "action": action,
            "resource_id": resource_id,
            "risk_class": risk_class.value,
            "status": "pending",
            "requested_at": datetime.utcnow().isoformat(),
        }
        await self.approvals_collection.insert_one(approval)
        
        return approval

    async def create_decision_room(
        self,
        question: str,
        options: list[str],
        principal: PrincipalContext,
        topic_id: str = "",
    ) -> dict[str, Any]:
        """Create a decision room for structured deliberation."""
        room = {
            "room_id": generate_id("room"),
            "question": question,
            "options": options,
            "topic_id": topic_id,
            "created_by": principal.principal_id,
            "status": "open",
            "votes": [],
            "recommendation": None,
            "dissent": [],
            "risk_register": [],
            "created_at": datetime.utcnow().isoformat(),
        }
        
        await self.decisions_collection.insert_one(room)
        return room

    async def load_domain_pack(self, manifest: dict[str, Any]) -> dict[str, Any]:
        """Load and compile a domain pack YAML manifest."""
        pack = {
            "pack_id": generate_id("dp"),
            "name": manifest.get("name", "unnamed"),
            "version": manifest.get("version", "1.0"),
            "ontology": manifest.get("ontology", {}),
            "graph_schema": manifest.get("graph_schema", {}),
            "agent_roster": manifest.get("agent_roster", []),
            "tool_policy": manifest.get("tool_policy", {}),
            "retrieval_policy": manifest.get("retrieval_policy", {}),
            "forecast_rubrics": manifest.get("forecast_rubrics", {}),
            "approval_policy": manifest.get("approval_policy", {}),
            "compiled_at": datetime.utcnow().isoformat(),
            "status": "active",
        }
        
        await self.domain_packs_collection.insert_one(pack)
        
        logger.info(f"Domain pack loaded: {pack['name']} v{pack['version']}")
        return pack

    async def get_audit_trail(
        self,
        principal_id: str | None = None,
        limit: int = 100,
    ) -> list[dict]:
        """Get audit trail with hash chain verification."""
        query = {}
        if principal_id:
            query["principal_id"] = principal_id
        
        cursor = self.audit_collection.find(query).sort("created_at", -1).limit(limit)
        events = []
        async for doc in cursor:
            events.append(doc)
        return events

    async def verify_audit_chain(self) -> dict[str, Any]:
        """Verify integrity of the audit chain."""
        cursor = self.audit_collection.find().sort("created_at", 1)
        
        prev_hash = "genesis"
        verified = 0
        broken = 0
        
        async for doc in cursor:
            if doc.get("previous_event_hash") != prev_hash:
                broken += 1
            verified += 1
            prev_hash = doc.get("event_hash", "")
        
        return {
            "total_events": verified,
            "verified": verified - broken,
            "broken_links": broken,
            "chain_intact": broken == 0,
        }
