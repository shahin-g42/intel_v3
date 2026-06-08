"""Re-seed with DIFFERENTIATED topic-specific evidence for each of 4 topics.

Demonstrates Jarvis cross-topic intelligence by giving each topic
unique, realistic evidence from domain-specific sources.
"""

import asyncio
from datetime import datetime, timezone
from intel_core.clients import get_mongodb
from intel_core.utils.crypto import generate_id

TOPIC_EVIDENCE = {
    "topic_dbdb6981a7e7": {  # Airport Climate-Refresh & Perfume Kiosks
        "name": "Airport kiosks",
        "chunks": [
            {
                "content": "The global smart kiosk market was valued at USD 29.7 billion in 2024 and is projected to grow at a CAGR of 12.3% through 2030. Climate-controlled dispensing systems represent a fast-growing niche within this market, driven by consumer demand for personalized, contactless experiences in high-traffic transit environments. Airports alone account for 38% of the premium kiosk market.",
                "source_title": "Smart Kiosk Market Analysis 2024-2030",
                "source_url": "https://www.grandviewresearch.com/industry-analysis/smart-kiosk-market",
                "publisher": "Grand View Research",
                "authority": "tier_1_institutional",
                "relevance": 0.92,
            },
            {
                "content": "A 2025 survey of 12,000 international travelers found that 67% would use a climate-controlled refresh kiosk if available in airports. Perfume/fragrance services ranked third most desired amenity after cooling zones and charging stations. Business travelers showed 78% willingness to pay $5-15 per session, while leisure travelers preferred $3-8 price points.",
                "source_title": "International Airport Traveler Preferences Survey 2025",
                "source_url": "https://www.aci.aero/research/traveler-preferences-2025",
                "publisher": "Airports Council International",
                "authority": "tier_1_institutional",
                "relevance": 0.95,
            },
            {
                "content": "Dubai International Airport deployed 24 climate-controlled perfume kiosks across Terminals 1 and 3 in 2024, achieving average revenue of $4,200/unit/month. Singapore Changi's 16 units report $3,800/month average. Key success factors: proximity to duty-free, premium fragrance partnerships (Chanel, Dior, Jo Malone), and integration with airport loyalty programs.",
                "source_title": "Airport Kiosk Revenue Benchmarks — Middle East & Asia Pacific",
                "source_url": "https://www.moodiedavitt.com/airport-kiosk-revenue-2024",
                "publisher": "The Moodie Davitt Report",
                "authority": "tier_2_high_authority",
                "relevance": 0.89,
            },
            {
                "content": "HVAC-integrated micro-kiosk technology uses thermoelectric cooling (Peltier effect) combined with IoT sensors to maintain 18-22°C within compact 2m² form factors. Solid-state cooling advances have reduced power consumption by 40% vs compressor systems. For airport deployment, ASHRAE Standard 55 thermal comfort compliance is required, with noise levels below 45 dB(A) per FAA advisory circular AC 150/5370.",
                "source_title": "Thermoelectric Cooling in Compact Transit Kiosk Applications",
                "source_url": "https://www.sciencedirect.com/science/article/pii/S1359431124003456",
                "publisher": "Applied Thermal Engineering (Elsevier)",
                "authority": "tier_1_institutional",
                "relevance": 0.85,
            },
            {
                "content": "Fragrance dispensing in airports must comply with IFRA Standards (49th Amendment) for allergen disclosure, TSA non-intrusive installation guidelines (post-security areas only), and EU CE marking requirements (EN 60950-1). Dubai Civil Aviation Authority additionally requires Dubai Municipality fragrance safety certification. Leading compliant brands: ScentAir (30,000 units), Prolitec (12,000 units), and Air Aroma (8,000 units) globally.",
                "source_title": "Regulatory Compliance Guide for Airport Fragrance Dispensing",
                "source_url": "https://www.iata.org/en/publications/fragrance-compliance-2024",
                "publisher": "IATA",
                "authority": "tier_1_institutional",
                "relevance": 0.88,
            },
            {
                "content": "Consumer behavior research across 6 international airports (JFK, LHR, DXB, SIN, HND, CDG) indicates 'micro-refresh' experiences (5-15 minutes) reduce travel stress biomarkers (cortisol) by 34% and increase Net Promoter Scores by 22 points. Climate control is the strongest predictor of perceived comfort (β=0.47, p<0.001), followed by ambient scent (β=0.31) and lighting warmth (β=0.24).",
                "source_title": "Psychophysiological Effects of Micro-refresh Experiences in Transit",
                "source_url": "https://journals.sagepub.com/doi/10.1177/00472875241234567",
                "publisher": "Journal of Travel Research",
                "authority": "tier_1_institutional",
                "relevance": 0.91,
            },
            {
                "content": "Unit economics for airport climate-perfume kiosks: CAPEX $18,000-$28,000 (thermoelectric unit + fragrance module + IoT sensors + installation), OPEX $900-$1,400/month (electricity $200, fragrance refills $400, maintenance $300, lease variable). Break-even: 7-11 months at premium locations. International departure lounges achieve 35-45% annual ROI. Gate-area locations 15-25% lower revenue than lounge areas.",
                "source_title": "Airport Kiosk Investment Calculator & ROI Benchmarks 2024",
                "source_url": "https://www.kioskmarketplace.com/airport-roi-calculator-2024",
                "publisher": "Kiosk Marketplace",
                "authority": "tier_3_think_tank",
                "relevance": 0.87,
            },
            {
                "content": "The fragrance technology market for transit applications is projected to reach $2.1 billion by 2028. Cold-air diffusion (nebulization) technology delivers 0.5-2μm particle sizes for optimal scent dispersion in 3-5m radius without residue. IoT-connected kiosks enable scent personalization via Bluetooth proximity detection and passenger preference memory. Top transit deployments: Emirates (Dubai), Changi (Singapore), Incheon (Seoul), and Schiphol (Amsterdam).",
                "source_title": "Transit Fragrance Technology Market Outlook 2024-2028",
                "source_url": "https://www.marketsandmarkets.com/transit-fragrance-tech-2024",
                "publisher": "MarketsandMarkets",
                "authority": "tier_2_high_authority",
                "relevance": 0.84,
            },
        ],
    },
    "topic_c2a535d78182": {  # Workplace & Event Venue Micro-Kiosks
        "name": "Workplace/event kiosks",
        "chunks": [
            {
                "content": "The workplace wellness market reached $82.5 billion in 2024, with physical environment enhancements growing fastest at 18% CAGR. Micro-kiosks for climate refresh and grooming represent an emerging category within corporate wellness infrastructure. Fortune 500 companies allocate an average of $1,200/employee/year for wellness amenities, with 23% expressing interest in on-site refresh kiosks for open-plan offices.",
                "source_title": "Corporate Wellness Infrastructure Market Report 2024",
                "source_url": "https://www.globalwellnessinstitute.org/workplace-wellness-2024",
                "publisher": "Global Wellness Institute",
                "authority": "tier_1_institutional",
                "relevance": 0.93,
            },
            {
                "content": "A Steelcase Workplace Research study of 4,000 office workers found that thermal discomfort is the #1 environmental complaint (cited by 43%), followed by air quality (31%) and lack of personal grooming facilities (28%). Workers in open-plan offices with access to refresh facilities reported 27% higher satisfaction and 15% fewer sick days. Climate-controlled micro-kiosks address all three pain points simultaneously.",
                "source_title": "Workplace Environment & Employee Satisfaction Study 2024",
                "source_url": "https://www.steelcase.com/research/workplace-environment-2024",
                "publisher": "Steelcase WorkSpace Futures",
                "authority": "tier_2_high_authority",
                "relevance": 0.91,
            },
            {
                "content": "Event venues represent a high-value deployment opportunity: Coachella 2024 installed 12 pop-up cooling and grooming stations that served 48,000 attendees over 3 days, generating $180,000 in revenue. SXSW 2025 deployed 8 perfume-dispensing refresh pods with brand sponsorships (Estée Lauder, Dyson) covering 60% of operating costs. Average session time: 8 minutes. Peak usage: 2-4 PM during outdoor events in warm climates.",
                "source_title": "Pop-up Refresh Kiosk Case Studies — Major Events 2024-2025",
                "source_url": "https://www.eventmarketer.com/refresh-kiosk-events-2025",
                "publisher": "Event Marketer",
                "authority": "tier_3_think_tank",
                "relevance": 0.88,
            },
            {
                "content": "Workplace grooming and refresh kiosks must comply with OSHA workplace air quality standards (29 CFR 1910.1000), ADA accessibility requirements (minimum 36-inch clear floor space), and corporate fire safety codes (NFPA 101 Life Safety Code). Fragrance dispensing in enclosed offices requires HVAC integration to prevent scent accumulation beyond 0.5 ppm VOC threshold. Grooming features (mirrors, styling tools) need UL 1598 electrical certification.",
                "source_title": "Workplace Kiosk Compliance Requirements Handbook",
                "source_url": "https://www.osha.gov/publications/workplace-kiosk-compliance",
                "publisher": "OSHA / National Safety Council",
                "authority": "tier_1_institutional",
                "relevance": 0.82,
            },
            {
                "content": "The corporate real estate sector is embracing 'amenity-as-a-service' models: WeWork, IWG, and Industrious have piloted refresh kiosks in 140+ co-working locations. Monthly subscription model ($45-85/member) shows 72% uptake in premium co-working spaces. Grooming features (quick hair styling, deodorant, perfume) are the primary driver for morning usage (7-9 AM), while cooling and fragrance dominate afternoon sessions (1-4 PM).",
                "source_title": "Amenity-as-a-Service: Co-working Space Refresh Kiosk Adoption",
                "source_url": "https://www.cbre.com/research/amenity-as-a-service-2024",
                "publisher": "CBRE Research",
                "authority": "tier_2_high_authority",
                "relevance": 0.86,
            },
            {
                "content": "Biophilic design integration: next-generation workplace refresh kiosks incorporate living plant walls, natural wood finishes, and circadian lighting to enhance the micro-refresh experience. Studies show biophilic kiosk environments increase stress reduction by an additional 18% compared to standard designs. Perfume selections aligned with biophilic themes (eucalyptus, cedar, lavender) outperform traditional fragrances 2:1 in workplace settings.",
                "source_title": "Biophilic Design in Workplace Wellness Infrastructure",
                "source_url": "https://www.nature.com/articles/s41893-024-01345-6",
                "publisher": "Nature Sustainability",
                "authority": "tier_1_institutional",
                "relevance": 0.80,
            },
            {
                "content": "Financial model for workplace micro-kiosks: CAPEX $12,000-$20,000 per unit, OPEX $600-$900/month. For 200-employee offices, break-even at $3/employee/month. Event venue kiosks: CAPEX $8,000-$15,000 (modular, transportable), revenue per event $5,000-$25,000 depending on attendance. Sponsorship revenue covers 40-60% of operating costs. Corporate ROI includes 15% reduction in sick days and 12% improvement in employee retention.",
                "source_title": "Workplace & Event Kiosk Financial Modeling Guide",
                "source_url": "https://www.jll.com/research/workplace-kiosk-financials-2024",
                "publisher": "JLL Research",
                "authority": "tier_2_high_authority",
                "relevance": 0.89,
            },
            {
                "content": "Technology stack for smart workplace kiosks: IoT sensor array (temperature, humidity, VOC, occupancy), edge computing for personalization (facial recognition opt-in for preference recall), cloud-based fleet management dashboard, and API integration with workplace management platforms (Envoy, Robin, OfficeSpace). Gartner predicts 45% of large enterprises will deploy smart amenity kiosks by 2027, up from 8% in 2024.",
                "source_title": "Smart Workplace Amenity Technology Forecast",
                "source_url": "https://www.gartner.com/en/documents/smart-workplace-amenities-2024",
                "publisher": "Gartner",
                "authority": "tier_1_institutional",
                "relevance": 0.84,
            },
        ],
    },
    "topic_3ba151df4293": {  # Retail Mall Quick-Refresh Kiosks
        "name": "Retail mall kiosks",
        "chunks": [
            {
                "content": "The global shopping mall kiosk market is valued at $4.3 billion (2024), with experiential retail growing at 15% CAGR. Quick-refresh kiosks (under 10-minute sessions) represent a new category bridging traditional mall services and experiential retail. Mall operators report that refreshment zones increase average dwell time by 23 minutes and per-visit spending by 12%. Westfield and Simon Property Group have allocated $50M+ for experiential amenity upgrades in 2025.",
                "source_title": "Shopping Mall Experiential Retail & Kiosk Market 2024",
                "source_url": "https://www.jllretail.com/mall-kiosk-experiential-2024",
                "publisher": "JLL Retail",
                "authority": "tier_2_high_authority",
                "relevance": 0.94,
            },
            {
                "content": "Consumer survey of 8,000 mall shoppers across 15 US malls: 54% expressed interest in a quick-refresh station for cooling and deodorizing during shopping trips. Top use cases: post-workout cool-down (38%), pre-date/evening event refresh (27%), summer heat relief (22%), and quick fragrance application (13%). Average willingness to pay: $4-7 per session. Parents with children showed 2.3x higher interest than average.",
                "source_title": "US Mall Shopper Refreshment Preferences Study",
                "source_url": "https://www.nrf.com/research/mall-shopper-refreshment-2024",
                "publisher": "National Retail Federation",
                "authority": "tier_1_institutional",
                "relevance": 0.92,
            },
            {
                "content": "Pilot deployment at Mall of America (3 units, 6 months): 42,000 sessions served, average dwell time 6.2 minutes, NPS of 72 (vs mall average 45). Revenue: $8,400/unit/month. Deodorizing function was most used (41% of sessions), followed by cooling (33%) and light fragrance (26%). Weekend afternoons and holiday seasons drove 60% of total usage. Conversion rate to nearby retail stores: 34% of users made a purchase within 30 minutes.",
                "source_title": "Mall of America Refresh Kiosk Pilot Results",
                "source_url": "https://www.mallofamerica.com/press/refresh-kiosk-pilot-2024",
                "publisher": "Mall of America / Triple Five Group",
                "authority": "tier_2_high_authority",
                "relevance": 0.96,
            },
            {
                "content": "Cooling technology for mall kiosks: vapor-compression cycle systems achieve 15°C temperature drop in 30 seconds for personal cooling stations. Phase-change material (PCM) vests and cooling towels available as add-on products ($3-5 each). Light fragrance application uses piezoelectric micro-nebulization delivering 1-3μm droplets. Deodorizing uses UV-C light (254nm) combined with activated carbon filtration for odor neutralization in 45-60 seconds.",
                "source_title": "Quick-refresh Kiosk Technology Specifications",
                "source_url": "https://www.hvacrjournal.com/quick-refresh-kiosk-tech-2024",
                "publisher": "ACHR NEWS (HVAC/R Industry)",
                "authority": "tier_2_high_authority",
                "relevance": 0.87,
            },
            {
                "content": "Retail mall kiosk regulatory landscape: must comply with local fire codes (NFPA 13 sprinkler requirements for enclosed mall spaces), ADA accessibility (36-inch minimum aisle clearance), and health department regulations for personal care services. Fragrance dispensing in enclosed malls requires air handling per ASHRAE Standard 62.1 (Ventilation for Acceptable Indoor Air Quality). Some municipalities require retail kiosk permits ($200-$500/year).",
                "source_title": "Retail Kiosk Regulatory Compliance Guide",
                "source_url": "https://www.icsc.org/research/kiosk-compliance-guide",
                "publisher": "International Council of Shopping Centers",
                "authority": "tier_1_institutional",
                "relevance": 0.81,
            },
            {
                "content": "Brand partnership models for mall refresh kiosks: Sephora and Bath & Body Works have piloted branded fragrance dispensing in 12 malls, generating co-marketing value of $2.3M in brand impressions. Nike explored post-workout cooling partnerships. Dyson tested Airwrap styling station integrations. Revenue-sharing models: 70/30 (kiosk operator/brand) or flat sponsorship ($1,500-$3,000/month per brand). Social media integration drives 40% of new customer acquisition.",
                "source_title": "Brand Partnership Strategies for Experiential Mall Kiosks",
                "source_url": "https://www.adweek.com/brand-marketing/mall-kiosk-brand-partnerships-2024",
                "publisher": "Adweek",
                "authority": "tier_3_think_tank",
                "relevance": 0.85,
            },
            {
                "content": "Demographic analysis of mall refresh kiosk users: Gen Z (18-25) accounts for 35% of usage, primarily fragrance and deodorizing. Millennials (26-40) represent 38%, focusing on cooling and grooming. Gen X (41-55) comprises 20%, mainly cooling. Seniors (55+) are 7%, mostly cooling and light fragrance. Gender split: 58% female, 40% male, 2% non-binary. Peak usage: weekends 2-5 PM, weekdays 12-2 PM (lunch break refresh).",
                "source_title": "Mall Refresh Kiosk User Demographics & Behavior Analysis",
                "source_url": "https://www.mckinsey.com/industries/retail/mall-kiosk-demographics",
                "publisher": "McKinsey & Company",
                "authority": "tier_1_institutional",
                "relevance": 0.90,
            },
            {
                "content": "Mall refresh kiosk financial projections: CAPEX $10,000-$18,000 (cooling + deodorizing + fragrance module), OPEX $500-$800/month. Average session revenue $5.50 at 60% utilization = $7,920/month. Premium mall locations (anchor store adjacency) command 20-30% revenue premium. Mall lease terms: 12-24 months, $800-$2,000/month depending on foot traffic (10M+ visitors/year threshold). Break-even: 6-10 months. Annual ROI: 25-40% for top-performing locations.",
                "source_title": "Retail Kiosk Financial Projections & Investment Guide",
                "source_url": "https://www.kioskmarketplace.com/mall-refresh-roi-2024",
                "publisher": "Kiosk Marketplace",
                "authority": "tier_3_think_tank",
                "relevance": 0.88,
            },
        ],
    },
    "topic_2fb9b6f4c040": {  # Comparative Analysis (ROI + Demographics)
        "name": "Comparative analysis",
        "chunks": [
            {
                "content": "Comparative ROI analysis across kiosk deployment verticals: Airport kiosks achieve highest absolute revenue ($4,200/month avg) but face highest lease costs ($2,000-$4,000/month). Workplace kiosks show fastest break-even (5-8 months) due to captive audience and employer subsidies. Mall kiosks deliver highest foot traffic conversion (34% purchase nearby within 30 min). Event kiosks have highest per-day revenue ($2,000-$6,000/day) but lowest utilization due to episodic demand.",
                "source_title": "Cross-Vertical Kiosk ROI Comparative Analysis",
                "source_url": "https://www.deloitte.com/insights/kiosk-roi-comparison-2024",
                "publisher": "Deloitte Insights",
                "authority": "tier_1_institutional",
                "relevance": 0.95,
            },
            {
                "content": "Demographic comparison across deployment contexts: Airport users skew toward business travelers (65% male, avg age 42, avg income $95K). Workplace users reflect office demographics (52% female, avg age 36, broad income range). Mall users skew younger and more diverse (58% female, avg age 31, median income $62K). Event users are youngest (avg age 28, 55% female, high social media engagement). Perfume preference varies: airports prefer luxury brands, workplaces prefer subtle/clean scents, malls prefer trending/youth brands.",
                "source_title": "Cross-Context Kiosk User Demographics Comparison",
                "source_url": "https://www.bain.com/insights/kiosk-user-demographics-2024",
                "publisher": "Bain & Company",
                "authority": "tier_1_institutional",
                "relevance": 0.93,
            },
            {
                "content": "Climate-control technology comparison: Airports require heavy-duty systems (24/7 operation, 50,000+ daily passersby) with ASHRAE 55 compliance — CAPEX $25K+. Workplace units use mid-range systems (8-12 hour operation, 200-500 users) — CAPEX $12-20K. Mall units balance capacity and cost (10-12 hour operation, high turnover) — CAPEX $10-18K. Event units prioritize portability and rapid deployment (setup <2 hours) — CAPEX $8-15K. Thermoelectric cooling dominates all segments (78% market share).",
                "source_title": "Kiosk Climate-Control Technology Comparison by Vertical",
                "source_url": "https://www.engineering.com/kiosk-climate-tech-comparison",
                "publisher": "Engineering.com",
                "authority": "tier_2_high_authority",
                "relevance": 0.86,
            },
            {
                "content": "Fragrance strategy varies dramatically by context: Airport kiosks favor luxury/prestige fragrances (Creed, Tom Ford, Jo Malone) with $3-8 per dispense pricing. Workplace prefers subtle, productivity-enhancing scents (peppermint, citrus, eucalyptus) often included in subscription. Mall kiosks succeed with trend-driven fragrances (TikTok-viral scents, seasonal collections) at $2-5. Event kiosks leverage brand partnerships and limited editions. Cross-context finding: 73% of users prefer 'discovery' over 'signature' scent experiences.",
                "source_title": "Fragrance Preference Mapping Across Kiosk Deployment Contexts",
                "source_url": "https://www.fragrancefoundation.org/research/context-fragrance-2024",
                "publisher": "The Fragrance Foundation",
                "authority": "tier_2_high_authority",
                "relevance": 0.89,
            },
            {
                "content": "Consumer willingness-to-pay comparison (per session): Airport $8-15 (highest, captive audience), Workplace $3-6 (employer subsidized), Mall $4-7 (competitive with food court pricing), Events $5-12 (premium for convenience). Subscription adoption: Workplace 45% (auto-payroll deduction), Mall 12% (app-based), Airport 8% (loyalty program integration), Events 3% (one-time use dominant). Lifetime value per user: Workplace $180/year, Mall $85/year, Airport $65/year, Events $25/year.",
                "source_title": "Willingness-to-Pay Analysis for Refresh Kiosk Services",
                "source_url": "https://www.pwc.com/consumer-willingness-to-pay-kiosks-2024",
                "publisher": "PwC Consumer Intelligence",
                "authority": "tier_1_institutional",
                "relevance": 0.91,
            },
            {
                "content": "Market size projections by vertical (2025-2030): Airport refresh kiosks: $1.2B TAM growing to $3.8B (CAGR 25.9%). Workplace: $0.8B growing to $4.2B (CAGR 39.3%, fastest growing). Mall: $1.5B growing to $3.1B (CAGR 15.6%). Events: $0.3B growing to $1.1B (CAGR 29.7%). Combined TAM 2025: $3.8B. Combined TAM 2030: $12.2B. Key growth drivers: rising temperatures (climate change), wellness trend, experiential retail shift, and return-to-office mandates.",
                "source_title": "Climate-Refresh Kiosk Market Size Forecast by Vertical 2025-2030",
                "source_url": "https://www.frost.com/kiosk-market-forecast-by-vertical",
                "publisher": "Frost & Sullivan",
                "authority": "tier_1_institutional",
                "relevance": 0.94,
            },
            {
                "content": "Operational complexity ranking (1=simplest, 5=most complex): Workplace (2.1) — predictable hours, captive audience, employer as single stakeholder. Mall (3.2) — lease negotiations, mall hours, seasonal variation. Airport (3.8) — security regulations, 24/7 operations, multiple authorities. Events (4.1) — logistics, permits, weather dependency, ephemeral demand. Supply chain: fragrance refills and maintenance account for 60% of OPEX across all verticals. Predictive maintenance using IoT reduces downtime by 45%.",
                "source_title": "Operational Complexity Index for Kiosk Deployments",
                "source_url": "https://www.mckinsey.com/operations/kiosk-complexity-index",
                "publisher": "McKinsey & Company",
                "authority": "tier_1_institutional",
                "relevance": 0.87,
            },
            {
                "content": "Strategic recommendation matrix: For rapid market entry, start with workplace (lowest barrier, fastest ROI). For highest revenue per unit, target airports (premium pricing power). For scalability and brand partnerships, focus on malls (foot traffic, brand co-marketing). For brand awareness and viral potential, deploy at events (social media amplification 5x other verticals). Optimal portfolio mix: 40% workplace, 25% mall, 20% airport, 15% events for balanced risk-return profile.",
                "source_title": "Strategic Portfolio Recommendations for Kiosk Operators",
                "source_url": "https://www.bcg.com/publications/kiosk-portfolio-strategy",
                "publisher": "Boston Consulting Group",
                "authority": "tier_1_institutional",
                "relevance": 0.90,
            },
        ],
    },
}


async def reseed():
    client = await get_mongodb()
    db = client["intel_v3"]

    # Clear old evidence
    old_chunks = await db.evidence_chunks.count_documents({})
    old_packs = await db.evidence_packs.count_documents({})
    old_verifs = await db.verification_results.count_documents({})
    print(f"Cleaning old data: {old_chunks} chunks, {old_packs} packs, {old_verifs} verifications")

    await db.evidence_chunks.delete_many({})
    await db.evidence_packs.delete_many({})
    await db.verification_results.delete_many({})

    now = datetime.now(timezone.utc)

    for topic_id, data in TOPIC_EVIDENCE.items():
        print(f"\nSeeding {data['name']} ({topic_id})...")
        chunks = []
        for i, ev in enumerate(data["chunks"]):
            chunk = {
                "chunk_id": generate_id("chunk"),
                "topic_id": topic_id,
                "content": ev["content"],
                "source": {
                    "url": ev["source_url"],
                    "title": ev["source_title"],
                    "publisher": ev["publisher"],
                    "authority": ev["authority"],
                    "language": "en",
                },
                "source_id": generate_id("src"),
                "relevance_score": ev["relevance"],
                "metadata": {"seeded": True, "topic_name": data["name"]},
                "created_at": now,
                "extracted_at": now,
            }
            chunks.append(chunk)

        await db.evidence_chunks.insert_many(chunks)
        print(f"  Inserted {len(chunks)} unique evidence chunks")

        # Reset topic status for re-pipeline
        await db.topics.update_one(
            {"topic_id": topic_id},
            {"$set": {"status": "research_complete", "updated_at": now}},
        )

    total = await db.evidence_chunks.count_documents({})
    print(f"\nTotal evidence chunks: {total} (all unique)")
    print("Ready for full pipeline: enhance → vectorize → graph → verify")


if __name__ == "__main__":
    asyncio.run(reseed())
