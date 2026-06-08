"""Governance Toolkit — Audit logging, permission checks, decision room operations."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

import structlog
from agno.tools import Toolkit

from intel_core.models.governance import AuditEvent

logger = structlog.get_logger()


class GovernanceToolkit(Toolkit):
    """Governance toolkit for audit, RBAC, and decision operations."""

    def __init__(self) -> None:
        super().__init__(name="governance")
        self.register(self.log_audit_event)
        self.register(self.check_permission)
        self.register(self.create_decision_room)
        self.register(self.get_audit_chain)

    async def log_audit_event(
        self,
        principal_id: str,
        tenant_id: str,
        action: str,
        resource_type: str,
        resource_id: str,
        details: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """Record a hash-chained audit event.

        Args:
            principal_id: Who performed the action.
            tenant_id: Tenant context.
            action: Action performed (e.g., "topic.delete").
            resource_type: Type of resource (e.g., "topic").
            resource_id: ID of the resource.
            details: Additional event details.

        Returns:
            The created audit event.
        """
        event = AuditEvent(
            event_id=str(uuid.uuid4()),
            principal_id=principal_id,
            tenant_id=tenant_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            details=details or {},
        )
        event_hash = event.compute_hash()

        try:
            from intel_core.clients import get_mongodb
            db = get_mongodb()
            await db.audit_events.insert_one({
                "event_id": event.event_id,
                "principal_id": event.principal_id,
                "tenant_id": event.tenant_id,
                "action": event.action,
                "resource_type": event.resource_type,
                "resource_id": event.resource_id,
                "details": event.details,
                "event_hash": event_hash,
                "created_at": event.created_at,
            })
            return {"success": True, "event_id": event.event_id, "hash": event_hash}
        except Exception as e:
            logger.error("audit_log.failed", error=str(e))
            return {"success": False, "error": str(e)}

    async def check_permission(
        self, principal_id: str, action: str, resource_type: str
    ) -> dict[str, Any]:
        """Check if a principal has permission for an action.

        Args:
            principal_id: Principal to check.
            action: Action to check.
            resource_type: Resource type.

        Returns:
            Permission check result.
        """
        try:
            from intel_core.clients import get_mongodb
            db = get_mongodb()
            principal = await db.principals.find_one({"principal_id": principal_id})
            if not principal:
                return {"allowed": False, "reason": "principal_not_found"}

            role = principal.get("role", "viewer")
            # Simple RBAC: admin can do anything, others need specific grants
            if role == "admin":
                return {"allowed": True}

            grants = await db.rbac_grants.find_one({
                "role": role,
                "action": action,
                "resource_type": resource_type,
            })
            return {"allowed": grants is not None}
        except Exception as e:
            logger.error("permission_check.failed", error=str(e))
            return {"allowed": False, "error": str(e)}

    async def create_decision_room(
        self, topic_id: str, question: str, options: list[dict[str, str]]
    ) -> dict[str, Any]:
        """Create a decision room for structured decision-making.

        Args:
            topic_id: Related topic.
            question: Decision question.
            options: List of option dicts.

        Returns:
            Created decision room.
        """
        room_id = str(uuid.uuid4())
        try:
            from intel_core.clients import get_mongodb
            db = get_mongodb()
            doc = {
                "room_id": room_id,
                "topic_id": topic_id,
                "question": question,
                "options": options,
                "status": "open",
                "created_at": datetime.utcnow(),
            }
            await db.decision_rooms.insert_one(doc)
            return {"success": True, "room_id": room_id}
        except Exception as e:
            logger.error("create_decision_room.failed", error=str(e))
            return {"success": False, "error": str(e)}

    async def get_audit_chain(
        self, resource_id: str, limit: int = 50
    ) -> dict[str, Any]:
        """Get the audit chain for a resource.

        Args:
            resource_id: Resource to get audit trail for.
            limit: Max events to return.

        Returns:
            Audit trail events.
        """
        try:
            from intel_core.clients import get_mongodb
            db = get_mongodb()
            cursor = db.audit_events.find(
                {"resource_id": resource_id}
            ).sort("created_at", -1).limit(limit)
            events = await cursor.to_list(length=limit)
            return {"events": events, "count": len(events)}
        except Exception as e:
            logger.error("get_audit_chain.failed", error=str(e))
            return {"events": [], "error": str(e)}
