"""Quick database stats check for e2e evaluation."""
import asyncio
from intel_core.clients import get_mongodb


async def check():
    client = await get_mongodb()
    db = client["intel_v3"]

    print("=== Intel V3 Database Stats ===")
    for coll in ["topics", "evidence_chunks", "evidence_packs",
                 "verification_results", "research_runs"]:
        count = await db[coll].count_documents({})
        print(f"  {coll}: {count}")

    # Topic statuses
    print("\n=== Topic Status Distribution ===")
    pipeline = [
        {"$group": {"_id": "$status", "count": {"$sum": 1}}}
    ]
    async for doc in db.topics.aggregate(pipeline):
        print(f"  {doc['_id']}: {doc['count']}")

    # Verification scores
    print("\n=== Verification Scores ===")
    async for doc in db.verification_results.find({}, {"topic_id": 1, "verification_score": 1, "all_gates_passed": 1}):
        tid = doc.get("topic_id", "?")
        score = doc.get("verification_score", 0)
        gates = doc.get("all_gates_passed", False)
        print(f"  {tid}: score={score:.2f} gates_passed={gates}")

    # Evidence pack quality
    print("\n=== Evidence Pack Quality ===")
    async for doc in db.evidence_packs.find({}, {"topic_id": 1, "quality_score": 1, "summary_content": 1}):
        tid = doc.get("topic_id", "?")
        qs = doc.get("quality_score", 0)
        has_summary = bool(doc.get("summary_content", "").strip())
        sources = len(doc.get("sources", []))
        claims = len(doc.get("provenance_claims", []))
        print(f"  {tid}: quality={qs:.2f} sources={sources} claims={claims} has_summary={has_summary}")


asyncio.run(check())
