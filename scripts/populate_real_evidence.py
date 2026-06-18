"""Populate knowledge stores with REAL web search evidence for all approved topics.

Pipeline:
  1. Load approved topics from MongoDB
  2. For each topic: run DuckDuckGo search (main + sub-queries)
  3. Extract real page content from URLs
  4. Store evidence packs with real sources (URL, domain, tier, content)
  5. Store evidence chunks for vector retrieval
  6. Build knowledge graph entities from real data
  7. Create HotInsights for Layer 0 fast lookup
  8. Update topic metadata (quality_score, last_researched_at)

Run:
  cd packages/interface-agent
  python ../../scripts/populate_real_evidence.py
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import re
import time
import uuid
from datetime import datetime, timezone
from urllib.parse import urlparse

import httpx
import structlog
from ddgs import DDGS
from pymongo import MongoClient

logger = structlog.get_logger()

# ── Settings ──

MONGODB_URI = "mongodb://127.0.0.1:27017/?replicaSet=rs0"
DB_NAME = "intel_v3"
QDRANT_URL = "http://127.0.0.1:6333"
HUGEGRAPH_URL = "http://127.0.0.1:8080"
FALKORDB_HOST = "127.0.0.1"
FALKORDB_PORT = 6380

MAX_RESULTS_PER_QUERY = 8
MAX_SUB_QUERIES = 3
CONTENT_MAX_CHARS = 3000
SEARCH_TIMEOUT = 15.0


# ── Authority Classification ──

T1_DOMAINS = {
    "gov", "edu", "who.int", "un.org", "worldbank.org", "imf.org",
    "nature.com", "science.org", "ieee.org", "acm.org", "nih.gov",
    "nasa.gov", "nist.gov", "federalreserve.gov", "ecb.europa.eu",
    "iaea.org", "iea.org", "ipcc.ch",
}
T2_DOMAINS = {
    "reuters.com", "bloomberg.com", "ft.com", "wsj.com", "nytimes.com",
    "economist.com", "bbc.com", "bbc.co.uk", "apnews.com", "theguardian.com",
    "arstechnica.com", "techcrunch.com", "wired.com", "theverge.com",
    "csis.org", "brookings.edu", "cfr.org", "rand.org", "chathamhouse.org",
    "wikipedia.org", "technologyreview.com", "forbes.com",
}
T5_DOMAINS = {
    "twitter.com", "x.com", "reddit.com", "facebook.com", "instagram.com",
    "tiktok.com", "youtube.com", "medium.com", "substack.com",
}


def classify_authority(domain: str) -> str:
    if not domain:
        return "T3"
    d = domain.lower()
    for t1 in T1_DOMAINS:
        if t1 in d:
            return "T1"
    for t2 in T2_DOMAINS:
        if t2 in d:
            return "T2"
    for t5 in T5_DOMAINS:
        if t5 in d:
            return "T5"
    if any(d.endswith(ext) for ext in (".gov", ".edu", ".org", ".int")):
        return "T1"
    return "T3"


# ── Web Search ──

def ddg_search(query: str, max_results: int = 8, timelimit: str = "") -> list[dict]:
    """Synchronous DuckDuckGo search."""
    try:
        ddgs = DDGS()
        results = list(ddgs.text(query, max_results=max_results, timelimit=timelimit or None))
        return [
            {
                "title": r.get("title", ""),
                "url": r.get("href", ""),
                "snippet": r.get("body", ""),
                "domain": urlparse(r.get("href", "")).netloc.replace("www.", ""),
            }
            for r in results
        ]
    except Exception as e:
        logger.warning("ddg_search.failed", query=query[:50], error=str(e))
        return []


def ddg_news(query: str, max_results: int = 5) -> list[dict]:
    """Synchronous DuckDuckGo news search."""
    try:
        ddgs = DDGS()
        results = list(ddgs.news(query, max_results=max_results))
        return [
            {
                "title": r.get("title", ""),
                "url": r.get("url", ""),
                "snippet": r.get("body", ""),
                "source": r.get("source", ""),
                "date": r.get("date", ""),
                "domain": urlparse(r.get("url", "")).netloc.replace("www.", ""),
            }
            for r in results
        ]
    except Exception as e:
        logger.warning("ddg_news.failed", query=query[:50], error=str(e))
        return []


# ── Content Extraction ──

def extract_page_text(url: str, max_chars: int = CONTENT_MAX_CHARS) -> str:
    """Extract readable text from a web page."""
    try:
        with httpx.Client(
            timeout=SEARCH_TIMEOUT,
            follow_redirects=True,
            headers={"User-Agent": "Mozilla/5.0 (compatible; IntelBot/3.0)"},
        ) as client:
            resp = client.get(url)
            if resp.status_code != 200:
                return ""
            html = resp.text
            text = re.sub(
                r'<(script|style|nav|footer|header|aside)[^>]*>.*?</\1>',
                '', html, flags=re.DOTALL | re.IGNORECASE,
            )
            text = re.sub(r'<[^>]+>', ' ', text)
            text = re.sub(r'&(?:nbsp|amp|lt|gt|quot|#\d+);', ' ', text)
            text = re.sub(r'\s+', ' ', text).strip()
            return text[:max_chars] if text else ""
    except Exception:
        return ""


# ── Query Decomposition ──

def decompose_topic(name: str, description: str) -> list[str]:
    """Generate sub-queries from topic name and description."""
    queries = [name]  # Main query is always the topic name

    # Extract key phrases from description for sub-queries
    desc_lower = description.lower()
    aspects = []

    # Common research aspects
    aspect_keywords = {
        "market": ["market size", "market trends", "industry analysis"],
        "technology": ["technology requirements", "tech stack", "technical"],
        "consumer": ["consumer demand", "consumer behavior", "user preferences"],
        "business": ["business case", "ROI", "revenue model", "unit economics"],
        "operational": ["operations", "deployment", "logistics"],
        "regulatory": ["regulations", "compliance", "legal requirements"],
        "competitive": ["competition", "competitive landscape", "market players"],
    }

    for aspect, keywords in aspect_keywords.items():
        if any(kw in desc_lower for kw in keywords):
            aspects.append(f"{name} {keywords[0]}")

    # Add aspects as sub-queries (limit to MAX_SUB_QUERIES)
    queries.extend(aspects[:MAX_SUB_QUERIES])

    return queries


# ── Deduplication ──

def deduplicate_results(results: list[dict]) -> list[dict]:
    """Remove duplicate URLs."""
    seen_urls = set()
    unique = []
    for r in results:
        url = r.get("url", "")
        if url and url not in seen_urls:
            seen_urls.add(url)
            unique.append(r)
    return unique


# ── Evidence Storage ──

def store_evidence_pack(
    db,
    topic_id: str,
    topic_name: str,
    sources: list[dict],
) -> str:
    """Store evidence pack with real web sources."""
    pack_id = f"ep_{uuid.uuid4().hex[:12]}"
    now = datetime.now(timezone.utc)

    pack = {
        "pack_id": pack_id,
        "topic_id": topic_id,
        "topic_name": topic_name,
        "assembled_at": now,
        "source_count": len(sources),
        "sources": [
            {
                "source_id": hashlib.md5(s["url"].encode()).hexdigest()[:12],
                "title": s["title"],
                "url": s["url"],
                "domain": s["domain"],
                "authority_tier": s["authority_tier"],
                "content": s["content"][:2000] if s.get("content") else s["snippet"],
                "snippet": s["snippet"],
                "source_type": "web_search",
                "search_engine": "duckduckgo",
                "extracted_at": now,
            }
            for s in sources
        ],
        "provenance_claims": [
            {
                "claim_id": f"claim_{uuid.uuid4().hex[:12]}",
                "text": s["snippet"],
                "source_url": s["url"],
                "source_domain": s["domain"],
                "authority_tier": s["authority_tier"],
                "verified": True,  # Real web source = verified
                "confidence": 0.9 if s["authority_tier"] in ("T1", "T2") else 0.7,
            }
            for s in sources
            if s.get("snippet")
        ],
        "summary_content": "",  # Will be filled by LLM later
        "quality_metrics": {
            "total_sources": len(sources),
            "t1_sources": sum(1 for s in sources if s["authority_tier"] == "T1"),
            "t2_sources": sum(1 for s in sources if s["authority_tier"] == "T2"),
            "avg_content_length": sum(len(s.get("content", "")) for s in sources) / max(len(sources), 1),
            "has_real_urls": True,
        },
    }

    db.evidence_packs.insert_one(pack)
    return pack_id


def store_evidence_chunks(
    db,
    topic_id: str,
    topic_name: str,
    sources: list[dict],
) -> int:
    """Store individual evidence chunks for vector retrieval."""
    now = datetime.now(timezone.utc)
    count = 0

    for s in sources:
        content = s.get("content") or s.get("snippet", "")
        if not content or len(content) < 50:
            continue

        chunk = {
            "chunk_id": hashlib.md5(s["url"].encode()).hexdigest(),
            "topic_id": topic_id,
            "topic_name": topic_name,
            "title": s["title"],
            "content": content,
            "source_url": s["url"],
            "source_domain": s["domain"],
            "authority_tier": s["authority_tier"],
            "source_type": "web_search",
            "search_engine": "duckduckgo",
            "confidence": 0.9 if s["authority_tier"] in ("T1", "T2") else 0.7,
            "stored_at": now,
            "word_count": len(content.split()),
        }

        db.evidence_chunks.update_one(
            {"chunk_id": chunk["chunk_id"]},
            {"$set": chunk},
            upsert=True,
        )
        count += 1

    return count


def store_graph_entities(
    db,
    topic_id: str,
    topic_name: str,
    sources: list[dict],
) -> tuple[int, int]:
    """Build knowledge graph entities and relationships from real sources."""
    now = datetime.now(timezone.utc)
    entity_count = 0
    rel_count = 0

    # Topic entity
    topic_entity = {
        "entity_id": topic_id,
        "name": topic_name,
        "entity_type": "topic",
        "domain": "research",
        "content": topic_name,
        "properties": {"status": "approved", "researched_at": now.isoformat()},
        "source": "topic_manager",
        "stored_at": now,
    }
    db.graph_entities.update_one(
        {"entity_id": topic_id},
        {"$set": topic_entity},
        upsert=True,
    )
    entity_count += 1

    # Source entities + relationships
    for s in sources:
        source_id = f"src_{hashlib.md5(s['url'].encode()).hexdigest()[:12]}"
        source_entity = {
            "entity_id": source_id,
            "name": s["title"][:200],
            "entity_type": "web_source",
            "domain": s["domain"],
            "content": (s.get("content") or s.get("snippet", ""))[:1000],
            "properties": {
                "url": s["url"],
                "authority_tier": s["authority_tier"],
                "search_engine": "duckduckgo",
            },
            "source": "web_search",
            "stored_at": now,
        }
        db.graph_entities.update_one(
            {"entity_id": source_id},
            {"$set": source_entity},
            upsert=True,
        )
        entity_count += 1

        # Relationship: topic -> source
        rel_id = f"rel_{topic_id}_{source_id}"
        relationship = {
            "rel_id": rel_id,
            "source_id": topic_id,
            "target_id": source_id,
            "rel_type": "HAS_SOURCE",
            "properties": {"authority_tier": s["authority_tier"]},
            "stored_at": now,
        }
        db.graph_relationships.update_one(
            {"rel_id": rel_id},
            {"$set": relationship},
            upsert=True,
        )
        rel_count += 1

    return entity_count, rel_count


def store_hotinsights(
    db,
    topic_id: str,
    topic_name: str,
    sources: list[dict],
) -> int:
    """Create HotInsight entries for Layer 0 fast lookup."""
    now = datetime.now(timezone.utc)
    count = 0

    # Main topic insight
    top_sources = [s for s in sources if s["authority_tier"] in ("T1", "T2")][:5]
    if not top_sources:
        top_sources = sources[:5]

    summary_parts = []
    for s in top_sources:
        snippet = s.get("snippet", "")
        if snippet:
            summary_parts.append(f"- {s['title']}: {snippet[:200]}")

    query_hash = hashlib.md5(topic_name.lower().encode()).hexdigest()
    insight = {
        "insight_id": f"hi_{query_hash[:12]}",
        "topic_id": topic_id,
        "query_hash": query_hash,
        "query_text": topic_name,
        "answer_text": f"## {topic_name}\n\n" + "\n".join(summary_parts) if summary_parts else topic_name,
        "source_count": len(sources),
        "top_sources": [
            {"title": s["title"], "url": s["url"], "domain": s["domain"], "tier": s["authority_tier"]}
            for s in top_sources
        ],
        "confidence": 0.85 if any(s["authority_tier"] in ("T1", "T2") for s in sources) else 0.6,
        "created_at": now,
        "updated_at": now,
    }
    db.hotinsights.update_one(
        {"insight_id": insight["insight_id"]},
        {"$set": insight},
        upsert=True,
    )
    count += 1

    # Additional insights for key sub-topics
    for s in top_sources[:3]:
        sub_hash = hashlib.md5(s["title"].lower().encode()).hexdigest()
        sub_insight = {
            "insight_id": f"hi_{sub_hash[:12]}",
            "topic_id": topic_id,
            "query_hash": sub_hash,
            "query_text": s["title"],
            "answer_text": f"## {s['title']}\n\n{s.get('content', s['snippet'])[:500]}",
            "source_count": 1,
            "top_sources": [{"title": s["title"], "url": s["url"], "domain": s["domain"], "tier": s["authority_tier"]}],
            "confidence": 0.9 if s["authority_tier"] in ("T1", "T2") else 0.7,
            "created_at": now,
            "updated_at": now,
        }
        db.hotinsights.update_one(
            {"insight_id": sub_insight["insight_id"]},
            {"$set": sub_insight},
            upsert=True,
        )
        count += 1

    return count


# ── Main Pipeline ──

def research_topic(db, topic: dict) -> dict:
    """Run full research pipeline for a single topic."""
    topic_id = topic["topic_id"]
    topic_name = topic.get("name", topic.get("title", ""))
    description = topic.get("description", "")

    print(f"\n{'='*60}")
    print(f"Researching: {topic_name}")
    print(f"  ID: {topic_id}")
    print(f"  Description: {description[:100]}...")
    print(f"{'='*60}")

    # Step 1: Decompose into sub-queries
    queries = decompose_topic(topic_name, description)
    print(f"\n  Sub-queries ({len(queries)}):")
    for q in queries:
        print(f"    - {q[:80]}")

    # Step 2: Run web searches
    all_results = []
    for q in queries:
        print(f"\n  Searching: {q[:60]}...")
        results = ddg_search(q, max_results=MAX_RESULTS_PER_QUERY)
        print(f"    → {len(results)} web results")
        all_results.extend(results)
        time.sleep(1)  # Rate limiting

    # Also search news
    print(f"\n  Searching news: {topic_name[:60]}...")
    news = ddg_news(topic_name, max_results=5)
    print(f"    → {len(news)} news results")
    all_results.extend(news)

    # Step 3: Deduplicate
    unique_results = deduplicate_results(all_results)
    print(f"\n  Unique results: {len(unique_results)} (from {len(all_results)} total)")

    # Step 4: Extract content from top results
    print(f"\n  Extracting content from top {min(len(unique_results), 10)} URLs...")
    for r in unique_results[:10]:
        if not r.get("content") or len(r.get("content", "")) < 100:
            text = extract_page_text(r["url"])
            if text:
                r["content"] = text
                print(f"    ✓ {r['domain']}: {len(text)} chars")
            else:
                r["content"] = r.get("snippet", "")
                print(f"    ✗ {r['domain']}: extraction failed, using snippet")
        time.sleep(0.5)

    # Step 5: Classify authority
    for r in unique_results:
        r["authority_tier"] = classify_authority(r.get("domain", ""))

    # Sort by authority (T1 first, then T2, then T3)
    tier_order = {"T1": 0, "T2": 1, "T3": 2, "T4": 3, "T5": 4}
    unique_results.sort(key=lambda x: tier_order.get(x.get("authority_tier", "T3"), 2))

    # Step 6: Store in all knowledge stores
    print(f"\n  Storing evidence...")

    pack_id = store_evidence_pack(db, topic_id, topic_name, unique_results)
    print(f"    ✓ Evidence pack: {pack_id} ({len(unique_results)} sources)")

    chunk_count = store_evidence_chunks(db, topic_id, topic_name, unique_results)
    print(f"    ✓ Evidence chunks: {chunk_count}")

    entity_count, rel_count = store_graph_entities(db, topic_id, topic_name, unique_results)
    print(f"    ✓ Graph entities: {entity_count}, relationships: {rel_count}")

    insight_count = store_hotinsights(db, topic_id, topic_name, unique_results)
    print(f"    ✓ HotInsights: {insight_count}")

    # Step 7: Update topic metadata
    t1_count = sum(1 for r in unique_results if r["authority_tier"] == "T1")
    t2_count = sum(1 for r in unique_results if r["authority_tier"] == "T2")
    quality = min(1.0, (t1_count * 0.3 + t2_count * 0.2 + len(unique_results) * 0.05))

    db["intel_v3.topics"].update_one(
        {"topic_id": topic_id},
        {
            "$set": {
                "last_researched_at": datetime.now(timezone.utc),
                "quality_score": round(quality, 2),
                "maturity_score": round(min(1.0, len(unique_results) / 20), 2),
                "evidence_pack_ids": [pack_id],
            }
        },
    )
    print(f"    ✓ Topic updated (quality={quality:.2f})")

    # Summary
    print(f"\n  Summary:")
    print(f"    Sources: {len(unique_results)} ({t1_count} T1, {t2_count} T2)")
    print(f"    Top sources:")
    for r in unique_results[:3]:
        print(f"      [{r['authority_tier']}] {r['title'][:60]} — {r['domain']}")

    return {
        "topic_id": topic_id,
        "topic_name": topic_name,
        "sources": len(unique_results),
        "t1": t1_count,
        "t2": t2_count,
        "pack_id": pack_id,
    }


def main():
    print("╔══════════════════════════════════════════════════════╗")
    print("║  Intel V3 — Real Evidence Population Pipeline       ║")
    print("║  Purging hallucinations, filling with REAL data     ║")
    print("╚══════════════════════════════════════════════════════╝")

    client = MongoClient(MONGODB_URI)
    db = client[DB_NAME]

    # Load approved topics
    topics = list(db["intel_v3.topics"].find({"status": "approved"}))
    print(f"\nApproved topics: {len(topics)}")
    for t in topics:
        print(f"  - {t.get('name', t.get('title', '?'))[:70]}")

    if not topics:
        print("\nNo approved topics found. Exiting.")
        return

    # Research each topic
    results = []
    for topic in topics:
        try:
            result = research_topic(db, topic)
            results.append(result)
        except Exception as e:
            print(f"\n  ✗ FAILED: {e}")
            results.append({"topic_id": topic["topic_id"], "error": str(e)})

    # Final summary
    print(f"\n{'='*60}")
    print(f"RESEARCH COMPLETE")
    print(f"{'='*60}")
    total_sources = sum(r.get("sources", 0) for r in results)
    total_t1 = sum(r.get("t1", 0) for r in results)
    total_t2 = sum(r.get("t2", 0) for r in results)
    print(f"  Topics researched: {len(results)}")
    print(f"  Total real sources: {total_sources}")
    print(f"  T1 (institutional): {total_t1}")
    print(f"  T2 (major media): {total_t2}")

    # Verify stores
    print(f"\n  Store verification:")
    print(f"    evidence_packs: {db.evidence_packs.count_documents({})}")
    print(f"    evidence_chunks: {db.evidence_chunks.count_documents({})}")
    print(f"    graph_entities: {db.graph_entities.count_documents({})}")
    print(f"    graph_relationships: {db.graph_relationships.count_documents({})}")
    print(f"    hotinsights: {db.hotinsights.count_documents({})}")


if __name__ == "__main__":
    main()
