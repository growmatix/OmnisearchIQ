"""Website Audit V2.1 — Phase 2B canonical scoring layer. ZERO AI calls.

Consumes Phase 2A checkpoint results (osq_v2_checkpoints) + stored page facts and
produces ONE canonical, versioned, explainable Search Presence score record.

Design guarantees:
- Contribution model: only PRIMARY_SCORING checkpoints move the score; supporting
  signals influence confidence/explanation (no double penalty).
- Root-cause dedup: a small demotion set prevents the same root issue penalising
  multiple categories.
- Scope normalisation: page-scoped issues are normalised by affected fraction
  (never linear-by-50); template/site issues are already single aggregate checks.
- Qualitative -> deterministic value mapping; LIMITED_CONTEXT / ANALYSIS_PENDING
  never count as pass; EXTERNAL_DATA_REQUIRED / NOT_APPLICABLE excluded.
- Foundational/Quality/Advanced layers + ceilings so foundational-only sites cannot
  reach Exceptional.
- Coverage (site/check/contextual) + confidence are persisted SEPARATELY and never
  multiplied into the score.
"""
import re
from collections import defaultdict
from datetime import datetime, timezone

from ..config import get_db
from . import scoring as _legacy  # reuse prioritize(), _importance(), _UTILITY

SCORING_VERSION = "2.1"
WEIGHT_CONFIG_VERSION = "2.1"
BAND_MAPPING_VERSION = "2.1"
COL_SCORES = "osq_v2_scores"
COL_SITE = "osq_v2_site"
COL_PAGES = "osq_v2_pages"
COL_CHECKPOINTS = "osq_v2_checkpoints"

# 12 canonical scored dimensions (UI-compatible names). Crawlability/Indexation fold
# into Technical SEO for now (Phase 3 may split visually via subcategory_scores).
CANONICAL_WEIGHTS = {
    "Technical SEO": 17, "On-Page SEO": 11, "Content": 15, "Internal Linking": 9,
    "Topical Authority": 9, "AEO": 8, "GEO": 6, "AI Readiness": 4, "Semantic SEO": 6,
    "Entity Clarity": 5, "Structured Data": 4, "Trust & Expertise": 6,
}
assert sum(CANONICAL_WEIGHTS.values()) == 100

# verdict -> value (0..1). PASS/qualitative direct; WARNING/FAIL scope-normalised below.
_VMAP = {"PASS": 1.0, "EXCELLENT": 1.0, "STRONG": 0.88, "ADEQUATE": 0.70,
         "WEAK": 0.45, "POOR": 0.20, "FAIL": 0.0}
_SEV = {"WARNING": 0.5, "FAIL": 1.0}
_EXCLUDE = {"LIMITED_CONTEXT", "ANALYSIS_PENDING", "NOT_APPLICABLE", "EXTERNAL_DATA_REQUIRED"}

# root-cause dedup: these are scored elsewhere as PRIMARY, kept here as SUPPORTING only.
_DEMOTED = {
    "CRAWL.ORPHAN_IMPORTANT",          # primary in Internal Linking
    "CONTENT.TEMPLATE_DEPENDENCE",     # structural duplication signal, not content quality
    "DIFF.NEAR_DUPLICATE",             # structural signal; must not stand in for Content quality
    "INDEX.SITEMAP_CANON_CONFLICT",    # preferred-URL root -> URLSIG.CONSISTENCY
    "URLSIG.SITEMAP_INTERNAL", "URLSIG.SCHEMA_URL",
}
_EXTERNAL = {"OFFPAGE.EXTERNAL_METRICS"}
_OPPORTUNITY_ONLY = {"LLMS.READINESS"}


def _now():
    return datetime.now(timezone.utc).isoformat()


def _canonical_category(reg_cat, subcat, cid):
    """Map a registry category/subcategory to one of the 12 canonical scored dimensions."""
    if reg_cat == "Technical & Indexing":
        return "Technical SEO"
    if reg_cat == "GEO & AI Readiness":
        return "AI Readiness" if subcat == "AI Readiness" else "GEO"
    if reg_cat in CANONICAL_WEIGHTS:
        return reg_cat
    if reg_cat == "Content":
        return "Content"
    return None  # Authority & Journey / Advanced / Local / International -> supporting


def _layer(cid, reg_cat, etype):
    if cid.startswith("ADV.") or reg_cat in ("Advanced Opportunities", "Authority & Journey"):
        return "ADVANCED"
    if etype == "CONTEXTUAL":
        return "QUALITY"
    return "FOUNDATIONAL"


def _classify(cid, reg_cat, verdict, local_applicable, intl_applicable):
    if cid in _EXTERNAL or verdict == "EXTERNAL_DATA_REQUIRED":
        return "EXTERNAL_DATA_REQUIRED"
    if cid in _OPPORTUNITY_ONLY or verdict == "OPPORTUNITY":
        return "OPPORTUNITY_ONLY"
    if reg_cat == "Local SEO":
        return "SUPPORTING_SIGNAL" if local_applicable else "NOT_APPLICABLE"
    if reg_cat == "International SEO":
        return "SUPPORTING_SIGNAL" if intl_applicable else "NOT_APPLICABLE"
    if reg_cat in ("Advanced Opportunities", "Authority & Journey"):
        return "SUPPORTING_SIGNAL"
    if cid in _DEMOTED:
        return "SUPPORTING_SIGNAL"
    if verdict in _EXCLUDE:
        return "INFORMATIONAL"
    if verdict in _VMAP or verdict in _SEV:
        return "PRIMARY_SCORING"
    return "INFORMATIONAL"


def _value(r, total_meaningful):
    """Verdict -> 0..1 value, scope-normalised for deterministic page-scoped issues."""
    v = r.get("verdict")
    scope = r.get("scope")
    if v in ("PASS",) or v in ("EXCELLENT", "STRONG", "ADEQUATE", "WEAK", "POOR"):
        return _VMAP[v]
    if v in _SEV:
        if scope == "page":
            frac = min(1.0, (r.get("affected_count") or 0) / max(1, total_meaningful))
            return max(0.0, 1.0 - _SEV[v] * frac)
        # template / site: single aggregate penalty (already collapsed)
        return _VMAP.get(v, 0.5) if v == "FAIL" else 0.5
    return None


def _band(s):
    if s is None:
        return "Not Available"
    return ("Exceptional" if s >= 90 else "Strong" if s >= 80 else "Good" if s >= 70
            else "Needs Improvement" if s >= 60 else "Weak" if s >= 40 else "Critical")


def _detect_applicability(pages):
    local = intl = False
    for p in pages:
        loc = p.get("location_signals") or {}
        if loc.get("page_target_location") or loc.get("business_address"):
            local = True
        if any(s.get("type") == "LocalBusiness" for s in (p.get("schema") or [])):
            local = True
        if (p.get("metadata") or {}).get("hreflang"):
            intl = True
    return local, intl


def compute(results, pages, site):
    meaningful = [p for p in pages
                  if not _legacy._UTILITY.search(p["page_identity"]["normalized_url"])
                  and (p.get("main_content") or {}).get("word_count", 0) >= 60]
    total = len(meaningful) or len(pages)
    local_ok, intl_ok = _detect_applicability(pages)

    cat_num, cat_den = defaultdict(float), defaultdict(float)
    cat_items = defaultdict(list)                 # category -> [(cid,name,value,weight,verdict,r)]
    layer_vals = defaultdict(list)
    subcat_num, subcat_den = defaultdict(float), defaultdict(float)
    contributions, primary_pen, supporting, non_scoring, external = [], [], [], [], []
    check_scored = check_applicable = 0

    for r in results:
        cid = r["checkpoint_id"]
        reg_cat = r.get("category")
        subcat = r.get("subcategory")
        etype = r.get("evaluation_type")
        verdict = r.get("verdict")
        weight = float(r.get("impact_weight") or _CK_WEIGHT.get(cid, 3) or 3)
        klass = _classify(cid, reg_cat, verdict, local_ok, intl_ok)
        cat = _canonical_category(reg_cat, subcat, cid)
        layer = _layer(cid, reg_cat, etype)

        if klass == "EXTERNAL_DATA_REQUIRED":
            external.append({"checkpoint_id": cid, "name": r.get("name")})
            continue
        if klass == "NOT_APPLICABLE":
            non_scoring.append({"checkpoint_id": cid, "verdict": "NOT_APPLICABLE", "class": klass})
            continue
        if klass == "OPPORTUNITY_ONLY":
            non_scoring.append({"checkpoint_id": cid, "name": r.get("name"), "class": klass,
                                "verdict": verdict})
            continue
        if klass == "INFORMATIONAL":
            non_scoring.append({"checkpoint_id": cid, "verdict": verdict, "class": klass})
            continue
        if klass == "SUPPORTING_SIGNAL":
            supporting.append({"checkpoint_id": cid, "name": r.get("name"), "verdict": verdict,
                               "category": cat or reg_cat, "affected_count": r.get("affected_count", 0)})
            continue

        # PRIMARY_SCORING
        if not cat or cat not in CANONICAL_WEIGHTS:
            supporting.append({"checkpoint_id": cid, "name": r.get("name"), "verdict": verdict})
            continue
        val = _value(r, total)
        if val is None:
            non_scoring.append({"checkpoint_id": cid, "verdict": verdict, "class": "INFORMATIONAL"})
            continue
        check_applicable += 1
        check_scored += 1
        cat_num[cat] += val * weight
        cat_den[cat] += weight
        subcat_key = f"{cat} / {subcat}" if subcat else cat
        subcat_num[subcat_key] += val * weight
        subcat_den[subcat_key] += weight
        layer_vals[layer].append(val)
        cat_items[cat].append((cid, r.get("name"), val, weight, verdict, r))
        contributions.append({"checkpoint_id": cid, "category": cat, "layer": layer,
                              "verdict": verdict, "value": round(val, 3), "weight": weight,
                              "class": "PRIMARY_SCORING"})
        if val < 0.7:
            primary_pen.append({"checkpoint_id": cid, "name": r.get("name"), "category": cat,
                                "verdict": verdict, "value": round(val, 3),
                                "affected_count": r.get("affected_count", 0),
                                "recommended_action": r.get("recommended_action", ""),
                                "impact": round(weight * (1 - val), 3)})

    # ---- per-category scores + explanations ----
    categories = []
    tot_earned = tot_weight = 0.0
    for cat, weight in CANONICAL_WEIGHTS.items():
        if cat_den[cat] <= 0:
            categories.append({"category": cat, "weight": weight, "score": None,
                               "score_status": "INSUFFICIENT_EVIDENCE",
                               "analysis_coverage": 0, "confidence": "Insufficient Evidence",
                               "why_this_score": "Not enough stored evidence to score this dimension yet.",
                               "strengths": [], "holding_back": [], "top_priority": None,
                               "contribution_to_overall": 0})
            continue
        val = cat_num[cat] / cat_den[cat]
        sc = round(100 * val)
        tot_earned += val * weight
        tot_weight += weight
        items = cat_items[cat]
        strong = sorted([i for i in items if i[2] >= 0.85], key=lambda i: -i[3])[:3]
        # explanation enrichment (does NOT change the score): every sub-90 category must
        # surface at least one reason if any non-perfect signal exists.
        weak_pool = [i for i in items if i[2] < 0.85]
        if not weak_pool and sc < 90:
            weak_pool = [i for i in items if i[2] < 1.0]
        weak = sorted(weak_pool, key=lambda i: (i[3] * (1 - i[2])), reverse=True)[:3]
        categories.append({
            "category": cat, "weight": weight, "score": sc, "internal_score": sc,
            "score_status": "ESTABLISHED", "analysis_coverage": 1.0,
            "confidence": "High", "checks_scored": len(items),
            "contribution_to_overall": round(val * weight, 3),
            "strengths": [i[1] for i in strong],
            "holding_back": [{"name": i[1], "verdict": i[4]} for i in weak],
            "top_priority": (weak[0][5].get("recommended_action") if weak else None),
            "why_this_score": _why_category(cat, sc, strong, weak),
        })
    raw_overall = round(100 * tot_earned / tot_weight) if tot_weight else None

    # ---- layers + ceilings ----
    def _avg(xs):
        return sum(xs) / len(xs) if xs else None
    found_agg = _avg(layer_vals.get("FOUNDATIONAL"))
    qual_agg = _avg(layer_vals.get("QUALITY"))
    adv_agg = _avg(layer_vals.get("ADVANCED"))
    ceilings_applied = []
    overall = raw_overall
    if overall is not None:
        if qual_agg is not None:
            cap = round(52 + 46 * qual_agg)
            if overall > cap:
                overall = cap
                ceilings_applied.append(f"quality_layer(cap {cap})")
        else:
            if overall > 79:
                overall = 79
                ceilings_applied.append("quality_unmeasured(cap 79)")
        if found_agg is not None and found_agg < 0.6:
            cap = round(40 + 50 * found_agg)
            if overall > cap:
                overall = cap
                ceilings_applied.append(f"foundational_failures(cap {cap})")

    # ---- coverage + confidence (never multiplied into score) ----
    site_coverage = round(len(pages) / max(1, len(pages)), 3)  # all crawled pages evaluated
    check_coverage = round(check_scored / max(1, check_applicable), 3) if check_applicable else 0
    ai_pages = sum(1 for p in pages if (p.get("ai_analysis") or {}))
    contextual_depth = ("Priority pages + representative templates" if ai_pages >= 8
                        else f"{ai_pages} priority page(s)" if ai_pages else "Deterministic only")
    if qual_agg is not None and check_coverage >= 0.75 and ai_pages >= 8:
        confidence = "High"
    elif qual_agg is not None and check_coverage >= 0.5:
        confidence = "Moderate"
    else:
        confidence = "Low"

    why = _why_overall(categories, primary_pen)
    cat_intel = _build_category_intelligence(results, categories, total, local_ok, intl_ok)
    for c in categories:
        c["intelligence"] = cat_intel.get(c["category"])
    return {
        "scoring_version": SCORING_VERSION,
        "search_presence_score": overall, "search_presence_band": _band(overall),
        # backward-compat keys read by existing modules:
        "score_status": "ESTABLISHED" if overall is not None else "INSUFFICIENT_EVIDENCE",
        "score_label": _band(overall), "analysis_coverage": check_coverage,
        "confidence": confidence, "proprietary": True,
        # new canonical fields:
        "analysis_confidence": confidence, "site_coverage": site_coverage,
        "check_coverage": check_coverage, "contextual_depth": contextual_depth,
        "raw_overall_before_ceilings": raw_overall, "ceilings_applied": ceilings_applied,
        "layer_aggregates": {"foundational": _r(found_agg), "quality": _r(qual_agg),
                             "advanced": _r(adv_agg)},
        "categories": categories, "category_scores": {c["category"]: c["score"] for c in categories},
        "category_intelligence": cat_intel,
        "subcategory_scores": {k: round(100 * subcat_num[k] / subcat_den[k])
                               for k in subcat_den if subcat_den[k] > 0},
        "checkpoint_contributions": contributions,
        "primary_penalties": sorted(primary_pen, key=lambda x: -x["impact"])[:20],
        "supporting_signals": supporting[:40],
        "non_scoring_findings": non_scoring[:60],
        "external_data_required": external,
        "score_explanation": why["explanation"], "why_this_score": why,
        "applicability": {"local": local_ok, "international": intl_ok},
        "meaningful_pages": total, "total_pages": len(pages),
        "reconciliation": {"sum_earned": round(tot_earned, 3), "sum_weights": round(tot_weight, 3),
                           "formula": "round(100*sum(category_value*weight)/sum(weights)), then layer ceilings"},
        "weights": CANONICAL_WEIGHTS,
    }


def _r(x):
    return round(x, 3) if x is not None else None


_FND_HINTS = ("QUESTION_DISCOVERY", "DIRECT_ANSWER", "DEFINITION", "QUESTION_HEADING",
              "STEP_FORMAT", "PRIMARY_TOPIC", "PAGE_PURPOSE", "HEADING", "ORG_CLARITY",
              "FACT_EXTRACT", "USEFULNESS", "TOPIC_CLARITY")
_ADV_ROUTE = (("AEO", "AEO"), ("GEO", "GEO"), ("ENTITY", "Entity Clarity"), ("AIR", "AI Readiness"),
              ("CONTENT", "Content"), ("TOPIC", "Topical Authority"), ("LINK", "Internal Linking"),
              ("SCHEMA", "Structured Data"), ("TRUST", "Trust & Expertise"))
_SEV_OF = {"FAIL": "high", "POOR": "high", "WEAK": "medium", "WARNING": "medium", "ADEQUATE": "low"}
_PASS_V = {"PASS", "EXCELLENT", "STRONG"}
_SKIP_V = {"NOT_APPLICABLE", "EXTERNAL_DATA_REQUIRED", "ANALYSIS_PENDING", "LIMITED_CONTEXT"}
_EFFECT = {
    "AEO": "Improves answer extractability for search and answer engines.",
    "GEO": "Improves factual clarity for generative engines.",
    "AI Readiness": "Improves machine-readable context.",
    "Entity Clarity": "Strengthens entity understanding.",
    "Content": "Strengthens content usefulness and depth.",
    "Topical Authority": "Strengthens topical relationships.",
    "Internal Linking": "Improves internal authority distribution.",
    "Technical SEO": "Strengthens crawl discovery and preferred-URL signals.",
    "On-Page SEO": "Clarifies page topic and intent signals.",
    "Semantic SEO": "Improves topical coherence and semantic breadth.",
    "Structured Data": "Improves machine understanding of the page.",
    "Trust & Expertise": "Strengthens trust and expertise signals.",
}


def _display_tier(cid, etype, reg_cat):
    if cid.startswith("ADV.") or reg_cat in ("Advanced Opportunities", "Authority & Journey"):
        return "advanced"
    if etype == "DETERMINISTIC":
        return "foundational"
    if any(h in cid for h in _FND_HINTS):
        return "foundational"
    return "quality"


def _route_advanced(cid):
    for key, cat in _ADV_ROUTE:
        if key in cid:
            return cat
    return None


def _build_category_intelligence(results, categories, total, local_ok, intl_ok):
    """Deterministic, tiered per-category explainability from persisted checkpoint results.

    ZERO AI. Guarantees every scored category has meaningful content (recommendations for
    all scores, maintain/monitor for high scores, no fabricated issues).
    """
    by_cat_score = {c["category"]: c for c in categories}
    buckets = defaultdict(lambda: {"foundational": [], "quality": [], "advanced": [], "passed": []})

    for r in results:
        cid = r["checkpoint_id"]
        reg_cat, subcat, etype = r.get("category"), r.get("subcategory"), r.get("evaluation_type")
        verdict = r.get("verdict")
        cat = _canonical_category(reg_cat, subcat, cid)
        if cat is None:
            cat = _route_advanced(cid)          # route ADV.* / journey to a home category
        if cat not in CANONICAL_WEIGHTS:
            continue
        if verdict in _SKIP_V:
            continue
        tier = _display_tier(cid, etype, reg_cat)
        item = {"title": r.get("name"), "status": r.get("verdict_label") or verdict,
                "verdict": verdict, "severity": _SEV_OF.get(verdict),
                "what": r.get("what_we_found") or "", "why": r.get("why_it_matters") or "",
                "action": r.get("recommended_action") or "",
                "effect": r.get("expected_search_effect") or _EFFECT.get(cat, ""),
                "affected_pages": r.get("affected_count") or 0}
        if verdict in _PASS_V:
            buckets[cat]["passed"].append(item)
        else:
            buckets[cat][tier].append(item)

    out = {}
    for cat in CANONICAL_WEIGHTS:
        b = buckets[cat]
        cinfo = by_cat_score.get(cat, {})
        score = cinfo.get("score")
        band = _band(score) if score is not None else "Analysis Pending"
        weak_items = b["foundational"] + b["quality"] + b["advanced"]

        recs = []
        for it in sorted(weak_items, key=lambda x: {"high": 0, "medium": 1, "low": 2}.get(x["severity"], 3)):
            if not it["action"]:
                continue
            v = it["verdict"]
            rtype = ("FIX" if v in ("FAIL", "POOR") else "IMPROVE" if v in ("WEAK", "WARNING")
                     else "ADVANCED" if it in b["advanced"] else "OPTIMIZE")
            prio = ("High" if rtype == "FIX" else "Medium" if rtype == "IMPROVE"
                    else "Optimization" if rtype == "ADVANCED" else "Low")
            recs.append({"type": rtype, "title": it["title"], "why": it["why"],
                         "action": it["action"], "expected_effect": it["effect"],
                         "priority": prio, "affected_pages": it["affected_pages"]})
        recs = recs[:6]

        monitoring = []
        if score is not None and score >= 90 and not any(r["type"] in ("FIX", "IMPROVE") for r in recs):
            for p in b["passed"][:2]:
                recs.append({"type": "MAINTAIN", "title": f"Maintain: {p['title']}",
                             "why": "This is currently a strength worth preserving.",
                             "action": f"Keep {p['title'].lower()} healthy as the site evolves.",
                             "expected_effect": _EFFECT.get(cat, ""), "priority": "Low", "affected_pages": 0})
        if b["passed"]:
            monitoring.append(f"Monitor {b['passed'][0]['title'].lower()} on future audits.")
        monitoring.append("Re-check this area after your next audit to confirm improvements hold.")
        if not recs:
            recs.append({"type": "MONITOR", "title": "Continue monitoring",
                         "why": "No material issues detected in stored analysis for this area.",
                         "action": "Keep this area healthy and re-verify on future audits.",
                         "expected_effect": _EFFECT.get(cat, ""), "priority": "Optimization",
                         "affected_pages": 0})

        needs = len([i for i in weak_items if i["severity"] in ("high", "medium")])
        opps = len([i for i in weak_items if i["severity"] == "low"]) + len(b["advanced"])
        summary = ("Critical deficiencies are limiting this area." if score is not None and score < 40
                   else "Major weaknesses are limiting search readiness." if score is not None and score < 60
                   else "A solid base with meaningful optimization opportunities." if score is not None and score < 80
                   else "Strong, with refinement and monitoring opportunities." if score is not None and score < 90
                   else "Excellent — focus on maintenance and monitoring." if score is not None
                   else "Deeper analysis is still expanding for this area.")

        out[cat] = {
            "category_name": cat, "score": score, "band": band, "summary": summary,
            "why_this_score": cinfo.get("why_this_score"),
            "counts": {"needs_attention": needs, "opportunities": opps, "passed": len(b["passed"])},
            "foundational_checks": b["foundational"][:8],
            "quality_checks": b["quality"][:8],
            "advanced_opportunities": b["advanced"][:8],
            "recommendations": recs,
            "passed_checks": [p["title"] for p in b["passed"]],
            "monitoring_points": monitoring[:3],
            "top_priority": cinfo.get("top_priority"),
        }
    return out



def _why_category(cat, sc, strong, weak):
    parts = []
    if strong:
        parts.append("Working well: " + ", ".join(i[1] for i in strong) + ".")
    if weak:
        parts.append("Main gaps: " + ", ".join(i[1] for i in weak) + ".")
    if not parts:
        parts.append(f"Performing at a {_band(sc).lower()} level with no material issues detected in stored analysis.")
    return " ".join(parts)


def _why_overall(categories, primary_pen):
    scored = [c for c in categories if c["score"] is not None]
    top = sorted(scored, key=lambda c: -c["score"])[:3]
    bottom = sorted(scored, key=lambda c: c["score"])[:3]
    prios = [{"action": p["recommended_action"] or p["name"], "category": p["category"]}
             for p in sorted(primary_pen, key=lambda x: -x["impact"])[:5] if p.get("recommended_action")][:4]
    return {
        "top_strengths": [f"{c['category']} ({c['score']})" for c in top],
        "top_constraints": [f"{c['category']} ({c['score']})" for c in bottom],
        "top_priorities": prios,
        "explanation": ("Strong in " + ", ".join(c["category"] for c in top[:2])
                        + "; held back by " + ", ".join(c["category"] for c in bottom[:2]) + "."
                        if scored else "Insufficient evidence to explain the score."),
    }


# checkpoint impact weights (extended registry carries impact_weight; foundation has its own)
def _load_ck_weights():
    from .checkpoints_registry import extended_registry
    w = {cid: v.get("impact_weight", 3) for cid, v in extended_registry().items()}
    from .foundation import REGISTRY as FREG
    for cid, v in FREG.items():
        w[cid] = v.get("impact_weight", 3)
    return w


_CK_WEIGHT = _load_ck_weights()


async def _get_or_run_results(db, audit_id):
    """Reuse persisted checkpoint results; else run the runner (0 AI). No recrawl."""
    doc = await db[COL_CHECKPOINTS].find_one({"audit_id": audit_id})
    if doc and doc.get("results"):
        return doc["results"]
    from . import checkpoints_runner as ck
    pages = await db[COL_PAGES].find({"audit_id": audit_id}).to_list(2000)
    site = await db[COL_SITE].find_one({"audit_id": audit_id})
    results, meta = await ck.run_checkpoints(pages, site, use_ai=False)
    await db[COL_CHECKPOINTS].update_one({"audit_id": audit_id},
                                         {"$set": {"audit_id": audit_id, "results": results,
                                                   "meta": meta, "runner_version": ck.RUNNER_VERSION,
                                                   "registry_version": ck.REGISTRY_VERSION,
                                                   "updated_at": _now()}}, upsert=True)
    return results


async def run_scoring(audit_id):
    """Canonical Phase 2B scoring. Persists a versioned record + mirrors current into site.scores."""
    db = get_db()
    audit = await db.osq_audits.find_one({"id": audit_id}) or {}
    pages = await db[COL_PAGES].find({"audit_id": audit_id}).to_list(2000)
    site = await db[COL_SITE].find_one({"audit_id": audit_id})
    results = await _get_or_run_results(db, audit_id)
    scores = compute(results, pages, site)
    # reuse legacy deterministic priorities/quick-wins for existing Overview (0 AI)
    site_intel = (site or {}).get("site_intelligence") or {}
    prio = _legacy.prioritize(pages, site_intel)

    record = {
        "website_id": audit.get("website_id"), "audit_id": audit_id,
        "owner_id": audit.get("owner_id"),
        "created_at": (site or {}).get("scores", {}).get("calculated_at") or _now(),
        "completed_at": _now(), "calculated_at": _now(),
        "weight_config_version": WEIGHT_CONFIG_VERSION, "band_mapping_version": BAND_MAPPING_VERSION,
        **scores, **prio,
    }
    # 1) versioned canonical store (never overwrite a different version silently)
    await db[COL_SCORES].update_one(
        {"audit_id": audit_id, "scoring_version": SCORING_VERSION},
        {"$set": record}, upsert=True)
    # 2) mirror current canonical score into site.scores (single field every module reads)
    await db[COL_SITE].update_one({"audit_id": audit_id},
                                  {"$set": {"scores": record, "scores_updated_at": _now()}}, upsert=True)
    return record


async def get_canonical_for_website(db, website_id, owner_id=None):
    """Shared retrieval: latest completed canonical score for a website."""
    q = {"website_id": website_id}
    if owner_id:
        q["owner_id"] = owner_id
    recs = await db[COL_SCORES].find(q).sort("completed_at", -1).to_list(20)
    recs = [r for r in recs if r.get("search_presence_score") is not None] or recs
    return recs[0] if recs else None


def strip_internal(record):
    """Customer-facing: drop provider/AI/debug internals from a score record.

    Keeps strategic, customer-friendly signals (supporting_signals, primary_penalties,
    why_this_score) so the UI can render Advanced Opportunities / What's Holding You Back.
    """
    if not record:
        return record
    drop = {"checkpoint_contributions", "non_scoring_findings", "_id", "owner_id"}
    return {k: v for k, v in record.items() if k not in drop}
