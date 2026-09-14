"""Step 5 — Single Page SEO/AEO/GEO Strategy.

A PAGE strategy (not a website strategy). Two modes:
  - existing : fetch ONE live page (SSRF-safe) or reuse a stored owned PageKnowledge,
               deterministic facts + ONE AI intelligence call + deterministic page score.
  - planned  : no live URL; ONE AI planning call producing an outline + planning states.

Reuses: netsafe (fetch), extract (facts + main content), competitor._page_type,
seo_strategy._scrub (customer-safe scrubbing), the shared AI gateway (ai.chat_json).
NO website crawl. NO whole-site roadmap. Target 1 AI call (max 1 here).
"""
import hashlib
from datetime import datetime, timezone

from ..config import get_db
from .. import netsafe
from . import ai as _ai
from . import extract as _extract
from . import urls as U
from .competitor import _page_type, MEANINGFUL_MIN_WORDS  # noqa: F401
from .seo_strategy import _scrub

SP_VERSION = "sp-1.0"
COL = "osq_v2_seo_strategies"
COL_PAGES = "osq_v2_pages"
COL_SITE = "osq_v2_site"

PAGE_DIMS = ["Technical", "On-Page", "Content", "AEO", "GEO", "Semantic Coverage",
             "Entity Clarity", "Trust & Expertise", "Internal Linking", "Decision Usefulness"]
DIM_TAB = {"Technical": "technical", "On-Page": "on_page", "Content": "content",
           "AEO": "aeo", "GEO": "geo", "Semantic Coverage": "content",
           "Entity Clarity": "geo", "Trust & Expertise": "content",
           "Internal Linking": "internal_links", "Decision Usefulness": "content"}


def _now():
    return datetime.now(timezone.utc).isoformat()


def _flatten_headings(h):
    if isinstance(h, dict):
        out = []
        for v in h.values():
            if isinstance(v, list):
                out += [x for x in v if isinstance(x, str)]
        return out[:24]
    if isinstance(h, list):
        return [x for x in h if isinstance(x, str)][:24]
    return []


def _schema_types(schema):
    out = set()
    for s in (schema if isinstance(schema, list) else [schema] if schema else []):
        if isinstance(s, dict):
            t = s.get("@type") or s.get("type")
            if isinstance(t, list):
                out.update(str(x) for x in t)
            elif t:
                out.add(str(t))
    return sorted(out)


# --------------------------------------------------------------------------- fetch / facts
async def _stored_page(url, owner_id):
    db = get_db()
    norm = U.normalize_url(url if url.startswith("http") else "https://" + url)
    doc = await db[COL_PAGES].find_one({"page_identity.normalized_url": norm, "owner_id": owner_id})
    return doc


def _facts_from_stored(pk):
    md = pk.get("metadata") or {}
    heads = pk.get("headings") or {}
    mc = pk.get("main_content") or {}
    cf = pk.get("crawl_facts") or {}
    arch = pk.get("architecture") or {}
    ai = pk.get("ai_analysis") or {}
    hl = _flatten_headings(heads)
    url = (pk.get("page_identity") or {}).get("normalized_url")
    return {
        "url": url, "reused": True,
        "status_code": cf.get("status_code"), "https": cf.get("https"),
        "indexable": cf.get("indexable"), "canonical": md.get("canonical"),
        "redirect_count": cf.get("redirect_count") or 0,
        "title": md.get("title"), "title_length": md.get("title_length") or (len(md.get("title") or "")),
        "meta_description": md.get("meta_description"),
        "meta_description_length": md.get("meta_description_length") or (len(md.get("meta_description") or "")),
        "h1": (hl[0] if hl else None), "h1_count": heads.get("h1_count") if isinstance(heads, dict) else None,
        "headings": hl[:16], "word_count": mc.get("word_count"),
        "schema_types": _schema_types(pk.get("schema")),
        "internal_link_count": len(pk.get("internal_links") or []),
        "outgoing_internal_links": arch.get("outgoing_internal_links"),
        "incoming_internal_links": arch.get("incoming_internal_links"),
        "is_orphan": bool(arch.get("is_potential_orphan")),
        "content_excerpt": (mc.get("text") or "")[:2600],
        "page_type": ai.get("page_type") or _page_type(url or "", hl, _schema_types(pk.get("schema"))),
        "questions": (ai.get("questions") or [])[:12],
        "entities": (ai.get("entities") or [])[:16],
    }


async def _facts_from_fetch(url):
    norm = url if url.startswith("http") else "https://" + url
    netsafe.assert_url_safe(norm)
    client = netsafe.make_client()
    try:
        r = await netsafe.safe_get(client, norm)
    finally:
        await client.aclose()
    content = r.get("content")
    if isinstance(content, bytes):
        content = content.decode("utf-8", "ignore")
    final_url = r["final_url"]
    site_host = U.registrable_host(final_url)
    doc = _extract.parse_document(content or "", final_url, site_host)
    try:
        main_text, _b, _n, _bl, _m = _extract.isolate_main_content(content or "")
    except Exception:  # noqa: BLE001
        main_text = doc.get("full_text") or ""
    hl = _flatten_headings(doc.get("headings"))
    stypes = _schema_types(doc.get("schema"))
    path = U.normalize_url(final_url)
    wc = len((main_text or "").split())
    return {
        "url": U.normalize_url(final_url), "reused": False,
        "status_code": r.get("status_code"), "https": final_url.startswith("https"),
        "indexable": doc.get("indexable"), "canonical": doc.get("canonical"),
        "redirect_count": len(r.get("redirect_chain") or []),
        "title": doc.get("title"), "title_length": doc.get("title_length") or 0,
        "meta_description": doc.get("meta_description"),
        "meta_description_length": doc.get("meta_description_length") or 0,
        "h1": (hl[0] if hl else None),
        "h1_count": len((doc.get("headings") or {}).get("h1") or []),
        "headings": hl[:16], "word_count": wc, "schema_types": stypes,
        "internal_link_count": len(doc.get("internal_links") or []),
        "outgoing_internal_links": len(doc.get("internal_links") or []),
        "incoming_internal_links": None, "is_orphan": None,
        "content_excerpt": (main_text or "")[:2600],
        "page_type": _page_type(path, hl, stypes),
        "questions": [], "entities": [],
    }


async def resolve_page_facts(url, owner_id):
    pk = await _stored_page(url, owner_id)
    if pk and (pk.get("main_content") or {}).get("word_count"):
        return _facts_from_stored(pk)
    return await _facts_from_fetch(url)


async def _site_context(url, owner_id):
    """Minimal connected-site context IF the page belongs to an already-analyzed owned site."""
    db = get_db()
    dom = U.registrable_host(url if url.startswith("http") else "https://" + url)
    if not dom:
        return None
    for w in await db.osq_websites.find({"owner_id": owner_id}).to_list(300):
        if U.registrable_host(w.get("url") or "") == dom:
            a = await db.osq_audits.find_one({"website_id": w["id"], "audit_engine_version": "2.0"},
                                             sort=[("sequence", -1)])
            if not a:
                return None
            site = await db[COL_SITE].find_one({"audit_id": a["id"]}) or {}
            si = site.get("site_intelligence") or {}
            if not si:
                return None
            return {
                "domain": dom,
                "clusters": [c.get("label") or c.get("cluster_name") for c in (si.get("clusters") or [])][:10],
                "related_pages": [p.get("url") for p in (site.get("scores", {}).get("meaningful_sample") or [])][:12],
                "topic_gaps": (si.get("topic_gaps") or [])[:6],
            }
    return None


# --------------------------------------------------------------------------- AI schema
_BAND = {"type": "string", "enum": ["High", "Medium", "Low"]}
_RATING = {"type": "string", "enum": ["EXCELLENT", "STRONG", "ADEQUATE", "WEAK", "POOR",
                                      "NOT_APPLICABLE", "LIMITED_COVERAGE",
                                      "READY", "PLANNED", "RECOMMENDED", "REQUIRED_BEFORE_PUBLISH", "NEEDS_DEFINITION"]}
_APPLIC = {"type": "string", "enum": ["APPLICABLE", "NOT_APPLICABLE", "LIMITED_COVERAGE"]}
_PRIO = {"type": "string", "enum": ["CRITICAL", "HIGH", "MEDIUM", "LOW", "NONE"]}
_EFFORT = {"type": "string", "enum": ["LOW", "MEDIUM", "HIGH"]}
_CHK_STATUS = {"type": "string", "enum": ["PASSED", "NEEDS_ATTENTION", "HIGH_PRIORITY", "LIMITED_COVERAGE",
                                          "NOT_APPLICABLE", "PLANNED", "RECOMMENDED", "REQUIRED_BEFORE_PUBLISH"]}
_CHK_GROUP = {"type": "string", "enum": ["Technical", "On-Page", "Content", "AEO", "GEO",
                                         "Internal Linking", "Structured Data", "Trust"]}


def _strs():
    return {"type": "array", "items": {"type": "string"}}


SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["page_summary", "dimensions", "top_priorities", "quick_wins", "strengths",
                 "needs_attention", "on_page", "content", "aeo", "geo", "technical",
                 "internal_links", "structured_data", "advanced_opportunities", "checklist", "execution_plan"],
    "properties": {
        "page_summary": {"type": "object", "additionalProperties": False,
            "required": ["summary", "page_type", "page_purpose", "primary_topic", "primary_intent",
                         "journey_stage", "business_goal", "conversion_goal"],
            "properties": {k: {"type": "string"} for k in
                ["summary", "page_type", "page_purpose", "primary_topic", "primary_intent",
                 "journey_stage", "business_goal", "conversion_goal"]}},
        "dimensions": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["dimension", "rating", "applicability", "confidence", "why", "strengths",
                         "weaknesses", "recommended_action"],
            "properties": {"dimension": {"type": "string", "enum": PAGE_DIMS}, "rating": _RATING,
                           "applicability": _APPLIC, "confidence": _BAND, "why": {"type": "string"},
                           "strengths": _strs(), "weaknesses": _strs(),
                           "recommended_action": {"type": "string"}}}},
        "top_priorities": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["title", "why", "priority", "effort"],
            "properties": {"title": {"type": "string"}, "why": {"type": "string"},
                           "priority": _PRIO, "effort": _EFFORT}}},
        "quick_wins": _strs(),
        "strengths": _strs(),
        "needs_attention": _strs(),
        "on_page": {"type": "object", "additionalProperties": False,
            "required": ["suggested_url", "title_strategy", "suggested_meta_title", "meta_description_strategy",
                         "suggested_meta_description", "h1_strategy", "suggested_h1", "heading_architecture",
                         "intent_alignment", "audience_clarity", "cta_alignment", "differentiation", "conversion_alignment"],
            "properties": {
                "suggested_url": {"type": "string"}, "title_strategy": {"type": "string"},
                "suggested_meta_title": {"type": "string"}, "meta_description_strategy": {"type": "string"},
                "suggested_meta_description": {"type": "string"}, "h1_strategy": {"type": "string"},
                "suggested_h1": {"type": "string"}, "heading_architecture": _strs(),
                "intent_alignment": {"type": "string"}, "audience_clarity": {"type": "string"},
                "cta_alignment": {"type": "string"}, "differentiation": {"type": "string"},
                "conversion_alignment": {"type": "string"}}},
        "content": {"type": "object", "additionalProperties": False,
            "required": ["content_objective", "audience_need", "supporting_topics", "semantic_concepts",
                         "recommended_sections", "questions_to_answer", "entities_to_cover", "trust_requirements",
                         "differentiation", "first_party_opportunities", "cta_guidance"],
            "properties": {
                "content_objective": {"type": "string"}, "audience_need": {"type": "string"},
                "supporting_topics": _strs(), "semantic_concepts": _strs(),
                "recommended_sections": {"type": "array", "items": {"type": "object", "additionalProperties": False,
                    "required": ["section", "purpose", "action"],
                    "properties": {"section": {"type": "string"}, "purpose": {"type": "string"},
                                   "action": {"type": "string", "enum": ["KEEP", "IMPROVE", "ADD", "REMOVE", "REPOSITION", "PLANNED"]}}}},
                "questions_to_answer": _strs(), "entities_to_cover": _strs(),
                "trust_requirements": _strs(), "differentiation": {"type": "string"},
                "first_party_opportunities": _strs(), "cta_guidance": {"type": "string"}}},
        "aeo": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["question", "intent", "current_state", "recommended_answer_approach",
                         "suggested_placement", "recommended_format", "why_it_matters", "priority"],
            "properties": {"question": {"type": "string"}, "intent": {"type": "string"},
                           "current_state": {"type": "string"}, "recommended_answer_approach": {"type": "string"},
                           "suggested_placement": {"type": "string"}, "recommended_format": {"type": "string"},
                           "why_it_matters": {"type": "string"}, "priority": _PRIO}}},
        "geo": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["signal", "current_state", "recommended_improvement", "stronger_implementation", "priority"],
            "properties": {"signal": {"type": "string"}, "current_state": {"type": "string"},
                           "recommended_improvement": {"type": "string"}, "stronger_implementation": {"type": "string"},
                           "priority": _PRIO}}},
        "technical": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["signal", "state", "requirement", "priority"],
            "properties": {"signal": {"type": "string"}, "state": {"type": "string"},
                           "requirement": {"type": "string"}, "priority": _PRIO}}},
        "internal_links": {"type": "object", "additionalProperties": False,
            "required": ["links_in", "links_out", "note"],
            "properties": {
                "links_in": {"type": "array", "items": {"type": "object", "additionalProperties": False,
                    "required": ["source", "relationship", "why_natural", "anchor_direction", "priority", "proposed"],
                    "properties": {"source": {"type": "string"}, "relationship": {"type": "string"},
                                   "why_natural": {"type": "string"}, "anchor_direction": {"type": "string"},
                                   "priority": _PRIO, "proposed": {"type": "boolean"}}}},
                "links_out": {"type": "array", "items": {"type": "object", "additionalProperties": False,
                    "required": ["target", "relationship", "why_natural", "anchor_direction", "priority", "proposed"],
                    "properties": {"target": {"type": "string"}, "relationship": {"type": "string"},
                                   "why_natural": {"type": "string"}, "anchor_direction": {"type": "string"},
                                   "priority": _PRIO, "proposed": {"type": "boolean"}}}},
                "note": {"type": "string"}}},
        "structured_data": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["recommended_type", "why_applicable", "required_content"],
            "properties": {"recommended_type": {"type": "string"}, "why_applicable": {"type": "string"},
                           "required_content": {"type": "string"}}}},
        "advanced_opportunities": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["title", "observation", "why_easy_to_miss", "strategic_consequence", "recommended_action", "priority"],
            "properties": {"title": {"type": "string"}, "observation": {"type": "string"},
                           "why_easy_to_miss": {"type": "string"}, "strategic_consequence": {"type": "string"},
                           "recommended_action": {"type": "string"}, "priority": _PRIO}}},
        "checklist": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["checkpoint", "group", "status", "priority", "what_we_found", "recommended_action", "acceptance_criteria"],
            "properties": {"checkpoint": {"type": "string"}, "group": _CHK_GROUP, "status": _CHK_STATUS,
                           "priority": _PRIO, "what_we_found": {"type": "string"},
                           "recommended_action": {"type": "string"}, "acceptance_criteria": {"type": "string"}}}},
        "execution_plan": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["phase", "task", "priority", "reason", "owner_type", "effort", "acceptance_criteria"],
            "properties": {"phase": {"type": "string", "enum": ["PRE_PUBLISH", "LAUNCH", "POST_PUBLISH", "NOW", "NEXT", "VERIFY"]},
                           "task": {"type": "string"}, "priority": _PRIO, "reason": {"type": "string"},
                           "owner_type": {"type": "string", "enum": ["SEO", "CONTENT", "DEVELOPER", "DESIGN", "SME", "MARKETING"]},
                           "effort": _EFFORT, "acceptance_criteria": {"type": "string"}}}},
    },
}

_SAFE = (
    "AEO = Answer Engine Optimization. GEO = Generative Engine Optimization (entity clarity, fact specificity, "
    "first-party evidence, definitions, extractable passages, machine readability) and NEVER geographic/local SEO. "
    "Everything must be SPECIFIC to THIS page's actual topic/intent/content/entities - never generic advice that "
    "could be pasted onto another page. Do NOT enforce exact character counts, keyword density or rigid word/meta "
    "lengths. Do NOT default to FAQ accordions or FAQPage/LocalBusiness/Article schema; recommend the specific answer "
    "format and structured-data type the content genuinely supports, and never promise rankings, rich results, "
    "traffic or AI citations (use 'designed to strengthen', 'addresses the gap', 'improves extractability'). "
    "Do NOT invent search volume, difficulty, backlinks, rankings or facts. Never use em dashes. Return ONLY the JSON."
)
_SYS_EXISTING = (
    "You are OmniSearchIQ Search Intelligence producing a focused SINGLE-PAGE SEO/AEO/GEO strategy for ONE live web "
    "page from already-extracted facts. Actively CHECK the page (not just write recommendations): does it satisfy "
    "its intent and business role, is the primary topic clear, is content useful and differentiated, are important "
    "questions answered directly and extractably, are entities/facts clear and first-party evidence surfaced, is key "
    "information buried, is decision information missing, is the commercial bridge/CTA aligned. Rate each applicable "
    "dimension EXCELLENT/STRONG/ADEQUATE/WEAK/POOR (LIMITED_COVERAGE when content is too thin, NOT_APPLICABLE when the "
    "dimension does not apply to this page type) with page-specific reasoning. This is a PAGE strategy: no whole-site "
    "roadmap, no sitewide claims. Only surface Off-Page/internal-link items that genuinely apply to this page. "
    "For existing-page recommended_sections use KEEP/IMPROVE/ADD/REMOVE/REPOSITION comparing current vs recommended "
    "structure. 2-5 advanced opportunities max (things standard audits miss). Checklist statuses: PASSED for healthy "
    "checks, NEEDS_ATTENTION/HIGH_PRIORITY otherwise, LIMITED_COVERAGE when evidence is thin. " + _SAFE
)
_SYS_PLANNED = (
    "You are OmniSearchIQ Search Intelligence producing a focused SINGLE-PAGE launch strategy for a NEW / PLANNED page "
    "that does not exist yet, from the supplied page brief. Do NOT invent audit scores. Use PLANNING states for "
    "dimensions and checklist: READY/PLANNED/RECOMMENDED/REQUIRED_BEFORE_PUBLISH/NEEDS_DEFINITION and "
    "PLANNED/RECOMMENDED/REQUIRED_BEFORE_PUBLISH statuses (NOT PASSED). Produce a genuinely useful page outline: "
    "recommended_sections use action=ADD or PLANNED. recommended_answer_approach, entities, sections, questions must "
    "be specific to the described offering/audience/topic. execution_plan uses PRE_PUBLISH/LAUNCH/POST_PUBLISH. For "
    "internal links without site intelligence, do NOT invent URLs - give relationship guidance (proposed=true). " + _SAFE
)


# --------------------------------------------------------------------------- deterministic scoring
_R2N = {"EXCELLENT": 92, "STRONG": 82, "ADEQUATE": 68, "WEAK": 48, "POOR": 30}
_DIM_W = {"Technical": 16, "On-Page": 14, "Content": 16, "AEO": 12, "GEO": 10,
          "Semantic Coverage": 8, "Entity Clarity": 8, "Trust & Expertise": 6,
          "Internal Linking": 6, "Decision Usefulness": 4}


def _det_dims(facts):
    """Deterministic factual dimension values (0-1) from page facts."""
    from statistics import mean
    d = {}
    tech = [1.0 if facts.get("status_code") == 200 else 0.0,
            1.0 if facts.get("https") else 0.0,
            1.0 if facts.get("indexable") else 0.0,
            1.0 if facts.get("canonical") else 0.5,
            0.0 if (facts.get("redirect_count") or 0) > 1 else 1.0]
    d["Technical"] = mean(tech)
    tl = facts.get("title_length") or 0
    dl = facts.get("meta_description_length") or 0
    op = [1.0 if 15 <= tl <= 65 else (0.6 if tl else 0.0),
          1.0 if 50 <= dl <= 170 else (0.5 if dl else 0.0),
          1.0 if facts.get("h1_count") == 1 else (0.5 if (facts.get("h1_count") or 0) >= 1 else 0.0)]
    d["On-Page"] = mean(op)
    il = []
    if facts.get("is_orphan") is not None:
        il.append(0.0 if facts.get("is_orphan") else 1.0)
    il.append(1.0 if (facts.get("outgoing_internal_links") or 0) > 0 else 0.0)
    d["Internal Linking"] = mean(il) if il else None
    return d


def _page_score(facts, dims):
    """Blend deterministic facts (Technical/On-Page/Internal Linking) with AI ratings for the rest."""
    det = _det_dims(facts)
    vals, wts = [], []
    for dim in dims:
        name = dim.get("dimension")
        if dim.get("applicability") != "APPLICABLE":
            continue
        w = _DIM_W.get(name, 6)
        if name in det and det[name] is not None:
            v = det[name] * 100
        else:
            v = _R2N.get(dim.get("rating"))
        if v is None:
            continue
        vals.append(v * w)
        wts.append(w)
    if not wts:
        return None, 0, "INSUFFICIENT_EVIDENCE"
    score = round(sum(vals) / sum(wts))
    n = len(wts)
    status = "ESTABLISHED" if n >= 6 else "PROVISIONAL" if n >= 3 else "INSUFFICIENT_EVIDENCE"
    return score, n, status


def _label(s):
    if s is None:
        return "Insufficient Evidence"
    return ("Exceptional" if s >= 90 else "Strong" if s >= 80 else "Good" if s >= 70
            else "Moderate" if s >= 60 else "Weak" if s >= 40 else "Poor")


_PRI_ORDER = {"CRITICAL": 3, "HIGH": 2, "MEDIUM": 1, "LOW": 0, "NONE": -1}


def _finalize(ai, facts, mode):
    dims = []
    for d in ai.get("dimensions", []):
        rating = d.get("rating")
        dims.append({**d, "tab": DIM_TAB.get(d["dimension"], "content")})
    if mode == "existing":
        score, n_dims, status = _page_score(facts, ai.get("dimensions", []))
        # reconcile individual dimension display scores (deterministic facts where available)
        det = _det_dims(facts)
        for d in dims:
            nm = d["dimension"]
            d["score"] = round(det[nm] * 100) if (nm in det and det[nm] is not None) else _R2N.get(d.get("rating"))
        overall = {"planning_readiness": False, "page_score": score, "score_status": status,
                   "score_label": _label(score), "dims_evaluated": n_dims}
    else:
        for d in dims:
            d["score"] = None
        overall = {"planning_readiness": True, "page_score": None, "score_status": "PLANNING",
                   "score_label": "Pre-Publish Plan", "dims_evaluated": 0}

    checklist = ai.get("checklist", [])
    for i, c in enumerate(checklist):
        c["check_id"] = f"chk-{i+1:03d}"
    counts = {}
    for c in checklist:
        counts[c.get("status", "NEEDS_ATTENTION")] = counts.get(c.get("status", "NEEDS_ATTENTION"), 0) + 1

    tp = sorted(ai.get("top_priorities", []), key=lambda x: -_PRI_ORDER.get(x.get("priority"), 0))
    adv = sorted(ai.get("advanced_opportunities", []), key=lambda x: -_PRI_ORDER.get(x.get("priority"), 0))

    result = {
        "mode": "single_page", "single_page_mode": mode,
        "page_facts": facts,
        "page_summary": ai.get("page_summary", {}),
        "overall": overall,
        "dimensions": dims,
        "top_priorities": tp, "quick_wins": ai.get("quick_wins", []),
        "strengths": ai.get("strengths", []), "needs_attention": ai.get("needs_attention", []),
        "on_page": ai.get("on_page", {}), "content": ai.get("content", {}),
        "aeo": ai.get("aeo", []), "geo": ai.get("geo", []), "technical": ai.get("technical", []),
        "internal_links": ai.get("internal_links", {}), "structured_data": ai.get("structured_data", []),
        "advanced_opportunities": adv, "checklist": checklist, "checklist_counts": counts,
        "execution_plan": ai.get("execution_plan", []),
        "source_versions": {"single_page_version": SP_VERSION, "prompt_version": _ai.PROMPT_VERSION},
    }
    return _scrub(result)


def _context_hash(payload):
    return hashlib.md5((str(payload) + SP_VERSION + _ai.PROMPT_VERSION).encode()).hexdigest()


async def _set_progress(sid, pct, msg):
    try:
        await get_db()[COL].update_one({"id": sid}, {"$set": {"progress_percent": pct,
            "progress_message": msg, "updated_at": _now()}})
    except Exception:  # noqa: BLE001
        pass


# --------------------------------------------------------------------------- generate
async def generate(strategy_doc, force=False):
    db = get_db()
    sid = strategy_doc["id"]
    mode = strategy_doc.get("single_page_mode", "existing")
    ctx = strategy_doc.get("business_context") or {}
    owner_id = strategy_doc["owner_id"]

    if mode == "existing":
        await _set_progress(sid, 20, "Analyzing page context")
        facts = await resolve_page_facts(strategy_doc["page_url"], owner_id)
        site_ctx = await _site_context(strategy_doc["page_url"], owner_id)
        chash = _context_hash({"facts": facts, "ctx": ctx, "site": site_ctx})
        if not force and strategy_doc.get("context_hash") == chash and strategy_doc.get("strategy"):
            return strategy_doc["strategy"], True, 0
        base = (f"BUSINESS/PAGE CONTEXT (may be partial):\n{ctx}\n\n"
                f"EXTRACTED PAGE FACTS (already fetched - do NOT ask to refetch):\n{facts}\n\n"
                + (f"CONNECTED SITE CONTEXT (reuse, do NOT crawl):\n{site_ctx}\n\n" if site_ctx else
                   "No connected site intelligence is available; give internal-link relationship guidance (proposed).\n\n"))
        user = base + ("Produce the complete SINGLE-PAGE strategy: page_summary, a rating for each applicable dimension, "
                       "top_priorities, quick_wins, strengths, needs_attention, on_page (compare current vs recommended, "
                       "give suggested title/meta/H1), content (KEEP/IMPROVE/ADD/REMOVE/REPOSITION sections), page-specific "
                       "AEO questions, GEO signals, page-relevant technical checks, internal links, applicable structured "
                       "data, 2-5 advanced opportunities, a grouped page checklist (mark healthy checks PASSED), and a "
                       "concise NOW/NEXT/VERIFY execution plan.")
        sys = _SYS_EXISTING
    else:
        await _set_progress(sid, 20, "Analyzing page context")
        chash = _context_hash({"ctx": ctx, "mode": mode})
        if not force and strategy_doc.get("context_hash") == chash and strategy_doc.get("strategy"):
            return strategy_doc["strategy"], True, 0
        facts = {"reused": False, "planned": True}
        base = (f"PLANNED PAGE BRIEF (may be partial):\n{ctx}\n\n")
        user = base + ("Produce the complete PLANNED SINGLE-PAGE launch strategy: page_summary, PLANNING-state dimensions, "
                       "top_priorities, quick_wins, strengths (planned advantages), needs_attention (gaps to define), "
                       "on_page framework (suggested URL/title/meta/H1/heading architecture), content outline "
                       "(recommended_sections action=ADD/PLANNED), AEO questions to answer, GEO signals to build, "
                       "pre-publish technical requirements, internal-link relationship guidance (proposed), applicable "
                       "structured data, 2-5 advanced opportunities, a grouped PLANNED checklist, and a "
                       "PRE_PUBLISH/LAUNCH/POST_PUBLISH execution plan.")
        sys = _SYS_PLANNED

    await _set_progress(sid, 40, "Evaluating on-page & content")
    res = await _ai.chat_json(sys, user, SCHEMA, schema_name="single_page_strategy", max_tokens=18000)
    meta = res.pop("_meta", {})
    await _set_progress(sid, 75, "Identifying improvements")
    strategy = _finalize(res, facts, mode)
    strategy["scope"] = "Single Page"
    await _set_progress(sid, 90, "Building page checklist")
    strategy["source_versions"]["single_page_version"] = SP_VERSION

    await db[COL].update_one({"id": sid},
        {"$set": {"strategy": strategy, "context_hash": chash, "generated_at": _now(),
                  "seo_version": SP_VERSION, "status": "generated", "single_page_mode": mode,
                  "progress_percent": 100, "progress_message": "Page strategy complete",
                  "_ai_meta": {"single_page": meta}, "updated_at": _now()}})
    return strategy, False, 1
