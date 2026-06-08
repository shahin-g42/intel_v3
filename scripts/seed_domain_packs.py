"""Load sample domain pack YAML manifests."""

import asyncio
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

SAMPLE_PACKS = [
    {
        "name": "energy",
        "version": "1.0",
        "ontology": {"entities": ["NuclearPlant", "EnergyPolicy", "RegulatoryBody"]},
        "graph_schema": {"vertex_labels": ["NuclearPlant", "EnergyPolicy"]},
        "agent_roster": [{"name": "EnergyAnalyst", "model": "default"}],
        "tool_policy": {"allowed_tools": ["vane_search", "graph_rag"]},
        "retrieval_policy": {"max_sources": 50, "min_authority": "tier_3"},
        "approval_policy": {"auto_approve_risk": "medium"},
    },
    {
        "name": "technology",
        "version": "1.0",
        "ontology": {"entities": ["AIModel", "TechCompany", "Standard"]},
        "graph_schema": {"vertex_labels": ["AIModel", "TechCompany"]},
        "agent_roster": [{"name": "TechAnalyst", "model": "default"}],
        "tool_policy": {"allowed_tools": ["vane_search", "graph_rag", "simulation"]},
        "retrieval_policy": {"max_sources": 75, "min_authority": "tier_4"},
        "approval_policy": {"auto_approve_risk": "low"},
    },
]


async def seed_domain_packs():
    from intel_core.clients import get_mongodb
    from intel_core.utils.crypto import generate_id
    from datetime import datetime

    mongo = await get_mongodb()
    db = mongo["intel_v3"]
    packs = db["domain_packs"]

    for pack in SAMPLE_PACKS:
        doc = {
            "pack_id": generate_id("dp"),
            **pack,
            "status": "active",
            "compiled_at": datetime.utcnow().isoformat(),
        }
        await packs.insert_one(doc)
        logger.info(f"Seeded domain pack: {pack[\"name\"]} v{pack[\"version\"]}")

    logger.info(f"Seeded {len(SAMPLE_PACKS)} domain packs")


if __name__ == "__main__":
    asyncio.run(seed_domain_packs())
