"""Diagnostic script: verify all knowledge stores are connected and returning data."""
import asyncio

from intel_core.toolkits.graph_rag import GraphRAGToolkit


async def test():
    rag = GraphRAGToolkit()

    # Vector search (Qdrant)
    print("=== VECTOR SEARCH (Qdrant) ===")
    v = await rag.vector_search(
        "perfume kiosks airports market",
        topic_id="topic_dbdb6981a7e7",
        limit=3,
        score_threshold=0.2,
    )
    print(f"Hits: {v.get('count', 0)}")
    for h in v.get("hits", [])[:3]:
        p = h.get("payload", {})
        score = h.get("score", 0)
        source = p.get("source_name", "?")[:60]
        print(f"  score={score:.3f} source={source}")
    if v.get("error"):
        print(f"ERROR: {v['error']}")

    # Graph search (HugeGraph)
    print()
    print("=== GRAPH SEARCH (HugeGraph) ===")
    hg = await rag.graph_search("perfume kiosk airport", store="hugegraph", limit=3)
    ents = hg.get("entities", [])
    print(f"Entities: {len(ents)}")
    for e in ents[:3]:
        name = e.get("name", e.get("properties", {}).get("name", "?"))
        if isinstance(name, list):
            name = name[0] if name else "?"
        print(f"  entity: {str(name)[:80]}")
    if hg.get("error"):
        print(f"ERROR: {hg['error']}")

    # Graph search (FalkorDB)
    print()
    print("=== GRAPH SEARCH (FalkorDB) ===")
    fb = await rag.graph_search("perfume kiosk", store="falkordb", limit=3)
    ents = fb.get("entities", [])
    print(f"Entities: {len(ents)}")
    for e in ents[:3]:
        name = e.get("name", "?")
        content = str(e.get("content", ""))[:80]
        print(f"  entity: name={str(name)[:40]} content={content}")
    if fb.get("error"):
        print(f"ERROR: {fb['error']}")

    # HotInsight (FalkorDB)
    print()
    print("=== HOT INSIGHT (FalkorDB) ===")
    hi = await rag.hot_insight_lookup("topic_dbdb6981a7e7", "test_hash")
    print(f"Found: {hi.get('found', False)}")
    if hi.get("error"):
        print(f"ERROR: {hi['error']}")

    print()
    print("=== SUMMARY ===")
    qdrant_ok = v.get("count", 0) > 0 and not v.get("error")
    hg_ok = not hg.get("error")
    fb_ok = not fb.get("error")
    print(f"Qdrant:     {'OK' if qdrant_ok else 'FAIL'} ({v.get('count', 0)} hits)")
    print(f"HugeGraph:  {'OK' if hg_ok else 'FAIL'} ({len(hg.get('entities', []))} entities)")
    print(f"FalkorDB:   {'OK' if fb_ok else 'FAIL'} ({len(fb.get('entities', []))} entities)")


asyncio.run(test())
