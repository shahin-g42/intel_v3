"""End-to-end Jarvis query test across all 4 layers."""

import asyncio
import logging
import time

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def test_jarvis():
    import httpx

    logger.info("Testing Jarvis — All 4 Layers")
    logger.info("=" * 50)

    queries = [
        ("flash", "What is nuclear energy?"),
        ("standard", "Explain the current state of AI safety standards"),
        ("pro", "Deep analysis of quantum computing competition between nations"),
    ]

    async with httpx.AsyncClient(timeout=30.0) as client:
        for mode, query in queries:
            start = time.time()
            try:
                resp = await client.post(
                    "http://localhost:8001/api/v3/jarvis/query",
                    json={"query": query, "execution_mode": mode},
                )
                elapsed = (time.time() - start) * 1000
                status = "OK" if resp.status_code == 200 else f"FAIL ({resp.status_code})"
                logger.info(f"  [{status}] Mode={mode}: {elapsed:.0f}ms — {query[:50]}")
            except Exception as e:
                elapsed = (time.time() - start) * 1000
                logger.error(f"  [ERROR] Mode={mode}: {elapsed:.0f}ms — {e}")

    logger.info("=" * 50)
    logger.info("Jarvis test complete!")


if __name__ == "__main__":
    asyncio.run(test_jarvis())
