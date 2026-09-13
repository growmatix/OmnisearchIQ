"""Phase 5 deterministic Strategy Intelligence for OmniSearchIQ.

Builds SEO Strategy, Content Strategy, 90-Day Roadmap and Today's Focus ONLY
from real audit findings (Phase 3 issues + Phase 4 intelligence). No LLM, no
external paid APIs, and no fabricated keyword volume/difficulty/CPC.
"""
import logging
from collections import Counter, defaultdict
from datetime import datetime, timezone
import uuid

from .config import get_db
from .analysis import SEV_POINTS

logger = logging.getLogger("omnisearchiq.strategy")

CAT_LABEL = {
    "technical": "Technical", "on_page": "On-Page", "content": "Content",
    "internal_linking": "Internal Linking", "structured_data": "Structured Data",
    "trust": "Trust & Expertise", "aeo": "AEO", "geo": "GEO",
    "ai_readiness": "AI Readiness", "semantic_seo": "Semantic SEO",
    "entity_clarity": "Entity Clarity", "topical_authority": "Topical Authority",
    "images": "Images",
}
EFFORT = {"Critical": "High", "High": "Medium", "Medium": "Medium", "Low": "Low", "Opportunity": "Low"}


def _now(): return datetime.now(timezone.utc).isoformat()


def _impact(sev, importance):
    base = SEV_POINTS.get(sev, 1)
    return "High" if base >= 7 or importance >= 60 else "Medium" if base >= 4 else "Low"


def _active(issues):
    return [i for i in issues if i.get("status") not in ("fixed", "ignored")]


def _rank(i):
    return SEV_POINTS.get(i["severity"], 1) * (1 + i.get("importance", 0) / 100)


async def _load(audit_id):
    db = get_db()
    audit = await db.osq_audits.find_one({"id": audit_id})
    issues = _active(await db.osq_issues.find({"audit_id": audit_id}).to_list(20000))
    return db, audit, issues


def todays_focus(issues, limit=5):
    focus = []
    for i in sorted(issues, key=_rank, reverse=True)[:limit]:
        focus.append({
            "issue": i["name"], "rule_id": i["rule_id"], "affected_url": i["url"],
            "why_it_matters": i.get("verification", ""),
            "priority": i.get("priority", "Strategic"),
            "impact": _impact(i["severity"], i.get("importance", 0)),
            "effort": EFFORT.get(i["severity"], "Medium"),
            "suggested_fix": f"Resolve '{i['name']}' on this page and re-audit to verify.",
            "evidence": i.get("evidence", {}),
        })
    return focus


def _cat_strategy(issues, cat):
    ci = [i for i in issues if i["category"] == cat]
    if not ci:
        return {"status": "healthy", "summary": f"No major {CAT_LABEL.get(cat, cat)} issues found.", "actions": []}
    by_rule = Counter(i["name"] for i in ci)
    actions = [{"action": name, "occurrences": n,
                "example_urls": [x["url"] for x in ci if x["name"] == name][:3]}
               for name, n in by_rule.most_common(6)]
    return {"status": "needs_work", "summary": f"{len(ci)} {CAT_LABEL.get(cat, cat)} findings across the site.",
            "actions": actions}


async def generate_seo_strategy(audit_id):
    db, audit, issues = await _load(audit_id)
    if not audit or not audit.get("analysis"):
        return None
    scores = audit["analysis"].get("category_scores", {})
    sp = audit["analysis"].get("search_presence_score")

    strengths = [CAT_LABEL[c] for c, s in scores.items() if s is not None and s >= 75]
    weaknesses = [CAT_LABEL[c] for c, s in scores.items() if s is not None and s <= 55]
    band = ("strong" if (sp or 0) >= 75 else "developing" if (sp or 0) >= 50 else "at-risk")

    top5 = [{"issue": i["name"], "url": i["url"], "priority": i.get("priority"),
             "severity": i["severity"], "category": CAT_LABEL.get(i["category"], i["category"])}
            for i in sorted(issues, key=_rank, reverse=True)[:5]]
    quick_wins = [{"issue": i["name"], "url": i["url"], "effort": "Low"}
                  for i in issues if i["severity"] in ("Opportunity", "Low")][:6]

    # roadmap buckets from real issues
    foundation = [i for i in issues if i["category"] in ("technical", "on_page") and i["severity"] in ("Critical", "High")]
    authority = [i for i in issues if i["category"] in ("content", "structured_data", "internal_linking", "aeo", "geo", "entity_clarity")]
    growth = [i for i in issues if i["category"] in ("topical_authority", "semantic_seo", "ai_readiness")] + \
             [i for i in issues if i["severity"] == "Opportunity"]

    def _tasks(lst, n=8):
        seen, out = set(), []
        for i in sorted(lst, key=_rank, reverse=True):
            if i["name"] in seen:
                continue
            seen.add(i["name"])
            out.append({"task": i["name"], "category": CAT_LABEL.get(i["category"], i["category"]),
                        "example_url": i["url"], "priority": i.get("priority")})
            if len(out) >= n:
                break
        return out

    strategy = {
        "executive_summary": (f"Your Search Presence Score is {sp}/100 ({band}). "
                              f"We identified {len(issues)} active findings. Focus first on "
                              f"{'the critical technical and on-page fixes' if foundation else 'content and authority improvements'}, "
                              "then strengthen topical authority and answer/entity clarity."),
        "current_position": {"search_presence_score": sp, "band": band, "category_scores": scores},
        "strengths": strengths or ["No standout category yet — run improvements to build strengths."],
        "weaknesses": weaknesses or ["No critical weaknesses detected."],
        "top_priorities": top5,
        "quick_wins": quick_wins,
        "technical_strategy": _cat_strategy(issues, "technical"),
        "on_page_strategy": _cat_strategy(issues, "on_page"),
        "content_strategy": _cat_strategy(issues, "content"),
        "aeo_strategy": _cat_strategy(issues, "aeo"),
        "geo_strategy": _cat_strategy(issues, "geo"),
        "topical_authority_strategy": _cat_strategy(issues, "topical_authority"),
        "internal_linking_strategy": _cat_strategy(issues, "internal_linking"),
        "structured_data_strategy": _cat_strategy(issues, "structured_data"),
        "roadmap": {
            "days_1_30_foundation": _tasks(foundation),
            "days_31_60_authority": _tasks(authority),
            "days_61_90_growth": _tasks(growth),
        },
        "todays_focus": todays_focus(issues),
        "derived_from": {"audit_id": audit_id, "issue_count": len(issues)},
        "generated_at": _now(),
        "disclaimer": "Strategy is derived entirely from your website's real audit findings.",
    }
    await db.osq_audits.update_one({"id": audit_id}, {"$set": {"seo_strategy": strategy}})
    logger.info("[strategy] SEO strategy generated audit=%s", audit_id)
    return strategy


async def generate_content_strategy(audit_id):
    db, audit, issues = await _load(audit_id)
    if not audit:
        return None
    intel = audit.get("intelligence") or {}
    tmap = intel.get("topic_map") or {}
    ownership = intel.get("topic_ownership") or []
    primary = intel.get("primary_topics") or {}

    # content gaps: thin/low-depth/weak-coverage pages + missing subtopics
    gap_issues = [i for i in issues if i["rule_id"] in ("CONTENT-001", "CONTENT-002", "TOPIC-001", "TOPIC-009")]
    content_gaps = [{"url": i["url"], "issue": i["name"], "evidence": i.get("evidence", {})} for i in gap_issues][:20]
    missing_topics = [{"topic": t["topic"], "coverage_score": t["coverage_score"], "missing": t["missing_areas"]}
                      for t in ownership if t["coverage_score"] < 60][:12]

    # question opportunities from topic map questions + AEO findings
    aeo_q = [i["url"] for i in issues if i["rule_id"] in ("AEO-002", "AEO-012", "AEO-016")]
    question_opportunities = [{"question": q} for q in (tmap.get("questions") or [])][:20]

    # keyword intelligence WITHOUT external metrics (derived terms only)
    kw = Counter()
    for u, m in primary.items():
        kw[m.get("detected_primary_topic", "")] += 2
        for s in (m.get("secondary_topics") or []):
            kw[s] += 1
        for c in (m.get("supporting_concepts") or []):
            kw[c] += 1
    keyword_intelligence = {
        "note": "Derived from your own content — no external search volume, difficulty or CPC.",
        "themes": [{"term": t, "prominence": n} for t, n in kw.most_common(25) if t],
    }

    # potential cannibalization: same detected primary topic on multiple important pages
    topic_pages = defaultdict(list)
    for u, m in primary.items():
        topic_pages[m.get("detected_primary_topic")].append(u)
    cannibalization = [{"topic": t, "pages": us[:6]} for t, us in topic_pages.items() if t and len(us) > 1][:12]

    # search journey coverage by intent
    intents = Counter(m.get("intent", "Informational") for m in primary.values())
    stages = ["Informational", "Commercial", "Transactional", "Navigational", "Local"]
    search_journey = {
        "coverage": {s: intents.get(s, 0) for s in stages},
        "missing_stages": [s for s in stages if intents.get(s, 0) == 0 and s in ("Commercial", "Transactional")],
    }

    strategy = {
        "content_health_summary": (f"{len(content_gaps)} pages need content improvement; "
                                   f"{len(missing_topics)} topics are under-covered."),
        "strong_topics": [t["topic"] for t in ownership if t["coverage_score"] >= 70][:8],
        "weak_topics": [t["topic"] for t in ownership if 40 <= t["coverage_score"] < 70][:8],
        "missing_topics": missing_topics,
        "pages_to_improve": content_gaps,
        "pages_to_create": [{"suggested_topic": m["topic"], "reason": "Low coverage / missing supporting content"}
                            for m in missing_topics][:10],
        "question_opportunities": question_opportunities,
        "content_gaps": content_gaps,
        "keyword_intelligence": keyword_intelligence,
        "potential_cannibalization": cannibalization,
        "search_journey": search_journey,
        "topic_map": tmap,
        "generated_at": _now(),
        "disclaimer": "Content strategy is derived from your real crawl and topic analysis.",
    }
    await db.osq_audits.update_one({"id": audit_id}, {"$set": {"content_strategy": strategy}})
    logger.info("[strategy] content strategy generated audit=%s", audit_id)
    return strategy
