"""Seed sample topics with full pipeline execution."""

import asyncio
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

SAMPLE_TOPICS = [
    {
        "name": "Nuclear Energy Policy",
        "description": "Global nuclear energy policy developments and regulatory frameworks",
        "domain": "energy",
        "complexity": "high",
    },
    {
        "name": "AI Safety Standards",
        "description": "Emerging AI safety standards and governance frameworks",
        "domain": "technology",
        "complexity": "high",
    },
    {
        "name": "Climate Adaptation Strategies",
        "description": "National and international climate adaptation policies",
        "domain": "environment",
        "complexity": "medium",
    },
    {
        "name": "Quantum Computing Race",
        "description": "Global competition in quantum computing research and investment",
        "domain": "technology",
        "complexity": "high",
    },
    {
        "name": "Supply Chain Resilience",
        "description": "Post-pandemic supply chain restructuring and resilience strategies",
        "domain": "economics",
        "complexity": "medium",
    },
]


async def seed_topics():
    """Seed sample topics into the system."""
    from intel_core.clients import get_mongodb
    from intel_core.utils.crypto import generate_id
    from datetime import datetime

    mongo = await get_mongodb()
    db = mongo["intel_v3"]
    topics = db["topics"]

    for topic_data in SAMPLE_TOPICS:
        topic_id = generate_id("topic")
        doc = {
            "topic_id": topic_id,
            "name": topic_data["name"],
            "description": topic_data["description"],
            "domain": topic_data["domain"],
            "status": "pending",
            "quality_score": 0.0,
            "characteristics": {"complexity": topic_data["complexity"]},
            "tags": [],
            "metadata": {"seeded": True},
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat(),
        }
        await topics.insert_one(doc)
        logger.info(f"Seeded topic: {topic_data[\"name\"]} ({topic_id})")

    logger.info(f"Seeded {len(SAMPLE_TOPICS)} topics")


if __name__ == "__main__":
    asyncio.run(seed_topics())
