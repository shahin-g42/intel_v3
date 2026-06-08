"""Database and infrastructure clients.

Lazy-initialized, singleton-cached clients for all data stores.
Supports connection pool warm-up at startup.
"""

from __future__ import annotations

import httpx
from functools import lru_cache
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
    from redis.asyncio import Redis
    from qdrant_client import QdrantClient
    from falkordb import FalkorDB


# ──────────────────────────────────────────────
# MongoDB (async, via motor)
# ──────────────────────────────────────────────

@lru_cache
def get_mongodb_client() -> AsyncIOMotorClient:
    from motor.motor_asyncio import AsyncIOMotorClient
    from intel_core.settings import settings
    return AsyncIOMotorClient(settings.mongodb_dsn)


async def get_mongodb():
    """Get the MongoDB database client.
    
    Returns the Motor client so services can select their own database.
    Usage: client = await get_mongodb(); db = client["intel_v3"]
    """
    return get_mongodb_client()


# ──────────────────────────────────────────────
# Redis (async)
# ──────────────────────────────────────────────

@lru_cache
def get_redis() -> Redis:
    from redis.asyncio import Redis as AsyncRedis
    from intel_core.settings import settings
    return AsyncRedis.from_url(settings.redis_url, decode_responses=True)


# ──────────────────────────────────────────────
# Qdrant (vector store)
# ──────────────────────────────────────────────

@lru_cache
def get_qdrant_client() -> QdrantClient:
    from qdrant_client import QdrantClient
    from intel_core.settings import settings
    return QdrantClient(
        host=settings.qdrant_host,
        port=settings.qdrant_port,
        grpc_port=settings.qdrant_grpc_port,
        api_key=settings.qdrant_api_key or None,
        prefer_grpc=True,
    )


# Alias for backward compatibility
get_qdrant = get_qdrant_client


# ──────────────────────────────────────────────
# HugeGraph (canonical graph, Gremlin)
# ──────────────────────────────────────────────

class HugeGraphClient:
    """HTTP client for HugeGraph REST/Gremlin API."""

    def __init__(self, base_url: str, graph_name: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.graph_name = graph_name
        self._http: httpx.AsyncClient | None = None

    async def _get_http(self) -> httpx.AsyncClient:
        if self._http is None or self._http.is_closed:
            self._http = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=10.0,
                headers={"Accept-Encoding": "gzip, deflate"},
            )
        return self._http

    async def gremlin(self, query: str) -> dict:
        http = await self._get_http()
        # HugeGraph 1.3.0 uses <graph_name>.traversal() as the traversal source
        traversal = f"{self.graph_name}.traversal()"
        # Rewrite bare "g." to the correct traversal source
        fixed_query = query.replace("g.", f"{traversal}.")
        resp = await http.post(
            "/gremlin",
            json={"gremlin": fixed_query, "bindings": {}, "language": "gremlin-groovy"},
        )
        resp.raise_for_status()
        body = resp.json()
        # Normalize: HugeGraph returns {"result":{"data":[...]}} — flatten to {"data":[...]}
        result = body.get("result", body)
        return {"data": result.get("data", []), "requestId": body.get("requestId", "")}

    async def get_vertex(self, vertex_id: str) -> dict:
        http = await self._get_http()
        resp = await http.get(f"/graphs/{self.graph_name}/vertices/{vertex_id}")
        resp.raise_for_status()
        return resp.json()

    async def create_vertex(self, label: str, properties: dict) -> dict:
        http = await self._get_http()
        resp = await http.post(
            f"/graphs/{self.graph_name}/vertices",
            json={"label": label, "properties": properties},
        )
        resp.raise_for_status()
        return resp.json()

    async def create_edge(self, source_id: str, target_id: str, label: str, properties: dict) -> dict:
        http = await self._get_http()
        resp = await http.post(
            f"/graphs/{self.graph_name}/edges",
            json={
                "outV": source_id,
                "inV": target_id,
                "label": label,
                "properties": properties,
            },
        )
        resp.raise_for_status()
        return resp.json()

    async def close(self) -> None:
        if self._http and not self._http.is_closed:
            await self._http.aclose()


@lru_cache
def get_hugegraph_client() -> HugeGraphClient:
    from intel_core.settings import settings
    return HugeGraphClient(settings.hugegraph_url, settings.hugegraph_graph_name)


# ──────────────────────────────────────────────
# FalkorDB (hot graph, Cypher, 496x faster)
# ──────────────────────────────────────────────

@lru_cache
def get_falkordb_client() -> FalkorDB:
    from falkordb import FalkorDB
    from intel_core.settings import settings
    return FalkorDB(
        host=settings.falkordb_host,
        port=settings.falkordb_port,
    )


def get_falkordb_graph():
    """Get or create the hot graph instance."""
    from intel_core.settings import settings
    client = get_falkordb_client()
    return client.select_graph(settings.falkordb_graph_name)


# ──────────────────────────────────────────────
# MinIO (artifact storage)
# ──────────────────────────────────────────────

@lru_cache
def get_minio_client():
    from minio import Minio
    from intel_core.settings import settings
    return Minio(
        settings.minio_endpoint,
        access_key=settings.minio_access_key,
        secret_key=settings.minio_secret_key,
        secure=settings.minio_secure,
    )


# ──────────────────────────────────────────────
# Kafka (event bus)
# ──────────────────────────────────────────────

async def get_kafka_producer():
    from confluent_kafka import Producer
    from intel_core.settings import settings
    return Producer({"bootstrap.servers": settings.kafka_bootstrap_servers})


def get_kafka_consumer(group_id: str, topics: list[str]):
    from confluent_kafka import Consumer
    from intel_core.settings import settings
    consumer = Consumer({
        "bootstrap.servers": settings.kafka_bootstrap_servers,
        "group.id": group_id,
        "auto.offset.reset": settings.kafka_auto_offset_reset,
    })
    consumer.subscribe(topics)
    return consumer


# ──────────────────────────────────────────────
# SearXNG (metasearch engine)
# ──────────────────────────────────────────────

class SearXNGClient:
    """HTTP client for SearXNG metasearch."""

    def __init__(self, base_url: str) -> None:
        self.base_url = base_url.rstrip("/")

    async def search(self, query: str, categories: list[str] | None = None, num_results: int = 10, max_results: int = 10, **kwargs) -> list[dict]:
        async with httpx.AsyncClient(timeout=10.0) as client:
            params: dict = {"q": query, "format": "json", "number_of_results": max(num_results, max_results)}
            if categories:
                params["categories"] = ",".join(categories)
            resp = await client.get(
                f"{self.base_url}/search",
                params=params,
            )
            resp.raise_for_status()
            data = resp.json()
            return data.get("results", [])

    async def close(self) -> None:
        pass


@lru_cache
def get_searxng_client() -> SearXNGClient:
    from intel_core.settings import settings
    return SearXNGClient(settings.searxng_url)


# ──────────────────────────────────────────────
# Vane (AI search platform)
# ──────────────────────────────────────────────

class VaneClient:
    """HTTP client for Vane AI search."""

    def __init__(self, base_url: str) -> None:
        self.base_url = base_url.rstrip("/")

    async def search(self, query: str, num_results: int = 10) -> list[dict]:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(
                f"{self.base_url}/api/search",
                json={"query": query, "num_results": num_results},
            )
            resp.raise_for_status()
            data = resp.json()
            return data.get("results", [])

    async def deep_research(self, query: str, max_results: int = 20, timeout: int = 60, **kwargs) -> dict:
        async with httpx.AsyncClient(timeout=float(timeout)) as client:
            resp = await client.post(
                f"{self.base_url}/api/deep-research",
                json={"query": query, "max_results": max_results},
            )
            resp.raise_for_status()
            return resp.json()

    async def close(self) -> None:
        pass


@lru_cache
def get_vane_client() -> VaneClient:
    from intel_core.settings import settings
    return VaneClient(settings.vane_api_url)


# ──────────────────────────────────────────────
# Connection Pool Warm-Up
# ──────────────────────────────────────────────

async def warm_connection_pools() -> None:
    """Pre-warm all database connections at startup (v1 lesson)."""
    import structlog
    logger = structlog.get_logger()

    # MongoDB
    try:
        client = await get_mongodb()
        await client.admin.command("ping")
        logger.info("connection_pool.warmed", store="mongodb")
    except Exception as e:
        logger.warning("connection_pool.warm_failed", store="mongodb", error=str(e))

    # Redis
    try:
        r = get_redis()
        await r.ping()
        logger.info("connection_pool.warmed", store="redis")
    except Exception as e:
        logger.warning("connection_pool.warm_failed", store="redis", error=str(e))

    # Qdrant
    try:
        q = get_qdrant_client()
        q.get_collections()
        logger.info("connection_pool.warmed", store="qdrant")
    except Exception as e:
        logger.warning("connection_pool.warm_failed", store="qdrant", error=str(e))

    # FalkorDB
    try:
        get_falkordb_client()
        logger.info("connection_pool.warmed", store="falkordb")
    except Exception as e:
        logger.warning("connection_pool.warm_failed", store="falkordb", error=str(e))

    # HugeGraph
    try:
        get_hugegraph_client()
        logger.info("connection_pool.warmed", store="hugegraph")
    except Exception as e:
        logger.warning("connection_pool.warm_failed", store="hugegraph", error=str(e))

    logger.info("connection_pool.all_warmed")
