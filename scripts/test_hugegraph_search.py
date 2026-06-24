"""Diagnostic: test HugeGraph text search with individual words."""
import asyncio

from intel_core.clients import get_hugegraph_client
from intel_core.settings import settings


async def test():
    h = get_hugegraph_client()
    gn = settings.hugegraph_graph_name

    # Test with individual words
    for word in ["perfume", "kiosk", "airport", "vending", "nuclear"]:
        q = (
            f"{gn}.traversal().V()"
            f".filter {{it.get().values('content').hasNext() "
            f"&& it.get().values('content').next().toLowerCase().contains('{word}')}}"
            f".limit(5).valueMap(true)"
        )
        r = await h.gremlin(q)
        data = r.get("data", [])
        print(f"{word}: {len(data)} matches")
        for v in data[:2]:
            content = v.get("content", ["?"])
            if isinstance(content, list):
                content = content[0] if content else "?"
            print(f"  -> {str(content)[:80]}")

    # Test the multi-word query approach (use first significant word)
    print("\n--- Multi-word fix test ---")
    query = "perfume kiosks airports market"
    words = query.lower().split()
    # Use the most selective word (longest >= 4 chars)
    best_word = max((w for w in words if len(w) >= 4), key=len, default=words[0])
    q = (
        f"{gn}.traversal().V()"
        f".filter {{it.get().values('content').hasNext() "
        f"&& it.get().values('content').next().toLowerCase().contains('{best_word}')}}"
        f".limit(5).valueMap(true)"
    )
    r = await h.gremlin(q)
    data = r.get("data", [])
    print(f"Best word '{best_word}': {len(data)} matches")
    for v in data[:3]:
        content = v.get("content", ["?"])
        if isinstance(content, list):
            content = content[0] if content else "?"
        print(f"  -> {str(content)[:80]}")


asyncio.run(test())
