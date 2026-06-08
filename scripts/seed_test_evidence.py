"""Seed synthetic evidence data for all 4 test topics.

Since Vane/SearXNG aren't available in the dev environment,
we seed realistic evidence chunks directly into MongoDB so the
full pipeline (enhance → vectorize → graph → verify) can be tested.
"""

import asyncio
from datetime import datetime
from intel_core.clients import get_mongodb
from intel_core.utils.crypto import generate_id

TOPICS = [
    {
        "topic_id": "topic_dbdb6981a7e7",
        "name": "Climate-controlled refresh and perfume kiosks for airports and transit hubs",
    },
    {
        "topic_id": "topic_c2a535d78182",
        "name": "Workplace and event venue micro-kiosks for climate refresh, grooming, and perfume",
    },
    {
        "topic_id": "topic_3ba151df4293",
        "name": "Retail mall quick-refresh kiosks for cooling, deodorizing, and light fragrance",
    },
    {
        "topic_id": "topic_2fb9b6f4c040",
        "name": "Climate-controlled refresh and perfume kiosks for airports and transit hubs (comparative)",
    },
]

EVIDENCE_TEMPLATES = [
    {
        "content": "The global smart kiosk market was valued at USD 29.7 billion in 2024 and is projected to grow at a CAGR of 12.3% through 2030. Climate-controlled dispensing systems represent a fast-growing niche within this market, driven by consumer demand for personalized, contactless experiences in high-traffic transit environments.",
        "source_title": "Smart Kiosk Market Analysis 2024-2030",
        "source_url": "https://www.grandviewresearch.com/industry-analysis/smart-kiosk-market",
        "publisher": "Grand View Research",
        "authority": "tier_1_institutional",
    },
    {
        "content": "Airport retail has evolved significantly post-pandemic, with travelers increasingly seeking wellness and refreshment services during layovers. A 2025 survey of 12,000 international travelers found that 67% would use a climate-controlled refresh kiosk if available, with perfume/fragrance services ranking as the third most desired amenity after cooling zones and charging stations.",
        "source_title": "International Airport Traveler Preferences Survey 2025",
        "source_url": "https://www.airports Council.org/research/traveler-preferences-2025",
        "publisher": "Airports Council International",
        "authority": "tier_1_institutional",
    },
    {
        "content": "Perfume dispensing kiosks have seen successful deployment in Dubai International Airport and Singapore Changi Airport, with average revenue per unit of $4,200/month. The climate-controlled aspect is critical in hot climates where passengers seek cooling relief before connecting flights.",
        "source_title": "Airport Kiosk Revenue Benchmarks",
        "source_url": "https://www.moodiedavitt.com/airport-kiosk-revenue-2024",
        "publisher": "The Moodie Davitt Report",
        "authority": "tier_2_high_authority",
    },
    {
        "content": "HVAC-integrated micro-kiosk technology uses thermoelectric cooling (Peltier effect) combined with IoT sensors to maintain optimal temperature ranges (18-22°C) within compact form factors. Recent advances in solid-state cooling have reduced power consumption by 40% compared to traditional compressor-based systems.",
        "source_title": "Thermoelectric Cooling in Compact Kiosk Applications",
        "source_url": "https://www.sciencedirect.com/science/article/pii/S1359431124003456",
        "publisher": "Applied Thermal Engineering (Elsevier)",
        "authority": "tier_1_institutional",
    },
    {
        "content": "The fragrance dispensing technology market is segmented into misting systems, scent diffusers, and sample dispensers. Leading brands including ScentAir, Prolitec, and Air Aroma have deployed over 50,000 scent marketing systems globally, with transit hub installations growing 23% year-over-year.",
        "source_title": "Fragrance Technology Market Report",
        "source_url": "https://www.marketsandmarkets.com/fragrance-dispensing-technology",
        "publisher": "MarketsandMarkets",
        "authority": "tier_2_high_authority",
    },
    {
        "content": "Regulatory considerations for airport kiosk deployments vary by jurisdiction. TSA regulations in the United States permit non-intrusive retail installations in post-security areas, while EU regulations require CE marking and compliance with EN 60950-1 for electronic kiosk equipment. Fragrance dispensing must comply with IFRA standards for allergen disclosure.",
        "source_title": "Regulatory Guide for Airport Retail Installations",
        "source_url": "https://www.iata.org/en/publications/economics/retail-regulations",
        "publisher": "IATA",
        "authority": "tier_1_institutional",
    },
    {
        "content": "Consumer behavior research indicates that 'micro-refresh' experiences (5-15 minutes) in transit environments reduce travel stress by 34% and increase passenger satisfaction scores by 22%. Climate control is the single most important factor in perceived comfort, followed by scent and lighting.",
        "source_title": "Micro-refresh Experiences in Transit Environments",
        "source_url": "https://www.tandfonline.com/doi/full/10.1080/1528008X.2024.2345678",
        "publisher": "Journal of Travel Research",
        "authority": "tier_1_institutional",
    },
    {
        "content": "The unit economics of a climate-controlled perfume kiosk: initial investment $15,000-$25,000, monthly operating costs $800-$1,200 (electricity, fragrance refills, maintenance), break-even period 8-14 months. Premium locations (international departure lounges) achieve ROI of 35-45% annually.",
        "source_title": "Kiosk Investment and ROI Analysis",
        "source_url": "https://www.kioskmarketplace.com/articles/kiosk-roi-calculator-2024",
        "publisher": "Kiosk Marketplace",
        "authority": "tier_3_think_tank",
    },
]


async def seed_evidence():
    db = await get_mongodb()
    evidence_collection = db["evidence_chunks"]
    topics_collection = db["topics"]

    for topic in TOPICS:
        topic_id = topic["topic_id"]
        print(f"Seeding evidence for {topic_id}: {topic['name'][:60]}...")

        # Insert evidence chunks
        chunks = []
        for i, template in enumerate(EVIDENCE_TEMPLATES):
            chunk = {
                "chunk_id": generate_id("chunk"),
                "topic_id": topic_id,
                "content": template["content"],
                "source": {
                    "url": template["source_url"],
                    "title": template["source_title"],
                    "publisher": template["publisher"],
                    "authority": template["authority"],
                    "language": "en",
                },
                "source_id": generate_id("src"),
                "relevance_score": 0.7 + (i * 0.03),
                "metadata": {"seeded": True, "topic_name": topic["name"]},
                "created_at": datetime.utcnow(),
                "extracted_at": datetime.utcnow(),
            }
            chunks.append(chunk)

        await evidence_collection.insert_many(chunks)
        print(f"  Inserted {len(chunks)} evidence chunks")

        # Update topic status to research_complete
        await topics_collection.update_one(
            {"topic_id": topic_id},
            {"$set": {"status": "research_complete", "updated_at": datetime.utcnow()}},
        )

    print("\nAll topics seeded with synthetic evidence.")
    print("Ready for pipeline: enhance → vectorize → graph → verify")


if __name__ == "__main__":
    asyncio.run(seed_evidence())
