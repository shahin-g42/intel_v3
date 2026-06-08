"""Verify complete deployment topology."""

import asyncio
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

EXPECTED_SERVICES = [
    ("api-gateway", 8000),
    ("interface-agent", 8001),
    ("topic-manager", 8002),
    ("exploration-swarm", 8003),
    ("knowledge-enhancer", 8004),
    ("vectorization-service", 8005),
    ("graph-builder", 8006),
    ("verification-service", 8007),
    ("pipeline-orchestrator", 8008),
    ("governance-service", 8010),
    ("rich-response-orchestrator", 8011),
    ("forecasting-engine", 8012),
    ("simulation-engine", 8013),
    ("agentic-orchestrator", 8014),
    ("self-evolution-engine", 8015),
]


async def verify_topology():
    import httpx

    logger.info("Verifying Intel V3 topology...")
    logger.info(f"Expected: {len(EXPECTED_SERVICES)} application services")

    healthy = []
    unhealthy = []

    async with httpx.AsyncClient(timeout=5.0) as client:
        for name, port in EXPECTED_SERVICES:
            try:
                resp = await client.get(f"http://localhost:{port}/health")
                if resp.status_code == 200:
                    healthy.append((name, port))
                    logger.info(f"  [OK]   {name} :{port}")
                else:
                    unhealthy.append((name, port, resp.status_code))
                    logger.warning(f"  [WARN] {name} :{port} -> {resp.status_code}")
            except Exception as e:
                unhealthy.append((name, port, str(e)))
                logger.error(f"  [FAIL] {name} :{port} -> {e}")

    logger.info(f"\nTopology: {len(healthy)}/{len(EXPECTED_SERVICES)} healthy")
    return len(healthy), len(unhealthy)


if __name__ == "__main__":
    asyncio.run(verify_topology())
