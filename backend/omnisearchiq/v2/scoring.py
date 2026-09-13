"""Step 1D — Scoring + Prioritization engine (V2). ZERO AI calls.

Deterministically converts stored technical facts + AI qualitative bands +
Step-1C site intelligence into transparent, reproducible OmniSearchIQ scores
and ranked priorities. Every score reconciles mathematically.
"""
import re
from collections import defaultdict
from datetime import datetime, timezone
from statistics import mean

from ..config import get_db

SCORING_VERSION = "1d.1"
WEIGHT_CONFIG_VERSION = "1d.1"
BAND_MAPPING_VERSION = "1d.1"
COL_PAGES = "osq_v2_pages"
COL_SITE = "osq_v2_site"

# configurable band → numeric (conservative: strong=0.90, not 1.0)
BANDS = {"excellent": 1.0, "strong": 0.90, "adequate": 0.75, "moderate": 0.72,
         "weak": 0.45, "poor": 0.20, "fail": 0.0}
OWNERSHIP = {"Strong": 0.90, "Developing": 0.70, "Weak": 0.45, "Fragmented": 0.30}
SEVERITY = {"critical": 10, "high": 7, "medium": 4, "low": 2, "opportunity": 1}
IMPORTANCE_W = {"high": 3, "medium": 2, "low": 1}

CATEGORY_WEIGHTS = {
    "Technical SEO": 18, "On-Page SEO": 10, "Content": 10, "AEO": 10, "GEO": 10,
    "AI Readiness": 8, "Topical Authority": 9, "Semantic SEO": 6, "Entity Clarity": 5,
    "Internal Linking": 6, "Structured Data": 4, "Trust & Expertise": 4,
}
_UTILITY = re.compile(r"(privacy|terms|cookie|disclaimer|refund|policy|login|thank-you|sitemap|404)", re.I)


def _now():
    return datetime.now(timezone.utc).isoformat()


def _band(rating):
    return BANDS.get(str(rating).lower()) if rating else None


def page_dimensions(pk):
    """Return {dimension: (value 0-1 | None, has_data 1/0)}."""
    ai = pk.get("ai_analysis") or {}
    md, heads, arch, cf = pk["metadata"], pk["headings"], pk["architecture"], pk["crawl_facts"]
    d = {}
    # --- deterministic ---
    tech = [1.0 if cf.get("status_code") == 200 else 0.0,
            1.0 if cf.get("https") else 0.0,
            1.0 if cf.get("indexable") else 0.0,
            1.0 if md.get("canonical") else 0.5,
            0.0 if (cf.get("redirect_count") or 0) > 1 else 1.0]
    d["Technical SEO"] = (mean(tech), 1)
    tl = md.get("title_length") or 0
    dl = md.get("meta_description_length") or 0
    op = [1.0 if 15 <= tl <= 65 else (0.6 if tl else 0.0),
          1.0 if 50 <= dl <= 170 else (0.5 if dl else 0.0),
          1.0 if heads.get("h1_count") == 1 else (0.5 if (heads.get("h1_count") or 0) >= 1 else 0.0)]
    if ai.get("seo_assessment") or ai.get("seo"):
        op.append(_band((ai.get("seo_assessment") or ai.get("seo") or {}).get("rating")))
    d["On-Page SEO"] = (mean([x for x in op if x is not None]), 1)
    d["Structured Data"] = (0.9 if pk.get("schema") else 0.0, 1)
    il = [0.0 if arch.get("is_potential_orphan") else 1.0,
          min(1.0, (arch.get("incoming_main_content_links") or 0) / 3.0),
          1.0 if (arch.get("outgoing_internal_links") or 0) > 0 else 0.0]
    d["Internal Linking"] = (mean(il), 1)
    # contextual (AI bands) — supports current + legacy stored schema (no new AI calls)
    def _rating(*keys):
        for k in keys:
            node = ai.get(k)
            if isinstance(node, dict) and node.get("rating"):
                return node.get("rating")
        return None
    for cat, keys in (("Content", ("content_assessment", "content_quality")),
                      ("AEO", ("aeo_assessment", "aeo")),
                      ("GEO", ("geo_assessment", "geo")),
                      ("AI Readiness", ("ai_readiness_assessment",)),
                      ("Semantic SEO", ("semantic_assessment",)),
                      ("Trust & Expertise", ("sourceworthiness",))):
        v = _band(_rating(*keys))
        d[cat] = (v, 1 if v is not None else 0)
    ea = ai.get("entity_analysis")
    if ea:
        g = len(ea.get("entity_gaps", []))
        d["Entity Clarity"] = (0.9 if g == 0 else 0.72 if g <= 2 else 0.5 if g <= 4 else 0.4, 1)
    else:
        d["Entity Clarity"] = (None, 0)
    return d


def _conf(cov):
    return "High" if cov >= 0.85 else "Moderate" if cov >= 0.5 else "Low / Partial"


STATUS_THRESHOLDS = {"established": 0.70, "provisional": 0.20}  # configurable


def _status(cov):
    if cov is None:
        return "NOT_APPLICABLE"
    if cov >= STATUS_THRESHOLDS["established"]:
        return "ESTABLISHED"
    if cov >= STATUS_THRESHOLDS["provisional"]:
        return "PROVISIONAL"
    return "INSUFFICIENT_EVIDENCE"


def page_score(pk):
    dims = page_dimensions(pk)
    eligible = [c for c in dims if c in CATEGORY_WEIGHTS and c != "Topical Authority"]
    with_data = [c for c in eligible if dims[c][1]]
    earned = sum(dims[c][0] * CATEGORY_WEIGHTS[c] for c in with_data)
    possible = sum(CATEGORY_WEIGHTS[c] for c in with_data)
    score = round(100 * earned / possible) if possible else None
    # page coverage = share of eligible dimensions actually evaluated (count-based,
    # so a page missing contextual dimensions is honestly flagged PROVISIONAL/low)
    cov = round(len(with_data) / len(eligible), 3) if eligible else 0
    status = _status(cov)
    ranked = sorted(with_data, key=lambda c: dims[c][0])
    return {
        "url": pk["page_identity"]["normalized_url"],
        "page_type": (pk.get("ai_analysis") or {}).get("page_type"),
        # customer-facing score suppressed when evidence is insufficient (<20%)
        "score": None if status == "INSUFFICIENT_EVIDENCE" else score,
        "internal_score": score, "score_status": status,
        "analysis_coverage": cov, "confidence": _conf(cov),
        "dimensions": {c: round(dims[c][0], 2) for c in with_data},
        "weakest": [{"dim": c, "value": round(dims[c][0], 2)} for c in ranked[:3]],
        "strongest": [{"dim": c, "value": round(dims[c][0], 2)} for c in ranked[::-1][:3]],
        "top_issues": [{"finding": f["finding"], "dimension": f["dimension"], "severity": f["severity"]}
                       for f in (pk.get("ai_analysis") or {}).get("findings", [])
                       if f.get("severity") in ("high", "medium")][:5],
    }


def _topical_authority(site_intel):
    clusters = (site_intel or {}).get("clusters", [])
    vals, wts = [], []
    for c in clusters:
        o = OWNERSHIP.get(c.get("topic_ownership"))
        if o is None:
            continue
        n = len(c.get("supporting_pages", [])) + 1
        vals.append(o * n)
        wts.append(n)
    if not wts:
        return None, 0
    return sum(vals) / sum(wts), round(len([c for c in clusters if c.get("topic_ownership") in OWNERSHIP]) / max(1, len(clusters)), 3)


def compute(audit_id, pages, site_intel):
    meaningful = [p for p in pages if not _UTILITY.search(p["page_identity"]["normalized_url"])
                  and (p.get("main_content") or {}).get("word_count", 0) >= 60]
    # site category = importance-weighted mean of page dim values (pages with data)
    cat_num, cat_den, cat_pages_total, cat_pages_data = (defaultdict(float), defaultdict(float),
                                                         defaultdict(int), defaultdict(int))
    pos_neg = defaultdict(lambda: {"pos": 0, "neg": 0})
    for p in meaningful:
        w = IMPORTANCE_W.get(_importance(p["architecture"]), 1)
        for cat, (val, has) in page_dimensions(p).items():
            cat_pages_total[cat] += 1
            if has:
                cat_pages_data[cat] += 1
                cat_num[cat] += val * w
                cat_den[cat] += w
                if val >= 0.8:
                    pos_neg[cat]["pos"] += 1
                elif val < 0.5:
                    pos_neg[cat]["neg"] += 1
    ta_val, ta_cov = _topical_authority(site_intel)

    categories = []
    tot_earned = tot_weight = 0.0
    for cat, weight in CATEGORY_WEIGHTS.items():
        if cat == "Topical Authority":
            val, cov = ta_val, ta_cov
        else:
            val = (cat_num[cat] / cat_den[cat]) if cat_den[cat] else None
            cov = round(cat_pages_data[cat] / cat_pages_total[cat], 3) if cat_pages_total[cat] else 0
        if val is None:
            categories.append({"category": cat, "weight": weight, "score": None,
                               "internal_score": None,
                               "analysis_coverage": cov, "confidence": "Insufficient Evidence",
                               "score_status": "INSUFFICIENT_EVIDENCE", "contribution_to_overall": 0})
            continue
        sc = round(100 * val)
        contribution = val * weight
        tot_earned += contribution
        tot_weight += weight
        st = _status(cov)
        categories.append({
            "category": cat, "weight": weight,
            # suppress customer-facing number when <20% coverage; keep internal
            "score": None if st == "INSUFFICIENT_EVIDENCE" else sc,
            "internal_score": sc, "score_status": st,
            "analysis_coverage": cov, "confidence": _conf(cov),
            "eligible_pages": cat_pages_total[cat] or (len(site_intel.get("clusters", [])) if cat == "Topical Authority" else 0),
            "pages_with_data": cat_pages_data[cat],
            "earned_points": round(contribution, 3), "possible_points": weight,
            "contribution_to_overall": round(contribution, 3),
            "positive_pages": pos_neg[cat]["pos"], "negative_pages": pos_neg[cat]["neg"],
        })
    overall = round(100 * tot_earned / tot_weight) if tot_weight else None
    # weighted coverage: category coverage weighted by category weight (importance)
    overall_cov = round(sum(c["analysis_coverage"] * c["weight"] for c in categories)
                        / sum(c["weight"] for c in categories), 3) if categories else 0
    overall_status = _status(overall_cov)
    return {
        "search_presence_score": overall, "proprietary": True,
        "score_status": overall_status,
        "score_label": _label(overall), "analysis_coverage": overall_cov,
        "coverage_basis": "category-weight-weighted",
        "confidence": _conf(overall_cov),
        "reconciliation": {"sum_earned": round(tot_earned, 3), "sum_weights": round(tot_weight, 3),
                           "formula": "round(100 * sum(category_value*weight) / sum(valid weights))"},
        "categories": categories,
        "meaningful_pages": len(meaningful), "total_pages": len(pages),
    }


def _importance(arch):
    inc = arch.get("incoming_main_content_links", 0) or 0
    depth = arch.get("depth", 3) or 3
    s = inc * 2 + (3 - min(depth, 3))
    return "high" if s >= 6 else "medium" if s >= 2 else "low"


def _label(s):
    if s is None:
        return "Insufficient Evidence"
    return ("Exceptional" if s >= 90 else "Strong" if s >= 80 else "Good" if s >= 70
            else "Moderate" if s >= 60 else "Weak" if s >= 40 else "Poor")


def prioritize(pages, site_intel):
    """Deterministic grouped priorities + quick wins + today's focus."""
    groups = defaultdict(lambda: {"pages": [], "severity": "medium", "dimension": None})
    # deterministic structural issues
    for p in pages:
        url = p["page_identity"]["normalized_url"]
        if _UTILITY.search(url):
            continue
        arch, md, sch = p["architecture"], p["metadata"], p.get("schema")
        if arch.get("is_potential_orphan"):
            g = groups["Orphan pages with no contextual inbound links"]
            g["pages"].append(url); g["severity"] = "high"; g["dimension"] = "Internal Linking"
        if not sch:
            g = groups["Pages missing structured data (schema)"]
            g["pages"].append(url); g["severity"] = "medium"; g["dimension"] = "Structured Data"
        if not md.get("meta_description"):
            g = groups["Pages missing meta description"]
            g["pages"].append(url); g["severity"] = "medium"; g["dimension"] = "On-Page SEO"
    # grouped high/medium AI findings by dimension+theme
    for p in pages:
        for f in (p.get("ai_analysis") or {}).get("findings", []):
            if f.get("severity") not in ("high", "medium"):
                continue
            key = f"{f.get('dimension')}: {f.get('finding')[:70]}"
            g = groups[key]
            g["pages"].append(p["page_identity"]["normalized_url"])
            g["severity"] = f.get("severity"); g["dimension"] = f.get("dimension")

    items = []
    for title, g in groups.items():
        n = len(set(g["pages"]))
        sev = SEVERITY.get(g["severity"], 4)
        impact = sev * (1 + min(n, 20) / 10)
        band = ("Critical" if sev >= 10 else "High" if sev >= 7 and n >= 3 else "High" if sev >= 7
                else "Medium" if sev >= 4 else "Low")
        effort = "Low" if g["dimension"] in ("Structured Data", "On-Page SEO", "Internal Linking") else "Medium"
        items.append({"title": title, "category": g["dimension"], "affected_pages": n,
                      "sample_pages": sorted(set(g["pages"]))[:6], "severity": g["severity"],
                      "impact_score": round(impact, 1), "priority_band": band, "effort": effort,
                      "why_prioritized": f"Affects {n} page(s); {g['severity']} severity on {g['dimension']}.",
                      "recommended_action": title.split(":")[-1].strip()})
    # merge Step-1C site priorities (strategic)
    for sp in (site_intel or {}).get("site_priorities", []):
        items.append({"title": sp.get("priority"), "category": "Strategy", "affected_pages": None,
                      "sample_pages": [], "severity": "strategic", "impact_score": 8.0,
                      "priority_band": "High", "effort": sp.get("effort"),
                      "why_prioritized": sp.get("reason"), "recommended_action": sp.get("recommended_action"),
                      "expected_improvement": sp.get("expected_improvement")})
    items.sort(key=lambda x: -x["impact_score"])
    for i, it in enumerate(items):
        it["priority_rank"] = i + 1
    quick_wins = [it for it in items if it["effort"] == "Low" and it["priority_band"] in ("High", "Critical", "Medium")][:5]
    todays_focus = items[:5]
    return {"priorities": items[:10], "quick_wins": quick_wins, "todays_focus": todays_focus,
            "total_priority_groups": len(items)}


async def run_scoring(audit_id):
    db = get_db()
    pages = await db[COL_PAGES].find({"audit_id": audit_id}).to_list(2000)
    site_doc = await db[COL_SITE].find_one({"audit_id": audit_id})
    site_intel = (site_doc or {}).get("site_intelligence") or {}
    scores = compute(audit_id, pages, site_intel)
    prio = prioritize(pages, site_intel)
    ai_pages = [p for p in pages if p.get("ai_analysis")]
    result = {
        **scores, **prio,
        "scoring_version": SCORING_VERSION, "weight_config_version": WEIGHT_CONFIG_VERSION,
        "band_mapping_version": BAND_MAPPING_VERSION, "calculated_at": _now(),
        "input_analysis_version": (ai_pages[0].get("ai_analysis_version") if ai_pages else None),
        "input_site_intelligence_version": site_intel.get("version"),
        "pages_ai_analyzed": len(ai_pages),
        "weights": CATEGORY_WEIGHTS, "band_mapping": BANDS,
    }
    await db[COL_SITE].update_one({"audit_id": audit_id},
                                  {"$set": {"scores": result, "scores_updated_at": _now()}}, upsert=True)
    return result


async def page_score_summaries(audit_id, urls):
    db = get_db()
    out = []
    for u in urls:
        pk = await db[COL_PAGES].find_one({"audit_id": audit_id, "page_identity.normalized_url": u})
        if pk:
            out.append(page_score(pk))
    return out
