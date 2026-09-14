import asyncio, os, sys, json
from dotenv import load_dotenv
load_dotenv("/app/backend/.env")
sys.path.insert(0, "/app/backend")
from motor.motor_asyncio import AsyncIOMotorClient
from omnisearchiq.v2 import seo_strategy as seo
from omnisearchiq import config as cfg

AUDIT = "26cfd80c-c332-4a80-b91b-d929b78fe84c"  # nukleus.work


async def main():
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    # find website_id + owner for nukleus
    site = await db["osq_v2_site"].find_one({"audit_id": AUDIT}) or {}
    audit = await db["osq_audits"].find_one({"id": AUDIT}) or {}
    wid = audit.get("website_id"); owner = audit.get("owner_id")
    print("website_id:", wid, "owner:", owner, "has scores:", bool(site.get("scores")))

    sources = await seo.resolve_sources(AUDIT, wid)
    print("SOURCES availability:", json.dumps(seo.source_availability(sources, {"x": 1}), default=str)[:400])
    print("category dims:", [c["category"] for c in sources["scores"].get("categories", [])])
    print("overall:", sources["scores"].get("search_presence_score"), sources["scores"].get("score_label"))
    print("content_strategy?", bool(sources["content_strategy"]), "competitor?", bool(sources["competitor_research"]))

    doc = {"id": "seo-test-1", "owner_id": owner, "name": "Nukleus SEO Strategy (test)",
           "mode": "existing", "scope": "Existing Website", "website_id": wid, "website_domain": "nukleus.work",
           "audit_id": AUDIT, "business_context": {"strategy_name": "Nukleus growth",
           "primary_goal": "Generate Leads", "primary_cta": "Book a tour", "target_geography": "India",
           "priority_topics": ["coworking", "managed office", "dedicated desk"]},
           "status": "draft", "strategy": None, "context_hash": None}
    await db["osq_v2_seo_strategies"].replace_one({"id": "seo-test-1"}, doc, upsert=True)
    fresh = await db["osq_v2_seo_strategies"].find_one({"id": "seo-test-1"})
    strat, reused, calls = await seo.generate(fresh, force=True)
    print("=== GENERATED reused:", reused, "calls:", calls)
    print("dimensions:", len(strat["dimensions"]), "| initiatives:", len(strat["initiatives"]),
          "| checklist:", len(strat["checklist"]), "| pillars:", len(strat["pillars"]))
    print("top5:", strat["top_priorities"], "quick_wins:", strat["quick_wins"])
    print("roadmap counts:", {k: len(v) for k, v in strat["roadmap"].items()})
    print("checklist_counts:", strat["checklist_counts"])
    print("offpage readiness:", strat["off_page"].get("readiness_state"))
    reinforced = [i for i in strat["initiatives"] if i.get("supported_by_multiple")]
    print("reinforced initiatives:", len(reinforced))
    if strat["initiatives"]:
        it = strat["initiatives"][0]
        print("TOP INIT:", it["title"], "|", it["priority"], "| score", it["opportunity_score"],
              "| sources", it["evidence_sources"], "| quick_win", it["quick_win"])
        print("  components:", it["score_components"])
    # print AI meta
    d = await db["osq_v2_seo_strategies"].find_one({"id": "seo-test-1"})
    print("AI meta:", json.dumps(d.get("_ai_meta"), default=str)[:400])


asyncio.run(main())
