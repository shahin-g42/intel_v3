"""Seed admin and user accounts with PrincipalContext."""

import asyncio
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

SAMPLE_USERS = [
    {"principal_id": "admin-001", "name": "System Admin", "role": "admin", "tenant_id": "default"},
    {"principal_id": "analyst-001", "name": "Lead Analyst", "role": "analyst", "tenant_id": "default"},
    {"principal_id": "reviewer-001", "name": "Content Reviewer", "role": "reviewer", "tenant_id": "default"},
]


async def seed_users():
    from intel_core.clients import get_mongodb
    from datetime import datetime

    mongo = await get_mongodb()
    db = mongo["intel_v3"]
    users = db["users"]

    for user in SAMPLE_USERS:
        doc = {
            **user,
            "trust_tier": "high" if user["role"] == "admin" else "medium",
            "domain_scopes": ["*"],
            "tool_scopes": ["*"],
            "created_at": datetime.utcnow().isoformat(),
        }
        await users.insert_one(doc)
        logger.info(f"Seeded user: {user[\"name\"]} ({user[\"role\"]})")

    logger.info(f"Seeded {len(SAMPLE_USERS)} users")


if __name__ == "__main__":
    asyncio.run(seed_users())
