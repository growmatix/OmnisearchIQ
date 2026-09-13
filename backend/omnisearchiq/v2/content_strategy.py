"""Step 2A — Content Strategy Intelligence Foundation (V2).

CONSUMES existing V2 intelligence (site_intelligence, scores, PageKnowledge,
internal-link graph). Deterministic aggregation FIRST, then ONE synthesis call
via the shared AI gateway (ai.chat_json). No recrawl, no per-page AI reruns.
The proprietary OmniSearchIQ Content Opportunity Score is computed
deterministically from stored components (AI never invents the number).
"""
import hashlib
import re
from collections import Counter
from datetime import datetime, timezone

from ..config import get_db
from . import ai as _ai

CS_VERSION = "2a.1"
COL_STRAT = "osq_v2_content_strategies"
COL_PAGES = "osq_v2_pages"
COL_SITE = "osq_v2_site"

_STOP = {"the", "a", "an", "and", "or", "for", "of", "in", "on", "to", "with", "your",
         "office", "space", "business", "company", "work", "best", "top", "near", "me"}
_EFFORT = {"Low": 1, "Medium": 2, "High": 3}
# Content Opportunity Score is a 0-100 prioritization metric. Priority is a
# SEPARATE, condition-gated label (a high score does NOT auto-mean CRITICAL).
_CRITICAL_ROLES = {"primary_conversion_destination", "core_structure",
                   "severe_duplication", "dependency_for_many"}


def _now():
    return datetime.now(timezone.utc).isoformat()


def _norm_kw(raw):
    """Split any of comma / newline / semicolon separated keyword blobs → list."""
    out = []
    for blob in (raw or []):
        for part in re.split(r"[\n,;]+", str(blob)):
            k = part.strip().lower()
            if k and k not in out:
                out.append(k)
    return out


def group_keywords(keywords):
    """Deterministic semantic grouping: cluster by shared meaningful tokens.
    Prevents one-page-per-keyword. Returns list of {label, keywords, tokens}."""
    toks = {}
    for kw in keywords:
        t = [w for w in re.findall(r"[a-z0-9]+", kw) if w not in _STOP and len(w) > 2]
        toks[kw] = set(t)
    groups = []
    used = set()
    for kw in keywords:
        if kw in used:
            continue
        members = [kw]
        used.add(kw)
        for other in keywords:
            if other in used:
                continue
            inter = toks[kw] & toks[other]
            if inter and (len(inter) >= 1 and len(inter) / max(1, len(toks[kw] | toks[other])) >= 0.34):
                members.append(other)
                used.add(other)
        all_tokens = [w for m in members for w in toks[m]]
        label = " ".join([w for w, _ in Counter(all_tokens).most_common(3)]) or members[0]
        groups.append({"label": label, "keywords": members, "tokens": sorted(set(all_tokens))})
    return groups


def _mode_a_context(pages, site_intel, scores):
    """Compact deterministic snapshot of what the website already covers."""
    meaningful = [p for p in pages if (p.get("main_content") or {}).get("word_count", 0) >= 60]
    inventory = []
    for p in meaningful[:40]:
        ai = p.get("ai_analysis") or {}
        arch = p["architecture"]
        inventory.append({
            "url": p["page_identity"]["normalized_url"],
            "title": (p["metadata"] or {}).get("title"),
            "page_type": ai.get("page_type") or _ai_guess(p),
            "primary_topic": ai.get("primary_topic"),
            "primary_intent": ai.get("primary_intent") or ai.get("search_intent"),
            "journey_stage": ai.get("journey_stage"),
            "incoming_links": arch.get("incoming_internal_links"),
            "is_orphan": arch.get("is_potential_orphan"),
        })
    si = site_intel or {}
    return {
        "detected_pages": len(meaningful),
        "content_inventory": inventory,
        "clusters": si.get("clusters", [])[:10],
        "topic_gaps": si.get("topic_gaps", [])[:10],
        "potential_overlaps": si.get("potential_overlaps", [])[:8],
        "internal_authority_opportunities": si.get("internal_authority_opportunities", [])[:8],
        "site_strengths": si.get("site_strengths", [])[:6],
        "site_priorities": si.get("site_priorities", [])[:8],
        "category_scores": [{"category": c["category"], "score": c.get("score"),
                             "status": c.get("score_status")} for c in (scores or {}).get("categories", [])],
    }


def _ai_guess(p):
    url = p["page_identity"]["normalized_url"]
    if re.search(r"/blog|/article|/guide", url):
        return "Article / Guide"
    return "Page"


CS_SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["strategy_summary", "current_coverage", "keyword_topic_architecture",
                 "keyword_to_page_map", "topic_clusters", "content_gaps", "search_journey",
                 "opportunities", "potential_overlaps", "internal_link_opportunities",
                 "aeo_opportunities", "geo_opportunities", "geo_state", "roadmap", "analysis_confidence"],
    "properties": {
        "strategy_summary": {"type": "string"},
        "current_coverage": {"type": "string"},
        "geo_state": {"type": "string", "enum": ["MATERIAL_OPPORTUNITIES", "NO_MATERIAL_OPPORTUNITY", "INSUFFICIENT_EVIDENCE"]},
        "analysis_confidence": {"type": "string", "enum": ["High", "Moderate", "Low"]},
        "keyword_topic_architecture": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["core_topic", "primary_topics", "subtopics", "supporting_concepts"],
            "properties": {"core_topic": {"type": "string"},
                           "primary_topics": {"type": "array", "items": {"type": "string"}},
                           "subtopics": {"type": "array", "items": {"type": "string"}},
                           "supporting_concepts": {"type": "array", "items": {"type": "string"}}}}},
        "keyword_to_page_map": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["recommended_page", "primary_topic", "primary_keyword", "secondary_keywords",
                         "search_intent", "journey_stage", "page_type", "action",
                         "target_url", "why_this_target", "parent_cluster", "internal_links_in", "internal_links_out",
                         "aeo_opportunity", "geo_opportunity", "confidence"],
            "properties": {"recommended_page": {"type": "string"}, "primary_topic": {"type": "string"},
                           "primary_keyword": {"type": "string"},
                           "secondary_keywords": {"type": "array", "items": {"type": "string"}},
                           "search_intent": {"type": "string"}, "journey_stage": {"type": "string"},
                           "page_type": {"type": "string"},
                           "action": {"type": "string", "enum": ["CREATE", "IMPROVE", "EXPAND", "CONSOLIDATE", "DIFFERENTIATE", "REPOSITION", "KEEP", "REVIEW"]},
                           "target_url": {"type": "string"}, "why_this_target": {"type": "string"},
                           "parent_cluster": {"type": "string"},
                           "internal_links_in": {"type": "array", "items": {"type": "string"}},
                           "internal_links_out": {"type": "array", "items": {"type": "string"}},
                           "aeo_opportunity": {"type": "string"}, "geo_opportunity": {"type": "string"},
                           "confidence": {"type": "string"}}}},
        "topic_clusters": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["cluster_name", "cluster_purpose", "core_topic", "pillar_page", "supporting_pages",
                         "existing_coverage", "missing_coverage", "journey_coverage", "confidence"],
            "properties": {"cluster_name": {"type": "string"}, "cluster_purpose": {"type": "string"},
                           "core_topic": {"type": "string"}, "pillar_page": {"type": "string"},
                           "supporting_pages": {"type": "array", "items": {"type": "string"}},
                           "existing_coverage": {"type": "string"}, "missing_coverage": {"type": "string"},
                           "journey_coverage": {"type": "string"}, "confidence": {"type": "string"}}}},
        "content_gaps": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["gap_type", "what_is_missing", "evidence", "why_it_matters", "topic_or_cluster",
                         "search_intent", "journey_stage", "action", "suggested_target_page",
                         "business_relevance", "coverage_gap", "journey_importance", "effort", "confidence"],
            "properties": {"gap_type": {"type": "string", "enum": ["PAGE GAP", "SUBTOPIC GAP", "QUESTION GAP",
                                        "JOURNEY GAP", "FORMAT GAP", "ENTITY GAP", "AEO GAP", "GEO GAP",
                                        "INTERNAL AUTHORITY GAP", "CLUSTER GAP"]},
                           "what_is_missing": {"type": "string"}, "evidence": {"type": "string"},
                           "why_it_matters": {"type": "string"}, "topic_or_cluster": {"type": "string"},
                           "search_intent": {"type": "string"}, "journey_stage": {"type": "string"},
                           "action": {"type": "string", "enum": ["CREATE", "IMPROVE", "EXPAND", "CONSOLIDATE", "DIFFERENTIATE", "REPOSITION", "KEEP", "REVIEW"]},
                           "suggested_target_page": {"type": "string"},
                           "business_relevance": {"type": "string", "enum": ["High", "Medium", "Low"]},
                           "coverage_gap": {"type": "string", "enum": ["High", "Medium", "Low"]},
                           "journey_importance": {"type": "string", "enum": ["High", "Medium", "Low"]},
                           "effort": {"type": "string", "enum": ["Low", "Medium", "High"]},
                           "confidence": {"type": "string", "enum": ["High", "Medium", "Low"]}}}},
        "search_journey": {"type": "object", "additionalProperties": False,
            "required": ["current_coverage", "missing_coverage", "recommended_content"],
            "properties": {"current_coverage": {"type": "array", "items": {"type": "string"}},
                           "missing_coverage": {"type": "array", "items": {"type": "string"}},
                           "recommended_content": {"type": "array", "items": {"type": "string"}}}},
        "opportunities": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["title", "opportunity_type", "target_topic", "target_intent", "journey_stage",
                         "page_type", "action", "is_blocking", "strategic_role", "target_url", "why_it_exists", "evidence",
                         "what_to_cover", "questions_to_answer", "entities_to_include", "internal_links_in",
                         "internal_links_out", "aeo_opportunity", "geo_opportunity", "business_relevance",
                         "coverage_gap", "journey_importance", "aeo_strength", "geo_strength", "effort", "confidence"],
            "properties": {"title": {"type": "string"}, "opportunity_type": {"type": "string"},
                           "target_topic": {"type": "string"}, "target_intent": {"type": "string"},
                           "journey_stage": {"type": "string"}, "page_type": {"type": "string"},
                           "action": {"type": "string", "enum": ["CREATE", "IMPROVE", "EXPAND", "CONSOLIDATE", "DIFFERENTIATE", "REPOSITION", "KEEP", "REVIEW"]},
                           "is_blocking": {"type": "boolean"},
                           "strategic_role": {"type": "string", "enum": ["primary_conversion_destination", "core_structure", "severe_duplication", "dependency_for_many", "standard"]},
                           "target_url": {"type": "string"}, "why_it_exists": {"type": "string"},
                           "evidence": {"type": "string"},
                           "what_to_cover": {"type": "array", "items": {"type": "string"}},
                           "questions_to_answer": {"type": "array", "items": {"type": "string"}},
                           "entities_to_include": {"type": "array", "items": {"type": "string"}},
                           "internal_links_in": {"type": "array", "items": {"type": "string"}},
                           "internal_links_out": {"type": "array", "items": {"type": "string"}},
                           "aeo_opportunity": {"type": "string"}, "geo_opportunity": {"type": "string"},
                           "business_relevance": {"type": "string", "enum": ["High", "Medium", "Low"]},
                           "coverage_gap": {"type": "string", "enum": ["High", "Medium", "Low"]},
                           "journey_importance": {"type": "string", "enum": ["High", "Medium", "Low"]},
                           "aeo_strength": {"type": "string", "enum": ["High", "Medium", "Low"]},
                           "geo_strength": {"type": "string", "enum": ["High", "Medium", "Low"]},
                           "effort": {"type": "string", "enum": ["Low", "Medium", "High"]},
                           "confidence": {"type": "string", "enum": ["High", "Medium", "Low"]}}}},
        "potential_overlaps": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["pages", "shared_topic", "shared_intent", "evidence", "overlap_strength", "recommended_action", "surviving_page_role"],
            "properties": {"pages": {"type": "array", "items": {"type": "string"}},
                           "shared_topic": {"type": "string"}, "shared_intent": {"type": "string"},
                           "evidence": {"type": "string"}, "overlap_strength": {"type": "string"},
                           "surviving_page_role": {"type": "string"},
                           "recommended_action": {"type": "string", "enum": ["Differentiate", "Consolidate",
                                "Reposition", "Strengthen Primary Page", "Change Supporting Page Role", "No Action"]}}}},
        "internal_link_opportunities": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["source_page", "target_page", "why_it_matters", "why_contextually_natural", "relationship", "suggested_anchor_direction", "priority"],
            "properties": {"source_page": {"type": "string"}, "target_page": {"type": "string"},
                           "why_it_matters": {"type": "string"}, "why_contextually_natural": {"type": "string"},
                           "relationship": {"type": "string"},
                           "suggested_anchor_direction": {"type": "string"},
                           "priority": {"type": "string", "enum": ["High", "Medium", "Low"]}}}},
        "aeo_opportunities": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["question", "best_page", "answer_gap", "answer_structure", "recommended_placement"],
            "properties": {"question": {"type": "string"}, "best_page": {"type": "string"},
                           "answer_gap": {"type": "string"}, "answer_structure": {"type": "string"},
                           "recommended_placement": {"type": "string", "enum": ["Existing page section", "H2/H3 section",
                                "Comparison block", "Pricing section", "Process section", "Dedicated guide",
                                "FAQ section", "Dedicated page"]}}}},
        "geo_opportunities": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["topic", "geo_need", "recommended_evidence", "why_it_matters"],
            "properties": {"topic": {"type": "string"}, "geo_need": {"type": "string"},
                           "recommended_evidence": {"type": "string"}, "why_it_matters": {"type": "string"}}}},
        "roadmap": {"type": "object", "additionalProperties": False,
            "required": ["first_30_days", "next_60_days", "next_90_days"],
            "properties": {"first_30_days": {"type": "array", "items": {"$ref": "#/$defs/task"}},
                           "next_60_days": {"type": "array", "items": {"$ref": "#/$defs/task"}},
                           "next_90_days": {"type": "array", "items": {"$ref": "#/$defs/task"}}}},
    },
    "$defs": {"task": {"type": "object", "additionalProperties": False,
        "required": ["task", "reason", "deliverable", "priority", "effort", "owner_type", "dependency", "dependency_type", "acceptance_criteria"],
        "properties": {"task": {"type": "string"}, "reason": {"type": "string"}, "deliverable": {"type": "string"},
                       "priority": {"type": "string", "enum": ["CRITICAL", "HIGH", "MEDIUM", "LOW"]},
                       "effort": {"type": "string", "enum": ["Low", "Medium", "High"]},
                       "owner_type": {"type": "string", "enum": ["SEO", "CONTENT", "DEVELOPER", "DESIGN", "SME", "MARKETING"]},
                       "dependency": {"type": "string"},
                       "dependency_type": {"type": "string", "enum": ["Hard", "Soft", "None"]},
                       "acceptance_criteria": {"type": "string"}}}},
}

_SYSTEM = (
    "You are OmniSearchIQ Content Intelligence, an expert search-content strategist. "
    "You turn business context, supplied keywords and existing website intelligence into a "
    "coherent, evidence-driven content & search architecture for SEO, AEO (Answer Engine "
    "Optimization) and GEO (Generative Engine Optimization — NEVER geographic/local SEO). "
    "Rules: Use phrase-first 2-5 word topics, never generic single words. "
    "KEYWORD GROUPING: the supplied keyword groups are a cheap lexical FIRST PASS — re-validate them by "
    "semantic similarity, search intent, business purpose and page role. Merge keywords that share intent "
    "even with low lexical overlap (e.g. 'managed office space' + 'enterprise workspace'); split keywords "
    "that share words but serve different intent (e.g. '<topic>' vs '<topic> pricing'). "
    "KEYWORD→PAGE: never map a broad commercial keyword to the Homepage just because the homepage mentions it. "
    "Prefer a dedicated service/category page as the commercial destination; recommend Homepage ONLY when it "
    "genuinely is the right target (brand/navigational intent). Always fill why_this_target. "
    "ACTIONS: choose the precise action — CREATE, IMPROVE, EXPAND, CONSOLIDATE, DIFFERENTIATE, REPOSITION, KEEP, "
    "REVIEW. Never collapse CONSOLIDATE into IMPROVE. Prefer improving an existing page over creating a new one "
    "when it can satisfy the intent. Never claim confirmed keyword cannibalization. "
    "PRIORITY vs SCORE: set is_blocking + strategic_role honestly. CRITICAL is RARE — reserve strategic_role in "
    "{primary_conversion_destination, core_structure, severe_duplication, dependency_for_many} with is_blocking=true "
    "only for work that materially blocks a launch, primary conversion architecture, essential structure, or is a "
    "prerequisite for many initiatives. Most valuable opportunities are standard/is_blocking=false (they become HIGH). "
    "Do NOT assign numeric scores — OmniSearchIQ computes those deterministically. "
    "INTERNAL LINKS: only recommend a link when there is a genuine, contextually-natural relationship grounded in the "
    "SOURCE page's actual content (service/location/journey/concept/supporting→primary/announcement→service/comparison→"
    "conversion). Do NOT link two pages merely because they share an industry or one has authority or one is new. Fill "
    "why_contextually_natural with the concrete reason; if none exists, omit the link. "
    "QUESTIONS/AEO: identify the question→answer opportunity first, then pick the best recommended_placement; do NOT "
    "default to FAQ accordions and do NOT imply FAQ schema unless independently appropriate. "
    "GEO: set geo_state — MATERIAL_OPPORTUNITIES only when evidence supports specific entity/claim/proof/expertise/"
    "definition/fact-structure needs; NO_MATERIAL_OPPORTUNITY when GEO is genuinely fine; INSUFFICIENT_EVIDENCE when there "
    "is not enough signal. Never manufacture GEO items to fill the section. "
    "ROADMAP: dependency_type is Hard only when the target must exist first / links require the destination / content "
    "cannot be completed before a prerequisite; Soft for helpful-but-not-blocking ordering; None otherwise. Do NOT make "
    "one asset depend on another just because both are high priority. "
    "BUSINESS OVERRIDE: weight the user's stated conversion goal — build the decision/commercial architecture that serves "
    "it; do not center the strategy on low-value awareness content while ignoring the stated conversion goal. "
    "Do NOT invent search volume, keyword difficulty, rankings, traffic, or AI-platform citation data — reason only from "
    "the given context. Do NOT output generic advice like 'write blogs' or 'add FAQs'. Return ONLY the JSON matching the schema."
)


def _opp_score(item):
    """Deterministic OmniSearchIQ Content Opportunity Score (0-100) from qualitative bands.
    AI supplies the bands; the math is ours and explainable. Priority is computed separately."""
    w = {"High": 1.0, "Medium": 0.6, "Low": 0.3}
    biz = w.get(item.get("business_relevance"), 0.6)
    cov = w.get(item.get("coverage_gap"), 0.6)
    jrn = w.get(item.get("journey_importance"), 0.6)
    aeo = w.get(item.get("aeo_strength"), 0.3)
    geo = w.get(item.get("geo_strength"), 0.3)
    conf = w.get(item.get("confidence"), 0.6)
    effort_penalty = {"Low": 1.0, "Medium": 0.85, "High": 0.7}.get(item.get("effort"), 0.85)
    comp = {"business_relevance": round(biz * 30, 1), "coverage_gap": round(cov * 25, 1),
            "journey_importance": round(jrn * 15, 1), "aeo_opportunity": round(aeo * 10, 1),
            "geo_opportunity": round(geo * 10, 1), "confidence": round(conf * 10, 1)}
    raw = sum(comp.values()) * effort_penalty
    score = max(0, min(100, round(raw)))
    return score, {**comp, "effort_multiplier": effort_penalty}


def _priority_label(item, score):
    """CRITICAL is rare and CONDITION-GATED: only genuinely blocking, strategically
    pivotal work qualifies — never a high score alone. Typical valuable work is HIGH."""
    if item.get("is_blocking") and item.get("strategic_role") in _CRITICAL_ROLES and score >= 70:
        return "CRITICAL"
    if score >= 60:
        return "HIGH"
    if score >= 40:
        return "MEDIUM"
    return "LOW"


def _apply_scores(strategy):
    """Attach deterministic opportunity score + condition-gated priority to opportunities & gaps."""
    order = {"CRITICAL": 3, "HIGH": 2, "MEDIUM": 1, "LOW": 0}
    for opp in strategy.get("opportunities", []):
        s, comp = _opp_score(opp)
        opp["opportunity_score"] = s
        opp["score_components"] = comp
        opp["priority"] = _priority_label(opp, s)
    strategy["opportunities"].sort(key=lambda o: (-order[o["priority"]], -o.get("opportunity_score", 0)))
    for g in strategy.get("content_gaps", []):
        s, _ = _opp_score(g)
        g["opportunity_score"] = s
        # gaps carry no blocking/strategic_role signal → capped at HIGH, keeping CRITICAL rare
        g["priority"] = _priority_label(g, s)
    strategy["content_gaps"].sort(key=lambda g: -g.get("opportunity_score", 0))
    return strategy


def _context_hash(payload):
    return hashlib.md5((str(payload) + CS_VERSION + _ai.PROMPT_VERSION).encode()).hexdigest()


async def generate(strategy_doc, force=False):
    """Generate (or reuse) the content-strategy intelligence for a saved strategy."""
    db = get_db()
    mode = strategy_doc.get("mode")
    ctx = strategy_doc.get("business_context") or {}
    keywords = _norm_kw(strategy_doc.get("keywords_raw") or [])
    kw_groups = group_keywords(keywords)

    website_ctx = None
    if mode in ("existing", "new_with_site") and strategy_doc.get("audit_id"):
        pages = await db[COL_PAGES].find({"audit_id": strategy_doc["audit_id"]}).to_list(2000)
        site = await db[COL_SITE].find_one({"audit_id": strategy_doc["audit_id"]}) or {}
        website_ctx = _mode_a_context(pages, site.get("site_intelligence"), site.get("scores"))

    payload = {"mode": mode, "business_context": ctx, "scope": strategy_doc.get("scope"),
               "keyword_groups": kw_groups, "website_context": website_ctx}
    chash = _context_hash(payload)
    if not force and strategy_doc.get("context_hash") == chash and strategy_doc.get("strategy"):
        return strategy_doc["strategy"], True, 0

    user = (
        f"MODE: {mode}\nSCOPE: {strategy_doc.get('scope')}\n"
        f"BUSINESS CONTEXT (may be partial — intelligently expand):\n{ctx}\n\n"
        f"SUPPLIED KEYWORDS pre-grouped deterministically (respect these groupings; merge onto "
        f"same page where intent matches):\n{kw_groups}\n\n"
    )
    if website_ctx:
        user += (f"EXISTING WEBSITE INTELLIGENCE (already crawled by OmniSearchIQ — do NOT ask to recrawl; "
                 f"use to prepopulate, find Improve targets, internal links from existing pages, overlaps, "
                 f"and where a new offering fits):\n{website_ctx}\n\n")
    else:
        user += ("No existing website crawl for this offering. Build primarily from business context + keywords. "
                 "Mark pages as Create.\n\n")
    user += ("Produce the full content strategy JSON. For every opportunity and gap, provide the qualitative "
             "bands (business_relevance, coverage_gap, journey_importance, aeo_strength, geo_strength, effort, "
             "confidence) — OmniSearchIQ computes the numeric score deterministically. For every opportunity also "
             "set is_blocking and strategic_role honestly (CRITICAL must stay rare). Use the precise action "
             "vocabulary and fill why_this_target on the keyword→page map. Fill why_contextually_natural on every "
             "internal link (omit links without a real source-page reason). Set geo_state. Set roadmap "
             "dependency_type (Hard/Soft/None) so dependencies represent genuine sequencing only — do not schedule "
             "supporting content before the primary commercial destination exists when that destination is being created.")

    result = await _ai.chat_json(_SYSTEM, user, CS_SCHEMA, schema_name="content_strategy", max_tokens=16000)
    meta = result.pop("_meta", {})  # keep provider/token internals OUT of customer strategy
    strategy = _apply_scores(result)
    strategy["keyword_groups"] = kw_groups
    strategy["_versions"] = {"cs_version": CS_VERSION, "prompt_version": _ai.PROMPT_VERSION}
    strategy["opportunity_score_formula"] = ("business_relevance*30 + coverage_gap*25 + journey_importance*15 "
                                             "+ aeo*10 + geo*10 + confidence*10, scaled by effort multiplier")
    await db[COL_STRAT].update_one({"id": strategy_doc["id"]},
        {"$set": {"strategy": strategy, "context_hash": chash, "generated_at": _now(),
                  "cs_version": CS_VERSION, "status": "generated",
                  "_ai_meta": meta, "updated_at": _now()}})
    return strategy, False, 1
