"""Step 3A.1 — Competitor COMPARISON-FIRST intelligence (deterministic + 1 AI synthesis).

Runs against PERSISTED evidence only (no recrawl). The primary website context comes
from the user's own persisted V2 pages/evidence; competitor context from stored
competitor evidence. Provider details never surface to customers.

Design hierarchy (comparison-first):
    COMPARE -> SHOW EVIDENCE -> EXPLAIN DIFFERENCE -> IDENTIFY STRENGTH/GAP -> RECOMMEND ACTION

The customer's core question is "how does my website compare with these websites?".
Recommendations are a downstream field, NEVER the headline.
"""
import hashlib
import re
from collections import Counter
from datetime import datetime, timezone
from urllib.parse import urlparse

from ..config import get_db
from . import ai as _ai
from .content_strategy import _opp_score, _priority_label  # reuse deterministic scoring
from .competitor import COL_RESEARCH, COL_COMP_PAGES, build_profile, _page_type, MEANINGFUL_MIN_WORDS
from .scoring import COL_SITE, COL_PAGES

COMPARE_VERSION = "cmp3a.2"

_STOP = {"the", "and", "for", "with", "your", "our", "you", "are", "from", "that", "this",
         "space", "spaces", "office", "offices", "india", "nukleus", "home", "page", "best",
         "top", "all", "new", "more", "get", "how", "what", "why", "where", "near"}


def _now():
    return datetime.now(timezone.utc).isoformat()


# ----------------------------------------------------------------------------
# Deterministic evidence normalisation (symmetric primary vs competitor)
# ----------------------------------------------------------------------------
def _schema_types(schema):
    out = []
    for s in (schema if isinstance(schema, list) else [schema]):
        if isinstance(s, str):
            out.append(s)
        elif isinstance(s, dict):
            t = s.get("@type") or s.get("type")
            if isinstance(t, list):
                out.extend(str(x) for x in t)
            elif t:
                out.append(str(t))
    return out


def _primary_pages_as_evidence(pages):
    """Convert persisted V2 PageKnowledge into the SAME evidence shape competitors use,
    so profiles / page-matching / synthesis compare apples-to-apples (ZERO AI)."""
    ev = []
    for p in pages:
        ident = p.get("page_identity") or {}
        url = ident.get("normalized_url") or ident.get("url")
        if not url:
            continue
        md = p.get("metadata") or {}
        h = p.get("headings") or {}
        heads = []
        for lvl in ("h1", "h2", "h3"):
            heads.extend([x for x in (h.get(lvl) or []) if x])
        mc = p.get("main_content") or {}
        wc = mc.get("word_count", 0)
        schema_types = _schema_types(p.get("schema") or [])
        path = urlparse(url).path
        ptype = _page_type(path, heads, schema_types)
        ev.append({
            "url": url,
            "title": md.get("title"),
            "meta_description": md.get("meta_description"),
            "h1": (h.get("h1") or [None])[0],
            "headings": heads[:12],
            "word_count": wc,
            "page_type": ptype,
            "schema_types": schema_types,
            "internal_link_count": len(p.get("internal_links") or []),
            "has_author": bool(p.get("authors")),
            "content_excerpt": (mc.get("text") or "")[:600],
            "content_hash": hashlib.md5((mc.get("text") or "").encode("utf-8", "ignore")).hexdigest(),
        })
    return [e for e in ev if e["word_count"] >= MEANINGFUL_MIN_WORDS]


def _profile_samples(pages, cap=40):
    by_type = {}
    for p in pages:
        by_type.setdefault(p.get("page_type"), []).append(p)
    samples = []
    for t, ps in by_type.items():
        for p in ps[:4]:
            samples.append({"url": p["url"], "page_type": t, "title": p.get("title"),
                            "h1": p.get("h1"), "headings": (p.get("headings") or [])[:6],
                            "schema_types": (p.get("schema_types") or [])[:6]})
    return samples[:cap]


# ----------------------------------------------------------------------------
# Deterministic website snapshot (factual counts + qualitative states, NO fake %)
# ----------------------------------------------------------------------------
def _crawl_completion(cov):
    """Configured crawl completion (budget-based), SEPARATE from comparison confidence."""
    if not cov:
        return {"state": "COMPLETE", "detail": "Primary site evidence from your Website Audit."}
    crawled = cov.get("meaningful_pages") or cov.get("pages_crawled") or 0
    budget = cov.get("crawl_budget") or crawled or 1
    if cov.get("reused"):
        return {"state": "COMPLETE", "detail": f"{crawled} analyzed pages (reused persisted evidence)."}
    pct = round(100 * min(crawled, budget) / max(1, budget))
    state = "COMPLETE" if crawled >= budget else "PARTIAL"
    return {"state": state, "budget": budget, "analyzed_pages": crawled,
            "detail": f"Reached configured budget of {budget} analyzed pages." if state == "COMPLETE"
                      else f"Analyzed {crawled} of a {budget}-page budget.", "budget_pct": pct}


def _snapshot(profiles):
    """Side-by-side factual snapshot table. Numbers are counts of ANALYZED pages only."""
    rows = []

    def cell(p, key):
        return p.get(key)

    rows.append({"metric": "Analyzed pages", "kind": "count",
                 "values": {p["domain"]: p["meaningful_pages"] for p in profiles},
                 "note": "Count of meaningful pages analyzed (not total site size)."})
    # page-type coverage (union of observed types)
    all_types = sorted({t for p in profiles for t in (p.get("page_type_mix") or {})})
    for t in all_types:
        if t in ("utility", "unknown", None):
            continue
        rows.append({"metric": f"{t.replace('_', ' ').title()} pages", "kind": "count",
                     "values": {p["domain"]: (p.get("page_type_mix") or {}).get(t, 0) for p in profiles}})
    # factual capability flags
    for label, key in (("Pricing / plans page", "has_pricing"),
                       ("Comparison (vs) page", "has_comparison"),
                       ("Case studies", "has_case_studies")):
        rows.append({"metric": label, "kind": "bool",
                     "values": {p["domain"]: bool(p.get(key)) for p in profiles},
                     "note": "Observed within analyzed pages." })
    rows.append({"metric": "Guides / blog articles", "kind": "count",
                 "values": {p["domain"]: p.get("has_guides", 0) for p in profiles}})
    # factual schema presence (NO ranking/AI implication)
    all_schema = sorted({s for p in profiles for s in (p.get("schema_types") or {})})
    for s in all_schema:
        rows.append({"metric": f"{s} schema", "kind": "count", "group": "schema",
                     "values": {p["domain"]: (p.get("schema_types") or {}).get(s, 0) for p in profiles},
                     "note": "Structured data observed. Presence is factual only; it does not imply rankings, AI citations or rich results."})
    return rows


# ----------------------------------------------------------------------------
# Deterministic conceptual page matching (foundation only)
# ----------------------------------------------------------------------------
def _tokens(page):
    # competitor headings were not persisted as text (only h1/title/excerpt available),
    # so include the content excerpt to keep topic tokens meaningful on both sides.
    heads = [h for h in (page.get("headings") or []) if len(h) > 3]
    text = " ".join([(page.get("title") or ""), (page.get("h1") or ""),
                     (page.get("content_excerpt") or "")[:400]] + heads)
    toks = set()
    for w in re.split(r"[^a-z0-9]+", text.lower()):
        if len(w) > 3 and w not in _STOP and w.isalpha():
            toks.add(w)
    return toks


def _covers(page, cap=12):
    """Top topic tokens a page appears to cover (deterministic, from title/h1/excerpt)."""
    from collections import Counter as _C
    heads = [h for h in (page.get("headings") or []) if len(h) > 3]
    text = " ".join([(page.get("title") or ""), (page.get("h1") or ""),
                     (page.get("content_excerpt") or "")[:400]] + heads)
    cnt = _C()
    for w in re.split(r"[^a-z0-9]+", text.lower()):
        if len(w) > 3 and w not in _STOP and w.isalpha():
            cnt[w] += 1
    return [w for w, _ in cnt.most_common(cap)]


def _hslice(page):
    # Only real heading text (competitor evidence stored dict-keys like 'h1'); filter those out.
    return [h for h in (page.get("headings") or []) if h and len(h) > 3 and h.lower() not in
            ("h1", "h2", "h3", "h4", "h5", "h6")][:16]


def _page_matches(primary_ev, comp_map, cap=14):
    """Match primary pages to the most conceptually similar competitor page,
    by page_type + token overlap. Deterministic, evidence-only. Stores structure/coverage
    on BOTH sides so the UI can compare what each page covers (headings for your page;
    h1 + topics-covered + excerpt for competitors, whose headings were not persisted)."""
    matches = []
    prim = [p for p in primary_ev if p.get("page_type") not in ("utility", "unknown", None)]
    prim.sort(key=lambda p: -len(_tokens(p)))
    for pp in prim[:80]:
        pt = _tokens(pp)
        if len(pt) < 2:
            continue
        row = {"concept": (pp.get("h1") or pp.get("title") or pp["url"]),
               "page_type": pp.get("page_type"),
               "my_site": {"url": pp["url"], "title": pp.get("title"), "h1": pp.get("h1"),
                           "word_count": pp.get("word_count"), "headings": _hslice(pp),
                           "covers": _covers(pp)},
               "competitors": []}
        strong = False
        for dom, pages in comp_map.items():
            best, best_score = None, 0.0
            for cp in pages:
                if cp.get("page_type") != pp.get("page_type"):
                    continue
                ct = _tokens(cp)
                if not ct:
                    continue
                overlap = len(pt & ct) / max(1, len(pt | ct))
                if overlap > best_score:
                    best, best_score = cp, overlap
            if best and best_score >= 0.12:
                strong = True
                bt = _tokens(best)
                row["competitors"].append({"domain": dom, "url": best["url"], "title": best.get("title"),
                                           "h1": best.get("h1"), "similarity": round(best_score, 2),
                                           "word_count": best.get("word_count"),
                                           "excerpt": (best.get("content_excerpt") or "")[:240],
                                           "covers": _covers(best),
                                           "shared_topics": sorted(pt & bt)[:10],
                                           "unique_to_competitor": sorted(bt - pt)[:10],
                                           "unique_to_you": sorted(pt - bt)[:10]})
            else:
                row["competitors"].append({"domain": dom, "url": None, "title": None,
                                           "match": "NO_COMPARABLE_PAGE_OBSERVED"})
        if strong:
            matches.append(row)
        if len(matches) >= cap:
            break
    return matches


# ----------------------------------------------------------------------------
# AI synthesis contract (comparison-first)
# ----------------------------------------------------------------------------
_STATE = {"type": "string", "enum": ["STRONG", "PRESENT", "PARTIAL", "NOT_OBSERVED",
                                     "INSUFFICIENT_EVIDENCE", "DIFFERENT", "NOT_APPLICABLE"]}
_VERDICT = {"type": "string", "enum": ["PRIMARY_STRONGER", "COMPETITOR_STRONGER",
                                       "COMPARABLE", "MIXED", "INSUFFICIENT_EVIDENCE"]}
_BAND = {"type": "string", "enum": ["High", "Medium", "Low"]}
_REL = {"type": "string", "enum": ["HIGHLY_RELEVANT", "RELEVANT", "ADJACENT", "LOW_RELEVANCE"]}
_CATEGORY = {"type": "string", "enum": ["SERVICE_PRODUCT", "TOPIC_COVERAGE", "CONTENT_ARCHITECTURE",
                                        "SEARCH_JOURNEY", "AEO", "GEO", "SCHEMA",
                                        "COMPETITIVE_STRENGTH", "CONTENT_GAP"]}

_SITE_STATE = {"type": "object", "additionalProperties": False,
               "required": ["state", "summary", "evidence"],
               "properties": {"state": _STATE, "summary": {"type": "string"},
                              "evidence": {"type": "array", "items": {"type": "string"}}}}

_COMP_STATE = {"type": "object", "additionalProperties": False,
               "required": ["domain", "state", "summary", "evidence"],
               "properties": {"domain": {"type": "string"}, "state": _STATE,
                              "summary": {"type": "string"},
                              "evidence": {"type": "array", "items": {"type": "string"}}}}

SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["overview", "comparison_dimensions", "opportunities", "geo_state", "schema_comparison_note"],
    "properties": {
        "overview": {"type": "object", "additionalProperties": False,
            "required": ["position_summary", "key_findings", "strengths", "top_gaps", "comparison_confidence"],
            "properties": {
                "position_summary": {"type": "string"},
                "key_findings": {"type": "array", "items": {"type": "string"}},
                "strengths": {"type": "array", "items": {"type": "string"}},
                "top_gaps": {"type": "array", "items": {"type": "string"}},
                "comparison_confidence": {"type": "string", "enum": ["High", "Moderate", "Low"]}}},
        "comparison_dimensions": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["dimension", "category", "normalized_concept", "my_site", "competitors",
                         "verdict_state", "verdict", "why", "relevance", "confidence",
                         "differentiation", "recommended_action"],
            "properties": {
                "dimension": {"type": "string"},
                "category": _CATEGORY,
                "normalized_concept": {"type": "string"},
                "my_site": _SITE_STATE,
                "competitors": {"type": "array", "items": _COMP_STATE},
                "verdict_state": _VERDICT,
                "verdict": {"type": "string"},
                "why": {"type": "string"},
                "relevance": _REL,
                "confidence": _BAND,
                "differentiation": {"type": "string", "enum": ["CATCH_UP", "DIFFERENTIATION", "NOT_APPLICABLE"]},
                "recommended_action": {"type": "string"}}}},
        "opportunities": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["title", "category", "target", "action", "differentiation", "competitor_consensus",
                         "evidence", "first_step", "expected_impact", "business_relevance", "coverage_gap",
                         "journey_importance", "aeo_strength", "geo_strength", "effort", "confidence",
                         "is_blocking", "strategic_role"],
            "properties": {
                "title": {"type": "string"}, "category": _CATEGORY, "target": {"type": "string"},
                "action": {"type": "string", "enum": ["CREATE", "IMPROVE", "EXPAND", "DIFFERENTIATE", "REVIEW"]},
                "differentiation": {"type": "string", "enum": ["CATCH_UP", "DIFFERENTIATION"]},
                "competitor_consensus": {"type": "string"}, "evidence": {"type": "string"},
                "first_step": {"type": "string"}, "expected_impact": {"type": "string"},
                "business_relevance": _BAND, "coverage_gap": _BAND, "journey_importance": _BAND,
                "aeo_strength": _BAND, "geo_strength": _BAND, "effort": _BAND, "confidence": _BAND,
                "is_blocking": {"type": "boolean"},
                "strategic_role": {"type": "string", "enum": ["primary_conversion_destination", "core_structure",
                                                              "severe_duplication", "dependency_for_many", "standard"]}}}},
        "geo_state": {"type": "string", "enum": ["MATERIAL_COMPETITIVE_GAP", "PRIMARY_SITE_ADVANTAGE",
                                                 "COMPARABLE", "INSUFFICIENT_EVIDENCE", "NO_MATERIAL_DIFFERENCE"]},
        "schema_comparison_note": {"type": "string"},
    },
}

_SYSTEM = (
    "You are OmniSearchIQ Competitor Intelligence. You compare a PRIMARY website against user-supplied "
    "COMPETITOR websites using ONLY the crawled public evidence provided. Your output is COMPARISON-FIRST: "
    "for every dimension you must state WHAT THE PRIMARY SITE HAS, WHAT EACH COMPETITOR HAS, HOW THEY DIFFER, "
    "WHO IS STRONGER/WEAKER/COMPARABLE/DIFFERENT, WHY, the supporting EVIDENCE, and your CONFIDENCE. A recommended "
    "action is a SMALL downstream field, only when action is genuinely warranted (else empty string). "
    "\n\nHARD RULES:\n"
    "- NEVER fabricate traffic, rankings, search volume, keyword difficulty, backlinks, domain authority, market "
    "share, rich-result eligibility or AI-citation data. You have none.\n"
    "- Schema is FACTUAL only. Never claim LocalBusiness -> Local Pack, FAQPage -> rankings, or schema -> AI "
    "visibility / rich results. Only state which structured-data types were observed.\n"
    "- GEO = Generative Engine Optimization (NEVER geographic / never about cities or locations). Judge GEO ONLY "
    "from observable evidence of AI-answer readiness: entity clarity, entity relationships, fact/claim structure, "
    "first-party evidence, expertise, case studies, original data/research, definitions, extractable explanations, "
    "sourceworthiness. The GEO dimension MUST be titled around 'Generative Engine Optimization' and MUST NOT be "
    "about geographic/city coverage. Geographic/city coverage belongs under SERVICE_PRODUCT or TOPIC_COVERAGE, "
    "never GEO. Never say a competitor is 'better optimized for AI' without such evidence.\n"
    "- COVERAGE-AWARE: crawls are page-capped. NEVER convert limited-crawl absence into confirmed site-wide "
    "absence. Use 'NOT_OBSERVED' with language like 'No meaningful evidence of X within the analyzed pages' "
    "(never 'competitor does not have X'). If a competitor was lightly analyzed for a dimension use "
    "'INSUFFICIENT_EVIDENCE', not 'WEAKER'.\n"
    "- Page counts are NOT authority. More pages != better. Judge on quality/coverage of relevant intent.\n"
    "- Business relevance filter: a competitor covering unrelated topics is NOT a gap.\n"
    "- Every conclusion must trace to the provided evidence (cite page URLs/titles in evidence arrays). No generic "
    "advice like 'write more blogs' or 'add schema'.\n"
    "- Produce comparison_dimensions across ALL relevant categories: SERVICE_PRODUCT, TOPIC_COVERAGE, "
    "CONTENT_ARCHITECTURE, SEARCH_JOURNEY, AEO, GEO, SCHEMA, COMPETITIVE_STRENGTH (where the primary site leads), "
    "and CONTENT_GAP. Include at least one COMPETITIVE_STRENGTH where the primary genuinely leads.\n"
    "- BE COMPREHENSIVE AND SPECIFIC, NOT BASIC. Aim for 16-20 comparison_dimensions total and produce MULTIPLE "
    "distinct dimensions per category wherever the evidence supports it (e.g. several concrete SERVICE_PRODUCT "
    "dimensions for different offerings, several TOPIC_COVERAGE dimensions for distinct topic areas, several "
    "CONTENT_GAP dimensions). Each dimension must be about a SPECIFIC, named thing observed in the evidence "
    "(a specific service, page type, topic cluster, question set, entity, content format, journey stage), never a "
    "vague catch-all. Do NOT collapse everything into one generic dimension per category. Keep each summary and "
    "evidence entry tight (one or two sentences). Surface the non-obvious differences a strategist would miss.\n"
    "- Produce 10-14 opportunities. For each, give a concrete `first_step` (the very first concrete action a writer "
    "or SEO can take, specific to the evidence, e.g. 'Draft a /pricing page listing the 3 membership tiers already "
    "referenced on the homepage') and an `expected_impact` (what it improves, honestly, no ranking guarantees). "
    "Prefer genuinely actionable, evidence-specific opportunities; avoid basic filler like 'write more blogs'.\n"
    "- Mark low-effort, high-value work honestly via the effort/relevance bands so OmniSearchIQ can flag quick "
    "wins. Set effort=Low ONLY when the change is genuinely small (a section, a page, a schema block), not a "
    "large content program.\n"
    "- For opportunities set qualitative bands + is_blocking + strategic_role honestly (CRITICAL must be rare; "
    "OmniSearchIQ computes the numeric score). Return ONLY JSON matching the schema. Use plain punctuation, never "
    "em dashes."
)


# ----------------------------------------------------------------------------
# Deterministic scoring of downstream opportunities
# ----------------------------------------------------------------------------
def _score_opportunities(comp):
    order = {"CRITICAL": 3, "HIGH": 2, "MEDIUM": 1, "LOW": 0}
    for o in comp.get("opportunities", []):
        s, breakdown = _opp_score(o)
        o["opportunity_score"] = s
        o["score_components"] = breakdown
        o["priority"] = _priority_label(o, s)
        # Quick win = genuinely small effort + meaningful value (deterministic, explainable).
        o["quick_win"] = (o.get("effort") == "Low"
                          and o.get("business_relevance") in ("High", "Medium")
                          and s >= 45 and not o.get("is_blocking"))
    comp.get("opportunities", []).sort(
        key=lambda o: (-order[o["priority"]], -int(o.get("quick_win", False)), -o.get("opportunity_score", 0)))
    return comp


# ----------------------------------------------------------------------------
# Customer-facing text sanitisation (no raw escapes, no em dashes, clean spacing)
# ----------------------------------------------------------------------------
def _sanitize_str(s):
    if not isinstance(s, str):
        return s
    if "\\u" in s:
        try:
            s = s.encode("utf-8").decode("unicode_escape")
        except Exception:
            pass
    s = (s.replace("\u2013", "-").replace("\u2192", "->")
          .replace("\u00b7", "-").replace("\u2026", "...")
          .replace("\u2010", "-").replace("\u2011", "-")   # (non-breaking) hyphens
          .replace("\u2018", "'").replace("\u2019", "'")
          .replace("\u201c", '"').replace("\u201d", '"')
          .replace("\u00a0", " "))                          # non-breaking space
    # em dash -> comma clause; collapse any surrounding whitespace to a single ", "
    s = re.sub(r"\s*\u2014\s*", ", ", s)
    s = re.sub(r"\s+([,.;:!?])", r"\1", s)    # no space before punctuation
    s = re.sub(r",\s*,+", ", ", s)            # collapse duplicate commas
    s = re.sub(r"[ \t]{2,}", " ", s)          # collapse runs of spaces/tabs
    return s.strip().strip(",").strip()


def _sanitize_text(obj):
    if isinstance(obj, dict):
        return {k: _sanitize_text(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_sanitize_text(v) for v in obj]
    return _sanitize_str(obj)


# ----------------------------------------------------------------------------
# Orchestration
# ----------------------------------------------------------------------------
async def analyze(research_doc):
    db = get_db()
    audit_id = research_doc["audit_id"]
    primary_domain = research_doc.get("website_domain") or ""

    # --- Deterministic evidence (symmetric primary vs competitor) ---
    primary_pages = await db[COL_PAGES].find({"audit_id": audit_id}).to_list(2000)
    primary_ev = _primary_pages_as_evidence(primary_pages)
    primary_profile = build_profile(primary_domain, primary_ev)

    site = await db[COL_SITE].find_one({"audit_id": audit_id}) or {}
    si = site.get("site_intelligence") or {}
    primary_profile["is_primary"] = True
    primary_profile["clusters"] = [c.get("name") for c in si.get("clusters", [])][:12]
    primary_profile["site_strengths"] = si.get("site_strengths", [])[:6]

    comp_map, comp_profiles = {}, []
    coverage = research_doc.get("coverage", {})
    for dom in research_doc.get("competitors", []):
        pages = await db[COL_COMP_PAGES].find({"research_id": research_doc["id"], "domain": dom}).to_list(300)
        comp_map[dom] = pages
        prof = next((p for p in research_doc.get("competitor_profiles", []) if p["domain"] == dom), None)
        comp_profiles.append(prof or build_profile(dom, pages))

    all_profiles = [primary_profile] + comp_profiles

    # --- Deterministic derived structures (ZERO AI) ---
    snapshot = _snapshot(all_profiles)
    page_matches = _page_matches(primary_ev, comp_map)
    crawl_completion = {primary_domain: _crawl_completion(None)}
    for dom in research_doc.get("competitors", []):
        crawl_completion[dom] = _crawl_completion(coverage.get(dom))

    # --- Compact evidence projection for the single synthesis call ---
    def proj(profile, ev):
        return {"domain": profile["domain"], "meaningful_pages": profile["meaningful_pages"],
                "page_type_mix": profile.get("page_type_mix"), "schema_types": profile.get("schema_types"),
                "primary_themes": profile.get("primary_themes", [])[:15],
                "has_pricing": profile.get("has_pricing"), "has_comparison": profile.get("has_comparison"),
                "has_case_studies": profile.get("has_case_studies"), "has_guides": profile.get("has_guides"),
                "coverage_confidence": profile.get("coverage_confidence"),
                "sample_pages": _profile_samples(ev)}

    primary_payload = {**proj(primary_profile, primary_ev),
                       "clusters": primary_profile["clusters"],
                       "topic_gaps": si.get("topic_gaps", [])[:6],
                       "site_strengths": primary_profile["site_strengths"]}
    comp_payload = [proj(prof, comp_map[prof["domain"]]) for prof in comp_profiles]

    user = (
        f"PRIMARY WEBSITE ({primary_domain}) analyzed evidence:\n{primary_payload}\n\n"
        f"COMPETITORS ({len(comp_payload)} analyzed) evidence:\n{comp_payload}\n\n"
        "Produce a COMPREHENSIVE, COMPARISON-FIRST analysis. Be thorough, not basic: mine the evidence for every "
        "meaningful difference a strategist would want. For EACH dimension give my_site + every competitor's state, "
        "summary and evidence (cite specific page titles/URLs), then verdict_state + verdict + why + confidence + "
        "relevance + differentiation, and only a recommended_action when action is genuinely warranted. "
        "Produce 16-20 comparison_dimensions with MULTIPLE distinct, specific dimensions per category where evidence "
        "supports it (distinct services/offerings under SERVICE_PRODUCT; distinct topic areas under TOPIC_COVERAGE; "
        "distinct gaps under CONTENT_GAP; specific journey stages, question sets, entities, content formats, and "
        "schema types). Include at least one COMPETITIVE_STRENGTH where the primary genuinely leads. "
        "Use NOT_OBSERVED / INSUFFICIENT_EVIDENCE coverage-aware language (analyzed pages only, never site-wide "
        "absence). Then list 10-14 downstream opportunities, each with a concrete first_step and honest "
        "expected_impact, plus qualitative bands + is_blocking + strategic_role (set effort=Low only for genuinely "
        "small changes so quick wins are honest). Keep every summary/evidence entry tight (one or two sentences). "
        f"State competitor consensus as 'N of {len(comp_payload)}'."
    )

    result = await _ai.chat_json(_SYSTEM, user, SCHEMA, schema_name="competitor_comparison", max_tokens=20000)
    meta = result.pop("_meta", {})
    result = _score_opportunities(result)

    # Attach deterministic structures (kept out of AI to save tokens + stay factual)
    result["profiles"] = _sanitize_text(all_profiles)
    result["snapshot"] = snapshot
    result["page_matches"] = _sanitize_text(page_matches)
    result["crawl_completion"] = crawl_completion
    comparison = _sanitize_text(result)
    comparison["compare_version"] = COMPARE_VERSION

    await db[COL_RESEARCH].update_one({"id": research_doc["id"]},
        {"$set": {"comparison": comparison, "status": "ANALYSIS_COMPLETE", "compare_version": COMPARE_VERSION,
                  "_ai_meta": meta, "analyzed_at": _now(), "updated_at": _now()}})
    return comparison, meta
