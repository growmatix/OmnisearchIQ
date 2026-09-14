"""Step 3A — Competitor comparison intelligence (deterministic aggregation + 1 AI synthesis).

Runs against PERSISTED evidence only (no recrawl). Primary website context comes
from the user's own persisted V2 intelligence; competitor context from stored
competitor evidence/profiles. Provider details never surface to customers.
"""
from collections import Counter
from datetime import datetime, timezone

from ..config import get_db
from . import ai as _ai
from .content_strategy import _opp_score, _priority_label  # reuse deterministic scoring
from .competitor import COL_RESEARCH, COL_COMP_PAGES
from .scoring import COL_SITE, COL_PAGES

COMPARE_VERSION = "cmp3a.1"


def _now():
    return datetime.now(timezone.utc).isoformat()


async def _primary_profile(db, audit_id):
    site = await db[COL_SITE].find_one({"audit_id": audit_id}) or {}
    si = site.get("site_intelligence") or {}
    pages = await db[COL_PAGES].find({"audit_id": audit_id}).to_list(2000)
    types = Counter()
    for p in pages:
        ai = p.get("ai_analysis") or {}
        types[ai.get("page_type") or "content"] += 1
    return {
        "domain": (site.get("website_domain") or ""),
        "meaningful_pages": len([p for p in pages if (p.get("main_content") or {}).get("word_count", 0) >= 60]),
        "page_type_mix": dict(types),
        "clusters": [c.get("name") for c in si.get("clusters", [])][:12],
        "topic_gaps": si.get("topic_gaps", [])[:8],
        "potential_overlaps": si.get("potential_overlaps", [])[:5],
        "internal_authority_opportunities": si.get("internal_authority_opportunities", [])[:6],
        "site_strengths": si.get("site_strengths", [])[:6],
    }


def _competitor_context(profile, pages):
    by_type = {}
    for p in pages:
        by_type.setdefault(p.get("page_type"), []).append(p)
    samples = []
    for t, ps in by_type.items():
        for p in ps[:3]:
            samples.append({"url": p["url"], "page_type": t, "title": p.get("title"),
                            "h1": p.get("h1"), "headings": (p.get("headings") or [])[:6]})
    return {"domain": profile["domain"], "meaningful_pages": profile["meaningful_pages"],
            "page_type_mix": profile["page_type_mix"], "primary_themes": profile["primary_themes"][:15],
            "has_pricing": profile["has_pricing"], "has_comparison": profile["has_comparison"],
            "has_case_studies": profile["has_case_studies"], "schema_types": list(profile["schema_types"].keys()),
            "coverage_confidence": profile["coverage_confidence"], "sample_pages": samples[:40]}


_SYSTEM = (
    "You are OmniSearchIQ Competitor Intelligence. You compare a PRIMARY website's public content/search "
    "architecture against user-supplied COMPETITOR websites, using ONLY the crawled public evidence provided. "
    "GEO = Generative Engine Optimization (never geographic). Rules: NEVER fabricate traffic, rankings, search "
    "volume, keyword difficulty, backlinks, domain authority, market share, or AI-citation data — you have none. "
    "Compare only what the evidence supports. Use coverage-aware confidence; if a competitor was lightly crawled, "
    "say INSUFFICIENT_EVIDENCE rather than 'weak'. Filter by business relevance to the primary site — a competitor "
    "covering unrelated corporate-news is NOT a gap. Never say 'competitor ranks for X'; say 'competitor covers X "
    "while the primary site currently does not'. Track competitor consensus ('covered by N of M analyzed competitors') "
    "but never equate it with search demand. Identify BOTH competitive gaps AND primary-site strengths, and mark "
    "Catch-Up vs Differentiation opportunities. For each opportunity set qualitative bands + is_blocking + "
    "strategic_role honestly (CRITICAL must be rare — OmniSearchIQ computes the numeric score). Never output generic "
    "advice like 'write more blogs' or 'add schema'. Every conclusion must be traceable to the provided evidence. "
    "Return ONLY JSON matching the schema."
)

_BAND = {"type": "string", "enum": ["High", "Medium", "Low"]}
_STATE = {"type": "string", "enum": ["STRONGER", "COMPARABLE", "WEAKER", "DIFFERENT", "INSUFFICIENT_EVIDENCE", "NOT_APPLICABLE"]}

SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["summary", "analysis_confidence", "geo_state", "coverage_matrix", "competitive_strengths",
                 "content_gaps", "topic_gaps", "question_gaps", "aeo_gaps", "geo_gaps",
                 "journey_comparison", "architecture_comparison", "internal_authority_comparison",
                 "competitive_opportunities"],
    "properties": {
        "summary": {"type": "string"},
        "analysis_confidence": {"type": "string", "enum": ["High", "Moderate", "Low"]},
        "geo_state": {"type": "string", "enum": ["MATERIAL_COMPETITIVE_GAP", "PRIMARY_SITE_ADVANTAGE", "COMPARABLE", "INSUFFICIENT_EVIDENCE", "NO_MATERIAL_DIFFERENCE"]},
        "coverage_matrix": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["concept", "primary", "competitors", "opportunity", "relevance", "confidence"],
            "properties": {"concept": {"type": "string"}, "primary": _STATE,
                "competitors": {"type": "array", "items": {"type": "object", "additionalProperties": False,
                    "required": ["domain", "state"], "properties": {"domain": {"type": "string"}, "state": _STATE}}},
                "opportunity": {"type": "string"}, "relevance": {"type": "string", "enum": ["HIGHLY_RELEVANT", "RELEVANT", "ADJACENT", "LOW_RELEVANCE"]},
                "confidence": _BAND}}},
        "competitive_strengths": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["area", "evidence", "why"], "properties": {"area": {"type": "string"}, "evidence": {"type": "string"}, "why": {"type": "string"}}}},
        "content_gaps": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["gap", "gap_type", "competitors_covering", "primary_status", "competitor_evidence", "why_it_matters",
                         "intent", "journey_stage", "recommended_action", "relevance", "differentiation",
                         "business_relevance", "coverage_gap", "journey_importance", "aeo_strength", "geo_strength", "effort", "confidence",
                         "is_blocking", "strategic_role"],
            "properties": {"gap": {"type": "string"},
                "gap_type": {"type": "string", "enum": ["COMPETITOR_ONLY_PAGE_GAP", "SUBTOPIC_GAP", "QUESTION_GAP", "JOURNEY_GAP", "FORMAT_GAP", "ENTITY_GAP", "TRUST_EVIDENCE_GAP", "AEO_GAP", "GEO_GAP", "INTERNAL_AUTHORITY_GAP", "CLUSTER_GAP"]},
                "competitors_covering": {"type": "integer"}, "primary_status": {"type": "string"},
                "competitor_evidence": {"type": "string"}, "why_it_matters": {"type": "string"},
                "intent": {"type": "string"}, "journey_stage": {"type": "string"}, "recommended_action": {"type": "string"},
                "relevance": {"type": "string", "enum": ["HIGHLY_RELEVANT", "RELEVANT", "ADJACENT", "LOW_RELEVANCE"]},
                "differentiation": {"type": "string", "enum": ["CATCH_UP", "DIFFERENTIATION"]},
                "business_relevance": _BAND, "coverage_gap": _BAND, "journey_importance": _BAND,
                "aeo_strength": _BAND, "geo_strength": _BAND, "effort": _BAND, "confidence": _BAND,
                "is_blocking": {"type": "boolean"},
                "strategic_role": {"type": "string", "enum": ["primary_conversion_destination", "core_structure", "severe_duplication", "dependency_for_many", "standard"]}}}},
        "topic_gaps": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["topic", "primary_coverage", "competitor_coverage", "consensus", "intent", "journey_role", "relevance", "opportunity", "confidence"],
            "properties": {"topic": {"type": "string"}, "primary_coverage": {"type": "string", "enum": ["MISSING", "WEAK", "SHARED", "PRIMARY_ADVANTAGE"]},
                "competitor_coverage": {"type": "string"}, "consensus": {"type": "string"}, "intent": {"type": "string"},
                "journey_role": {"type": "string"}, "relevance": {"type": "string", "enum": ["HIGHLY_RELEVANT", "RELEVANT", "ADJACENT", "LOW_RELEVANCE"]},
                "opportunity": {"type": "string"}, "confidence": _BAND}}},
        "question_gaps": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["question", "competitors_answering", "primary_status", "best_target_page", "recommended_placement", "relevance", "confidence"],
            "properties": {"question": {"type": "string"}, "competitors_answering": {"type": "string"}, "primary_status": {"type": "string"},
                "best_target_page": {"type": "string"}, "recommended_placement": {"type": "string"},
                "relevance": {"type": "string", "enum": ["HIGHLY_RELEVANT", "RELEVANT", "ADJACENT", "LOW_RELEVANCE"]}, "confidence": _BAND}}},
        "aeo_gaps": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["area", "competitor_evidence", "primary_status", "recommended_action", "confidence"],
            "properties": {"area": {"type": "string"}, "competitor_evidence": {"type": "string"}, "primary_status": {"type": "string"},
                "recommended_action": {"type": "string"}, "confidence": _BAND}}},
        "geo_gaps": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["area", "state", "competitor_evidence", "primary_status", "recommended_action", "confidence"],
            "properties": {"area": {"type": "string"},
                "state": {"type": "string", "enum": ["MATERIAL_COMPETITIVE_GAP", "PRIMARY_SITE_ADVANTAGE", "COMPARABLE", "INSUFFICIENT_EVIDENCE", "NO_MATERIAL_DIFFERENCE"]},
                "competitor_evidence": {"type": "string"}, "primary_status": {"type": "string"},
                "recommended_action": {"type": "string"}, "confidence": _BAND}}},
        "journey_comparison": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["stage", "primary", "competitors", "gap", "recommended_action"],
            "properties": {"stage": {"type": "string"}, "primary": {"type": "string"}, "competitors": {"type": "string"},
                "gap": {"type": "string"}, "recommended_action": {"type": "string"}}}},
        "architecture_comparison": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["pattern", "primary", "competitors", "meaningful_difference"],
            "properties": {"pattern": {"type": "string"}, "primary": {"type": "string"}, "competitors": {"type": "string"}, "meaningful_difference": {"type": "string"}}}},
        "internal_authority_comparison": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["observation", "advantage"], "properties": {"observation": {"type": "string"}, "advantage": {"type": "string", "enum": ["PRIMARY", "COMPETITOR", "COMPARABLE"]}}}},
        "competitive_opportunities": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["title", "type", "primary_target", "competitor_evidence", "primary_evidence", "topic", "intent",
                         "journey_stage", "action", "competitor_consensus", "differentiation", "relevance",
                         "business_relevance", "coverage_gap", "journey_importance", "aeo_strength", "geo_strength", "effort", "confidence",
                         "is_blocking", "strategic_role"],
            "properties": {"title": {"type": "string"}, "type": {"type": "string"}, "primary_target": {"type": "string"},
                "competitor_evidence": {"type": "string"}, "primary_evidence": {"type": "string"}, "topic": {"type": "string"},
                "intent": {"type": "string"}, "journey_stage": {"type": "string"},
                "action": {"type": "string", "enum": ["CREATE", "IMPROVE", "EXPAND", "DIFFERENTIATE", "REVIEW"]},
                "competitor_consensus": {"type": "string"}, "differentiation": {"type": "string", "enum": ["CATCH_UP", "DIFFERENTIATION"]},
                "relevance": {"type": "string", "enum": ["HIGHLY_RELEVANT", "RELEVANT", "ADJACENT", "LOW_RELEVANCE"]},
                "business_relevance": _BAND, "coverage_gap": _BAND, "journey_importance": _BAND,
                "aeo_strength": _BAND, "geo_strength": _BAND, "effort": _BAND, "confidence": _BAND,
                "is_blocking": {"type": "boolean"},
                "strategic_role": {"type": "string", "enum": ["primary_conversion_destination", "core_structure", "severe_duplication", "dependency_for_many", "standard"]}}}},
    },
}


def _score_all(comp):
    order = {"CRITICAL": 3, "HIGH": 2, "MEDIUM": 1, "LOW": 0}
    for o in comp.get("competitive_opportunities", []):
        s, breakdown = _opp_score(o)
        o["opportunity_score"] = s
        o["score_components"] = breakdown
        o["priority"] = _priority_label(o, s)
    comp["competitive_opportunities"].sort(key=lambda o: (-order[o["priority"]], -o.get("opportunity_score", 0)))
    for g in comp.get("content_gaps", []):
        s, _ = _opp_score(g)
        g["opportunity_score"] = s
        g["priority"] = _priority_label(g, s)
    comp["content_gaps"].sort(key=lambda g: -g.get("opportunity_score", 0))
    return comp


def _sanitize_str(s):
    """Guarantee no raw escape codes / em-dashes ever reach customers, with clean punctuation."""
    if not isinstance(s, str):
        return s
    if "\\u" in s:
        try:
            s = s.encode("utf-8").decode("unicode_escape")
        except Exception:
            pass
    import re as _re
    s = s.replace("\u2013", "-").replace("\u2192", "->").replace("\u00b7", "-").replace("\u2026", "...")
    # em-dash: collapse optional surrounding spaces into a single ", " (avoids "A ,  B")
    s = _re.sub(r"\s*\u2014\s*", ", ", s)
    s = _re.sub(r"[ \t]{2,}", " ", s)          # collapse runs of spaces
    s = _re.sub(r"\s+([,.;:])", r"\1", s)      # no space before punctuation
    return s.strip()


def _sanitize_text(obj):
    if isinstance(obj, dict):
        return {k: _sanitize_text(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_sanitize_text(v) for v in obj]
    return _sanitize_str(obj)


async def analyze(research_doc):
    db = get_db()
    primary = await _primary_profile(db, research_doc["audit_id"])
    primary["domain"] = research_doc.get("website_domain") or primary["domain"]
    comp_ctx = []
    for prof in research_doc.get("competitor_profiles", []):
        pages = await db[COL_COMP_PAGES].find({"research_id": research_doc["id"], "domain": prof["domain"]}).to_list(200)
        comp_ctx.append(_competitor_context(prof, pages))
    user = (
        f"PRIMARY WEBSITE ({primary['domain']}):\n{primary}\n\n"
        f"COMPETITORS ({len(comp_ctx)} analyzed):\n{comp_ctx}\n\n"
        "Compare the primary website against these competitors using only this evidence. Produce the full "
        "comparison JSON: coverage matrix, competitive strengths, classified content gaps, topic gaps, question "
        "gaps, AEO gaps, GEO gaps (+geo_state), journey comparison, architecture comparison, internal-authority "
        "comparison, and competitive opportunities. Filter out low-relevance competitor-only content. For every "
        "opportunity and content gap give the qualitative bands + is_blocking + strategic_role (OmniSearchIQ "
        "computes the numeric score). Mark CATCH_UP vs DIFFERENTIATION and state competitor consensus (N of "
        f"{len(comp_ctx)})."
    )
    result = await _ai.chat_json(_SYSTEM, user, SCHEMA, schema_name="competitor_comparison", max_tokens=16000)
    meta = result.pop("_meta", {})
    comparison = _sanitize_text(_score_all(result))
    await db[COL_RESEARCH].update_one({"id": research_doc["id"]},
        {"$set": {"comparison": comparison, "status": "ANALYSIS_COMPLETE", "compare_version": COMPARE_VERSION,
                  "_ai_meta": meta, "analyzed_at": _now(), "updated_at": _now()}})
    return comparison, meta
