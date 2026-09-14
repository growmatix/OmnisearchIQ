"""Step 4A Phase 1.2 - Per-Page Deep Search Intelligence.

Applies OmniSearchIQ Intelligence to persisted pages (batched, tiered, page-type-aware),
persists normalized per-page judgments, and aggregates them into real category coverage +
recalculated affected scores (Content, AEO, GEO, AI Readiness, Semantic SEO, Entity Clarity,
Trust & Expertise). No recrawl. Reuses source hashes for incremental reanalysis.
"""
import hashlib
import re
from datetime import datetime, timezone

from ..config import get_db
from . import ai as _ai
from .competitor import _page_type, MEANINGFUL_MIN_WORDS

COL = "osq_v2_page_intel"
COL_PAGES = "osq_v2_pages"
ANALYSIS_VERSION = "pi-1.2"

# per-page dimensions the intelligence layer judges (technical facts stay deterministic elsewhere)
PAGE_DIMS = ["on_page", "content", "intent", "journey", "semantic", "aeo", "geo",
             "entity", "trust", "internal_authority", "differentiation", "decision_usefulness"]

# which page types make each answer/generative dimension APPLICABLE (honest coverage)
TIER1_TYPES = {"homepage", "service", "product", "location", "pricing", "comparison", "hub", "category"}


def _now():
    return datetime.now(timezone.utc).isoformat()


def _flatten_headings(h):
    if isinstance(h, dict):
        out = []
        for v in h.values():
            if isinstance(v, list):
                out += [x for x in v if isinstance(x, str)]
        return out[:20]
    if isinstance(h, list):
        return [x for x in h if isinstance(x, str)][:20]
    return []


def _schema_types(pg):
    out = set()
    sch = pg.get("schema") or []
    for s in (sch if isinstance(sch, list) else [sch]):
        if isinstance(s, dict):
            t = s.get("@type") or s.get("type")
            if isinstance(t, list):
                out.update(str(x) for x in t)
            elif t:
                out.add(str(t))
    return sorted(out)


def _page_context(pg):
    """Compact, boilerplate-free context for one page (never raw PageKnowledge to the customer)."""
    url = (pg.get("page_identity") or {}).get("normalized_url") or pg.get("url") or ""
    heads = _flatten_headings(pg.get("headings"))
    mc = pg.get("main_content") or {}
    path = re.sub(r"^https?://[^/]+", "", url)
    ptype = _page_type(path, heads, _schema_types(pg))
    text = (mc.get("text") or "")[:1400]
    return {
        "url": url, "page_type": ptype,
        "title": (pg.get("metadata") or {}).get("title"),
        "meta_description": (pg.get("metadata") or {}).get("meta_description"),
        "h1": (heads[0] if heads else None), "headings": heads[:14],
        "word_count": mc.get("word_count"), "schema_types": _schema_types(pg),
        "internal_link_count": len(pg.get("internal_links") or []),
        "content_excerpt": text,
    }


def _source_hash(ctx):
    return hashlib.md5((str(ctx) + ANALYSIS_VERSION + _ai.PROMPT_VERSION).encode()).hexdigest()


_RATING = {"type": "string", "enum": ["EXCELLENT", "STRONG", "ADEQUATE", "WEAK", "POOR", "FAIL",
                                      "NOT_APPLICABLE", "LIMITED_ANALYSIS"]}
_BAND = {"type": "string", "enum": ["High", "Medium", "Low"]}

_DIM_OBJ = {"type": "object", "additionalProperties": False,
            "required": ["rating", "applicable", "coverage_pct"],
            "properties": {"rating": _RATING, "applicable": {"type": "boolean"},
                           "coverage_pct": {"type": "integer"}}}

SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["pages"],
    "properties": {"pages": {"type": "array", "items": {"type": "object", "additionalProperties": False,
        "required": ["url", "page_type", "page_purpose", "confidence", "dimensions", "strengths",
                     "needs_attention", "aeo_findings", "geo_findings", "advanced_opportunities",
                     "questions", "entities"],
        "properties": {
            "url": {"type": "string"}, "page_type": {"type": "string"}, "page_purpose": {"type": "string"},
            "confidence": _BAND,
            "dimensions": {"type": "object", "additionalProperties": False,
                           "required": PAGE_DIMS, "properties": {d: _DIM_OBJ for d in PAGE_DIMS}},
            "strengths": {"type": "array", "items": {"type": "string"}},
            "needs_attention": {"type": "array", "items": {"type": "string"}},
            "aeo_findings": {"type": "array", "items": {"type": "object", "additionalProperties": False,
                "required": ["question", "state", "what_we_found", "recommended_improvement"],
                "properties": {"question": {"type": "string"},
                               "state": {"type": "string", "enum": ["ANSWERED", "PARTIALLY_ANSWERED",
                                         "BURIED", "WRONG_PAGE", "MISSING", "NOT_APPLICABLE"]},
                               "what_we_found": {"type": "string"}, "recommended_improvement": {"type": "string"}}}},
            "geo_findings": {"type": "array", "items": {"type": "object", "additionalProperties": False,
                "required": ["signal", "current_state", "what_we_found", "recommended_improvement"],
                "properties": {"signal": {"type": "string"}, "current_state": {"type": "string"},
                               "what_we_found": {"type": "string"}, "recommended_improvement": {"type": "string"}}}},
            "advanced_opportunities": {"type": "array", "items": {"type": "object", "additionalProperties": False,
                "required": ["title", "observation", "why_easy_to_miss", "recommended_action"],
                "properties": {"title": {"type": "string"}, "observation": {"type": "string"},
                               "why_easy_to_miss": {"type": "string"}, "recommended_action": {"type": "string"}}}},
            "questions": {"type": "array", "items": {"type": "string"}},
            "entities": {"type": "array", "items": {"type": "string"}},
        }}}},
}

_SYS = (
    "You are OmniSearchIQ Search Intelligence performing DEEP per-page analysis. You are given already-extracted "
    "facts for a batch of pages from ONE website. For EACH page you actively CHECK the page (do not just write "
    "recommendations): does it satisfy its intent and business role, is the primary topic clear, is content useful "
    "and differentiated, does it support the right journey stage, are important questions answered directly and "
    "extractably, are entities and their relationships clear, are facts specific and first-party evidence surfaced, "
    "is important information buried, is decision information missing. "
    "AEO = Answer Engine Optimization. GEO = Generative Engine Optimization (entity clarity, fact structure, "
    "first-party evidence, extractable answers) and NEVER geographic/local SEO. "
    "Be PAGE-TYPE-AWARE: only mark a dimension applicable=true when it genuinely applies to that page type, and set "
    "coverage_pct to the share of that dimension's applicable checkpoints you could actually evaluate from the "
    "supplied content (0-100). Use LIMITED_ANALYSIS when content is too thin to judge. "
    "aeo_findings/geo_findings/advanced_opportunities must be SPECIFIC to the page's actual content (cite the real "
    "topic/entity/section); never generic. Do NOT default to recommending FAQ accordions, FAQPage schema, "
    "LocalBusiness schema, or 'add schema for AI citations'; recommend the specific format the content supports. "
    "Never invent facts, inclusions, statistics, rankings, traffic, backlinks or AI citations. Never use em dashes. "
    "Return ONLY JSON matching the schema."
)


async def _analyze_batch(pages_ctx):
    user = ("Analyze these pages. For each, judge all dimensions (applicable + coverage_pct + rating), list concrete "
            "strengths and needs_attention, page-specific AEO findings (questions and how well they are answered), "
            "page-specific GEO findings (entity/fact/first-party clarity), and 0-3 advanced opportunities a strong "
            "SEO might miss.\n\nPAGES:\n" + str(pages_ctx))
    res = await _ai.chat_json(_SYS, user, SCHEMA, schema_name="page_deep_intel", max_tokens=16000)
    return res


def _eligible(pages):
    out = []
    for pg in pages:
        ctx = _page_context(pg)
        if (ctx.get("word_count") or 0) < MEANINGFUL_MIN_WORDS:
            continue
        if ctx["page_type"] in ("utility",):
            continue
        out.append((pg, ctx))
    return out


async def run(audit_id, website_id, owner_id, deep_cap=15, batch=3, force=False):
    """Bounded, tiered per-page deep analysis with source-hash reuse. Returns run stats."""
    db = get_db()
    pages = await db[COL_PAGES].find({"audit_id": audit_id}).to_list(1000)
    elig = _eligible(pages)
    # tier: Tier-1 page types first, then by word count
    elig.sort(key=lambda pc: (0 if pc[1]["page_type"] in TIER1_TYPES else 1, -(pc[1].get("word_count") or 0)))
    selected = elig[:deep_cap]

    stats = {"eligible": len(elig), "selected": len(selected), "calls": 0, "reused": 0,
             "tokens_in": 0, "tokens_out": 0, "cost": 0.0, "retries": 0, "fallbacks": 0}
    to_analyze = []
    for pg, ctx in selected:
        h = _source_hash(ctx)
        existing = await db[COL].find_one({"audit_id": audit_id, "url": ctx["url"]})
        if existing and existing.get("source_hash") == h and not force:
            stats["reused"] += 1
            continue
        to_analyze.append((pg, ctx, h))

    for i in range(0, len(to_analyze), batch):
        chunk = to_analyze[i:i + batch]
        res = await _analyze_batch([c[1] for c in chunk])
        meta = res.pop("_meta", {}) or {}
        stats["calls"] += 1
        stats["tokens_in"] += meta.get("prompt_tokens", 0) or 0
        stats["tokens_out"] += meta.get("completion_tokens", 0) or 0
        stats["cost"] += meta.get("cost_usd", 0.0) or 0.0
        stats["retries"] += meta.get("retries", 0) or 0
        stats["fallbacks"] += 1 if meta.get("fallback") else 0
        by_url = {p.get("url"): p for p in res.get("pages", [])}
        for pg, ctx, h in chunk:
            pj = by_url.get(ctx["url"]) or _match_by_index(res, ctx)
            if not pj:
                continue
            dims = pj.get("dimensions", {})
            applicable = [d for d in PAGE_DIMS if dims.get(d, {}).get("applicable")]
            cov = round(sum(dims.get(d, {}).get("coverage_pct", 0) for d in applicable) / max(1, len(applicable)))
            doc = {"id": f"pi-{audit_id[:8]}-{hashlib.md5(ctx['url'].encode()).hexdigest()[:8]}",
                   "audit_id": audit_id, "website_id": website_id, "owner_id": owner_id,
                   "url": ctx["url"], "page_type": ctx["page_type"], "page_purpose": pj.get("page_purpose"),
                   "tier": 1 if ctx["page_type"] in TIER1_TYPES else 2,
                   "analysis_version": ANALYSIS_VERSION, "source_hash": h,
                   "status": "analyzed", "coverage": cov, "confidence": pj.get("confidence"),
                   "dimensions": dims, "strengths": pj.get("strengths", []),
                   "findings": pj.get("needs_attention", []), "aeo_findings": pj.get("aeo_findings", []),
                   "geo_findings": pj.get("geo_findings", []),
                   "advanced_opportunities": pj.get("advanced_opportunities", []),
                   "questions": pj.get("questions", []), "entities": pj.get("entities", []),
                   "updated_at": _now()}
            await db[COL].update_one({"audit_id": audit_id, "url": ctx["url"]}, {"$set": doc}, upsert=True)
    return stats


def _match_by_index(res, ctx):
    for p in res.get("pages", []):
        if (p.get("url") or "").rstrip("/") == ctx["url"].rstrip("/"):
            return p
    return None


# ------------------------------------------------------------------ aggregation + scoring
_RATING_SCORE = {"EXCELLENT": 92, "STRONG": 82, "ADEQUATE": 68, "WEAK": 48, "POOR": 30, "FAIL": 15}
_DIM_CATEGORY = {"content": "Content", "semantic": "Semantic SEO", "entity": "Entity Clarity",
                 "trust": "Trust & Expertise", "aeo": "AEO", "geo": "GEO",
                 "internal_authority": "Internal Linking"}


def _status(coverage, n_pages, representative=True):
    if coverage >= 0.6 and n_pages >= 5 and representative:
        return "ESTABLISHED"
    if coverage >= 0.3 and n_pages >= 3:
        return "PROVISIONAL"
    return "INSUFFICIENT_EVIDENCE"


async def aggregate(audit_id):
    """Aggregate persisted per-page judgments into website-level category coverage + recalculated scores."""
    db = get_db()
    docs = await db[COL].find({"audit_id": audit_id, "status": "analyzed"}).to_list(1000)
    eligible = len(_eligible(await db[COL_PAGES].find({"audit_id": audit_id}).to_list(2000)))
    # site-wide representativeness: cap at PROVISIONAL until most eligible pages are deeply analyzed
    representative = eligible > 0 and (len(docs) / eligible) >= 0.5
    dim_scores, dim_cov, dim_pages = {}, {}, {}
    for d in PAGE_DIMS:
        vals, covs = [], []
        for doc in docs:
            dd = (doc.get("dimensions") or {}).get(d, {})
            if not dd.get("applicable"):
                continue
            covs.append((dd.get("coverage_pct", 0) or 0) / 100.0)
            if dd.get("rating") in _RATING_SCORE:
                vals.append(_RATING_SCORE[dd["rating"]])
        if covs:
            dim_cov[d] = round(sum(covs) / len(covs), 3)
            dim_pages[d] = len(covs)
            if vals:
                dim_scores[d] = round(sum(vals) / len(vals))

    # AI Readiness = blend of aeo, geo, entity, semantic
    blend = [dim_scores[x] for x in ("aeo", "geo", "entity", "semantic") if x in dim_scores]
    blend_cov = [dim_cov[x] for x in ("aeo", "geo", "entity", "semantic") if x in dim_cov]
    categories = {}
    for d, cat in _DIM_CATEGORY.items():
        if d in dim_cov:
            categories[cat] = {"category": cat, "score": dim_scores.get(d),
                               "analysis_coverage": dim_cov[d], "pages_with_data": dim_pages.get(d, 0),
                               "score_status": _status(dim_cov[d], dim_pages.get(d, 0), representative),
                               "confidence": "High" if dim_cov[d] >= 0.6 else "Medium" if dim_cov[d] >= 0.3 else "Low"}
    if blend:
        c = round(sum(blend_cov) / len(blend_cov), 3)
        categories["AI Readiness"] = {"category": "AI Readiness", "score": round(sum(blend) / len(blend)),
                                      "analysis_coverage": c, "pages_with_data": len(docs),
                                      "score_status": _status(c, len(docs), representative),
                                      "confidence": "High" if c >= 0.6 else "Medium" if c >= 0.3 else "Low"}
    return {"pages_analyzed": len(docs), "eligible_pages": eligible, "representative": representative,
            "dim_coverage": dim_cov, "dim_scores": dim_scores,
            "recalculated_categories": categories, "analysis_version": ANALYSIS_VERSION, "generated_at": _now()}
