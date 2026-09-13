"""Step 1C — Cross-page, cluster & site intelligence (V2, fast MVP).

Deterministic aggregation first (summaries, clusters, entity relationships,
questions, sources, internal authority), then ONE AI synthesis call for
contextual naming / ownership / overlaps / gaps / journeys / priorities.
No re-crawl, no per-page AI, no numeric scores (that is Step 1D).
"""
import hashlib
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone

from ..config import get_db
from . import ai as AI

SITE_INTEL_VERSION = "1c.1"
COL_PAGES = "osq_v2_pages"
COL_SITE = "osq_v2_site"

# URL/type patterns for non-topical utility pages (excluded from topical intel,
# NOT deleted from the crawl).
_UTILITY = re.compile(
    r"(privacy|terms|tos|cookie|disclaimer|refund|policy|login|signin|sign-in|register|"
    r"thank-you|thankyou|cart|checkout|account|sitemap|404|search|wp-|feed|tag/|/category/page|"
    r"author/|/page/\d+)", re.I)


def _now():
    return datetime.now(timezone.utc).isoformat()


def is_meaningful(pk):
    url = pk["page_identity"]["normalized_url"]
    if _UTILITY.search(url):
        return False
    if (pk.get("main_content") or {}).get("word_count", 0) < 60:
        return False
    return True


def page_summary(pk):
    """Compact PageIntelligenceSummary (reuses PageKnowledge + ai_analysis)."""
    ai = pk.get("ai_analysis") or {}
    arch = pk.get("architecture") or {}
    heads = pk.get("headings") or {}
    loc = pk.get("location_signals") or {}
    ents = [e["text"] for e in (pk.get("entities") or [])
            if e.get("type_candidate") in ("Organization", "Brand", "Service", "Product",
                                           "Location", "Concept/Service", "Feature")][:10]
    strengths = ai.get("strengths", [])[:3]
    findings = [{"finding": f.get("finding"), "dimension": f.get("dimension"), "severity": f.get("severity")}
                for f in ai.get("findings", []) if f.get("severity") in ("high", "medium")][:4]
    return {
        "url": pk["page_identity"]["normalized_url"],
        "page_type": ai.get("page_type") or _guess_type(pk),
        "primary_topic": ai.get("primary_topic") or (heads.get("h1") or [None])[0]
        or (pk.get("metadata") or {}).get("title"),
        "secondary_topics": ai.get("secondary_topics", [])[:4],
        "primary_intent": ai.get("primary_intent"),
        "journey_stage": ai.get("journey_stage"),
        "location_target": (loc.get("page_target_location") or {}).get("value")
        if isinstance(loc.get("page_target_location"), dict) else loc.get("page_target_location"),
        "entities": ents,
        "content_weaknesses": findings,
        "strengths": strengths,
        "top_actions": [a.get("action") for a in ai.get("top_actions", [])][:3],
        "incoming_contextual_links": arch.get("incoming_main_content_links", 0),
        "outgoing_contextual_links": arch.get("outgoing_internal_links", 0),
        "is_orphan": arch.get("is_potential_orphan"),
        "importance": _importance(arch),
        "has_ai": bool(ai),
        "confidence": ai.get("confidence") or "medium",
    }


def _guess_type(pk):
    url = pk["page_identity"]["normalized_url"].rstrip("/")
    if url.count("/") <= 3 and url.endswith(pk.get("page_identity", {}).get("normalized_url", "").split("/")[2]):
        return "homepage"
    for seg, t in (("blog", "article"), ("guide", "guide"), ("coworking", "service+location"),
                   ("virtual-office", "service"), ("meeting-room", "service"), ("about", "about"),
                   ("contact", "contact")):
        if seg in url:
            return t
    return "page"


def _importance(arch):
    inc = arch.get("incoming_main_content_links", 0) or 0
    depth = arch.get("depth", 3) or 3
    score = inc * 2 + (3 - min(depth, 3))
    return "high" if score >= 6 else "medium" if score >= 2 else "low"


def _cluster_key(summary):
    """Deterministic cluster bucket from URL path structure."""
    url = summary["url"]
    path = re.sub(r"^https?://[^/]+", "", url).strip("/")
    segs = [s for s in path.split("/") if s]
    if not segs:
        return "home"
    first = segs[0].lower()
    mapping = {"coworking-spaces": "coworking", "coworking": "coworking",
               "virtual-office": "virtual-office", "meeting-rooms": "meeting-rooms",
               "blog": "blog", "guide": "blog"}
    return mapping.get(first, first)


def build_clusters(summaries):
    buckets = defaultdict(list)
    for s in summaries:
        buckets[_cluster_key(s)].append(s)
    clusters = []
    for key, pages in buckets.items():
        if len(pages) < 1:
            continue
        pages_sorted = sorted(pages, key=lambda p: {"high": 0, "medium": 1, "low": 2}[p["importance"]])
        clusters.append({
            "cluster_key": key,
            "page_count": len(pages),
            "pillar_candidate": pages_sorted[0]["url"],
            "member_urls": [p["url"] for p in pages_sorted],
            "topics": list(dict.fromkeys([p["primary_topic"] for p in pages_sorted if p["primary_topic"]]))[:8],
            "page_types": dict(Counter(p["page_type"] for p in pages_sorted)),
        })
    return sorted(clusters, key=lambda c: -c["page_count"])


def aggregate_site(pages):
    """Deterministic site aggregates: entity relationships, questions, sources."""
    rels = Counter()
    rel_examples = {}
    inconsistencies = defaultdict(set)
    q_weak, q_ok = 0, 0
    uncited, cited = 0, 0
    testimonials = case_studies = 0
    for pk in pages:
        for r in (pk.get("entity_relationships") or []):
            key = f"{r.get('subject')} -{r.get('predicate')}-> {r.get('object')}"
            rels[key] += 1
            rel_examples.setdefault(key, r.get("evidence"))
        for q in (pk.get("questions") or []):
            if q.get("answer") and q.get("association") == "explicit":
                q_ok += 1
            else:
                q_weak += 1
        for c in (pk.get("claims") or []):
            if c.get("has_nearby_source"):
                cited += 1
            elif c.get("claim_type") in ("percentage", "statistic", "year"):
                uncited += 1
        for b in (pk.get("content_blocks") or []):
            bt = b.get("block_type_candidate")
            if bt == "Testimonial":
                testimonials += 1
            if bt == "Case Study":
                case_studies += 1
    # founding-year inconsistency candidates from consistency foundation
    return {
        "top_entity_relationships": [{"relationship": k, "pages": v, "evidence": rel_examples.get(k)}
                                     for k, v in rels.most_common(20)],
        "questions_explicitly_answered": q_ok, "questions_weak_or_inferred": q_weak,
        "cited_stats": cited, "uncited_stats": uncited,
        "testimonial_blocks": testimonials, "case_study_blocks": case_studies,
    }


_SYS = (
    "You are OmniSearchIQ's site-level search-intelligence strategist. You receive DETERMINISTIC "
    "cross-page aggregates (clusters, page summaries, entity relationships, question/source stats) "
    "from ONE website. Produce website-level Search Intelligence a human SEO strategist can act on. "
    "Rules: reason ONLY from the supplied evidence; be specific (name real pages/topics/entities); "
    "NEVER invent rankings/traffic/competitors. Cluster names must be meaningful phrases (e.g. "
    "'Coworking Spaces in Noida', not 'Office'). Topic ownership uses qualitative states only "
    "(Strong/Developing/Weak/Fragmented/Insufficient Evidence) — NO numbers. Cannibalization = "
    "'potential topic/intent overlap' only, never confirmed ranking loss. Gaps must be contextual "
    "(missing supporting page/subtopic/question/journey/entity), each with evidence + why it matters "
    "+ create-vs-improve; never 'add more content about X'. Internal-link opportunities must name "
    "source+target+why+anchor concept, not 'link related pages'. GEO=generative-engine readiness "
    "(NOT geography). Journey stages only where relevant. Max 5 site_priorities. Respond with ONE "
    "JSON object matching the schema; no markdown, no extra keys."
)


def _schema():
    s = {"type": "string"}
    arr = {"type": "array", "items": s}
    return {
        "type": "object", "additionalProperties": False,
        "required": ["clusters", "potential_overlaps", "topic_gaps",
                     "internal_authority_opportunities", "entity_relationship_summary",
                     "potential_factual_inconsistencies", "sourceworthiness_observations",
                     "site_strengths", "site_priorities", "meaningful_pages_note"],
        "properties": {
            "clusters": {"type": "array", "items": {
                "type": "object", "additionalProperties": False,
                "required": ["name", "primary_topic", "pillar_page", "supporting_pages",
                             "topic_ownership", "ownership_rationale", "journey_coverage", "confidence"],
                "properties": {"name": s, "primary_topic": s, "pillar_page": s,
                               "supporting_pages": arr,
                               "topic_ownership": {"type": "string", "enum": ["Strong", "Developing", "Weak", "Fragmented", "Insufficient Evidence"]},
                               "ownership_rationale": s,
                               "journey_coverage": {"type": "object", "additionalProperties": False,
                                                    "required": ["covered", "weak", "missing"],
                                                    "properties": {"covered": arr, "weak": arr, "missing": arr}},
                               "confidence": s}}},
            "potential_overlaps": {"type": "array", "items": {
                "type": "object", "additionalProperties": False,
                "required": ["pages", "overlap_reason", "differentiation_strength", "recommended_review", "confidence"],
                "properties": {"pages": arr, "overlap_reason": s, "differentiation_strength": s,
                               "recommended_review": s, "confidence": s}}},
            "topic_gaps": {"type": "array", "items": {
                "type": "object", "additionalProperties": False,
                "required": ["gap", "affected", "why_it_matters", "recommended_response", "create_or_improve", "confidence"],
                "properties": {"gap": s, "affected": s, "why_it_matters": s,
                               "recommended_response": s, "create_or_improve": s, "confidence": s}}},
            "internal_authority_opportunities": {"type": "array", "items": {
                "type": "object", "additionalProperties": False,
                "required": ["source_page", "target_page", "why_useful", "suggested_anchor_concept", "confidence"],
                "properties": {"source_page": s, "target_page": s, "why_useful": s,
                               "suggested_anchor_concept": s, "confidence": s}}},
            "entity_relationship_summary": {"type": "array", "items": {
                "type": "object", "additionalProperties": False,
                "required": ["relationship", "strength", "note"],
                "properties": {"relationship": s, "strength": s, "note": s}}},
            "potential_factual_inconsistencies": {"type": "array", "items": {
                "type": "object", "additionalProperties": False,
                "required": ["fact", "note"], "properties": {"fact": s, "note": s}}},
            "sourceworthiness_observations": arr,
            "site_strengths": arr,
            "site_priorities": {"type": "array", "items": {
                "type": "object", "additionalProperties": False,
                "required": ["priority", "evidence", "affected", "reason", "recommended_action",
                             "expected_improvement", "effort", "confidence"],
                "properties": {"priority": s, "evidence": s, "affected": s, "reason": s,
                               "recommended_action": s, "expected_improvement": s, "effort": s, "confidence": s}}},
            "meaningful_pages_note": s,
        },
    }


def _site_hash(summaries):
    basis = "|".join(sorted(s["url"] + str(s["has_ai"]) for s in summaries)) + SITE_INTEL_VERSION + AI.PROMPT_VERSION
    return hashlib.md5(basis.encode()).hexdigest()


async def run_site_intelligence(audit_id, force=False):
    db = get_db()
    pages = await db[COL_PAGES].find({"audit_id": audit_id}).to_list(2000)
    total = len(pages)
    meaningful = [p for p in pages if is_meaningful(p)]
    excluded = total - len(meaningful)
    summaries = [page_summary(p) for p in meaningful]
    clusters = build_clusters(summaries)
    aggregates = aggregate_site(meaningful)
    site_hash = _site_hash(summaries)

    existing = await db[COL_SITE].find_one({"audit_id": audit_id})
    if not force and existing and existing.get("site_intelligence", {}).get("_hash") == site_hash:
        si = existing["site_intelligence"]
        si["_reused"] = True
        return si

    # compact AI input (cap members per cluster for cost)
    ai_input = {
        "clusters": [{"cluster_key": c["cluster_key"], "pillar_candidate": c["pillar_candidate"],
                      "page_types": c["page_types"], "topics": c["topics"],
                      "members": [{k: m[k] for k in ("url", "page_type", "primary_topic",
                                                     "primary_intent", "journey_stage", "location_target",
                                                     "importance", "incoming_contextual_links", "is_orphan")}
                                  for m in [s for s in summaries if _cluster_key(s) == c["cluster_key"]]][:12]}
                     for c in clusters],
        "site_entity_relationships": aggregates["top_entity_relationships"][:15],
        "question_stats": {"explicitly_answered": aggregates["questions_explicitly_answered"],
                           "weak_or_inferred": aggregates["questions_weak_or_inferred"]},
        "source_stats": {"cited_stats": aggregates["cited_stats"], "uncited_stats": aggregates["uncited_stats"],
                         "testimonials": aggregates["testimonial_blocks"], "case_studies": aggregates["case_study_blocks"]},
        "meaningful_pages": len(meaningful), "excluded_pages": excluded,
        "pages_with_ai": sum(1 for s in summaries if s["has_ai"]),
    }
    import json as _json
    result = await AI.chat_json(_SYS, _json.dumps(ai_input, ensure_ascii=False), _schema(), "site_intelligence")
    meta = result.pop("_meta", {})
    result["_hash"] = site_hash
    result["version"] = SITE_INTEL_VERSION
    result["stats"] = {"meaningful_pages": len(meaningful), "excluded_pages": excluded,
                       "clusters_detected": len(clusters), "pages_with_ai": ai_input["pages_with_ai"]}
    result["deterministic_clusters"] = clusters
    result["_reused"] = False

    await db[COL_SITE].update_one({"audit_id": audit_id},
                                  {"$set": {"site_intelligence": result, "site_intel_meta": meta,
                                            "site_intel_updated_at": _now()}}, upsert=True)
    await db.osq_v2_ai.insert_one({"audit_id": audit_id, "kind": "site_intelligence",
                                   "meta": meta, "created_at": _now()})
    return {**result, "_meta_admin": meta}
