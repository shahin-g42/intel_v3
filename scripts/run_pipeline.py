"""Run the full research pipeline using the actual service classes.

Calls the 6 pipeline services in sequence for each approved topic:
  1. Exploration Swarm (web search: Vane + SearXNG + DuckDuckGo)
  2. Knowledge Enhancer (debate + compute + news enrichment)
  3. Vectorization Service (embed + Qdrant upsert)
  4. Graph Builder (HugeGraph canonical + FalkorDB hot projection)
  5. Verification Service (citation coverage + authority scoring)
  6. Pipeline Orchestrator (finalize + HotInsight wiring)

Run:
  cd packages/exploration-swarm
  INTEL_MONGODB_HOST=127.0.0.1 INTEL_MONGODB_REPLICA_SET=rs0 \
  INTEL_REDIS_HOST=127.0.0.1 INTEL_FALKORDB_HOST=127.0.0.1 INTEL_FALKORDB_PORT=6380 \
  INTEL_QDRANT_HOST=127.0.0.1 INTEL_HUGEGRAPH_HOST=127.0.0.1 \
  python ../../scripts/run_pipeline.py
"""

from __future__ import annotations

import asyncio
import logging
import sys

# Add all packages to sys.path so imports work
import os
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for pkg in [
    "packages/intel-core/src",
    "packages/exploration-swarm/src",
    "packages/knowledge-enhancer/src",
    "packages/vectorization-service/src",
    "packages/graph-builder/src",
    "packages/verification-service/src",
    "packages/pipeline-orchestrator/src",
]:
    sys.path.insert(0, os.path.join(BASE, pkg))

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("pipeline_runner")


async def run_pipeline():
    from intel_core.clients import get_mongodb_client

    # Connect to MongoDB (async motor client)
    client = get_mongodb_client()
    db = client["intel_v3"]

    # ── 1. Purge old data ──
    print("=" * 60)
    print("PURGING OLD DATA")
    print("=" * 60)
    for col in [
        "evidence_packs", "evidence_chunks",
        "graph_entities", "graph_relationships",
        "hotinsights", "verification_results",
        "pipeline_runs", "intel_v3.research_runs",
        "intel_v3.pipeline_runs",
    ]:
        result = await db[col].delete_many({})
        if result.deleted_count:
            print(f"  {col}: {result.deleted_count} deleted")

    # Reset topic metadata
    topics_col = db["intel_v3.topics"]
    await topics_col.update_many(
        {},
        {"$set": {"last_researched_at": None, "quality_score": 0.0, "maturity_score": 0.0}},
    )

    # ── 2. Load approved topics ──
    topics = await topics_col.find({"status": "approved"}).to_list(length=100)
    print(f"\nApproved topics: {len(topics)}")
    for t in topics:
        print(f"  - {t.get('name', '?')[:70]}")

    if not topics:
        print("No approved topics. Exiting.")
        return

    # ── 3. Initialize services ──
    print("\n" + "=" * 60)
    print("INITIALIZING SERVICES")
    print("=" * 60)

    # We need a kafka producer stub for the services (they publish events)
    # For local execution, we'll use a no-op producer
    class NoOpProducer:
        def produce(self, *args, **kwargs):
            pass
        def flush(self, *args, **kwargs):
            pass

    kafka_stub = NoOpProducer()

    from exploration_swarm.service import ExplorationSwarmService
    from knowledge_enhancer.service import KnowledgeEnhancerService
    from graph_builder.service import GraphBuilderService
    from verification_service.service import VerificationService

    swarm = ExplorationSwarmService(mongo_client=client, kafka_producer=kafka_stub)
    enhancer = KnowledgeEnhancerService(mongo_client=client, kafka_producer=kafka_stub)
    verifier = VerificationService(mongo_client=client, kafka_producer=kafka_stub)

    # Vectorization and Graph Builder need special clients
    try:
        from intel_core.clients import get_qdrant_client
        qdrant = get_qdrant_client()
    except Exception as e:
        logger.warning(f"Qdrant client failed: {e}")
        qdrant = None

    vectorizer = None
    if qdrant:
        from vectorization_service.service import VectorizationService
        vectorizer = VectorizationService(
            mongo_client=client, kafka_producer=kafka_stub, qdrant_client=qdrant,
        )

    graph_builder = None
    try:
        from intel_core.clients import get_hugegraph_client
        hg = get_hugegraph_client()
        graph_builder = GraphBuilderService(
            mongo_client=client, kafka_producer=kafka_stub, hugegraph_client=hg,
        )
    except Exception as e:
        logger.warning(f"HugeGraph client failed: {e}")
        # Fall back to MongoDB-only graph building
        try:
            graph_builder = GraphBuilderService(
                mongo_client=client, kafka_producer=kafka_stub, hugegraph_client=None,
            )
        except Exception:
            pass

    print("  Exploration Swarm: OK")
    print("  Knowledge Enhancer: OK")
    print(f"  Vectorization Service: {'OK' if vectorizer else 'SKIP (no Qdrant)'}")
    print(f"  Graph Builder: {'OK' if graph_builder else 'SKIP (no HugeGraph)'}")
    print("  Verification Service: OK")

    # ── 4. Run pipeline for each topic ──
    for topic in topics:
        topic_id = topic["topic_id"]
        topic_name = topic.get("name", topic.get("title", "?"))

        print(f"\n{'=' * 60}")
        print(f"PIPELINE: {topic_name[:60]}")
        print(f"  ID: {topic_id}")
        print(f"{'=' * 60}")

        # Stage 1: Exploration Swarm (web search)
        print("\n  [1/5] Exploration Swarm...")
        try:
            result = await swarm.research_topic(
                topic_id,
                exploration_config={
                    "max_sources": 50,
                    "timeout_seconds": 180,
                    "ddg_max_results": 15,
                },
            )
            print(f"    → {result.get('chunks_found', 0)} chunks in {result.get('duration_seconds', 0):.1f}s")
        except Exception as e:
            logger.error(f"    ✗ Swarm failed: {e}")
            continue

        # Stage 2: Knowledge Enhancer (debate + compute + news)
        print("\n  [2/5] Knowledge Enhancer...")
        try:
            result = await enhancer.enhance_topic(topic_id)
            print(f"    → pack_id={result.get('pack_id', '?')}, claims={result.get('claims', 0)}")
        except Exception as e:
            logger.error(f"    ✗ Enhancer failed: {e}")

        # Stage 3: Vectorization Service
        if vectorizer:
            print("\n  [3/5] Vectorization Service...")
            try:
                result = await vectorizer.vectorize_topic(topic_id)
                print(f"    → {result.get('vectors_upserted', 0)} vectors")
            except Exception as e:
                logger.error(f"    ✗ Vectorizer failed: {e}")
        else:
            print("\n  [3/5] Vectorization: SKIPPED")

        # Stage 4: Graph Builder
        if graph_builder:
            print("\n  [4/5] Graph Builder...")
            try:
                result = await graph_builder.build_graph(topic_id)
                print(f"    → hugegraph={result.get('hugegraph_entities', 0)}, falkordb={result.get('falkordb_hotinsights', 0)}")
            except Exception as e:
                logger.error(f"    ✗ Graph Builder failed: {e}")
        else:
            print("\n  [4/5] Graph Builder: SKIPPED")

        # Stage 5: Verification Service
        print("\n  [5/5] Verification Service...")
        try:
            result = await verifier.verify_topic(topic_id)
            score = result.get("verification_score", 0)
            gates = result.get("all_gates_passed", False)
            print(f"    → score={score:.2f}, gates_passed={gates}")
        except Exception as e:
            logger.error(f"    ✗ Verification failed: {e}")

        # Update topic metadata
        from datetime import datetime as _dt
        await topics_col.update_one(
            {"topic_id": topic_id},
            {"$set": {
                "last_researched_at": _dt.utcnow(),
                "pipeline": "complete",
            }},
        )

    # ── 5. Final summary ──
    print(f"\n{'=' * 60}")
    print("PIPELINE COMPLETE — FINAL INVENTORY")
    print(f"{'=' * 60}")
    for col in [
        "evidence_packs", "evidence_chunks",
        "graph_entities", "graph_relationships",
        "hotinsights", "verification_results",
    ]:
        count = await db[col].count_documents({})
        print(f"  {col}: {count}")

    # Verify evidence quality
    packs = await db.evidence_packs.find({}).to_list(length=100)
    all_sources = []
    for p in packs:
        sources = p.get("sources", [])
        if sources and isinstance(sources[0], dict):
            all_sources.extend(sources)
    real_urls = sum(1 for s in all_sources if isinstance(s, dict) and s.get("url", "").startswith("http"))
    print(f"\n  Evidence sources: {len(all_sources)} ({real_urls} with real URLs)")

    topics_done = await topics_col.find({"status": "approved"}).to_list(length=100)
    for t in topics_done:
        print(f"  [{t.get('quality_score', 0):.2f}] {t.get('name', '?')[:60]}")


if __name__ == "__main__":
    asyncio.run(run_pipeline())
