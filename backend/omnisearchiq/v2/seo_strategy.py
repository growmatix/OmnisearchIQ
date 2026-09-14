"""Step 4A — AI-powered SEO Strategy Intelligence (Connected Intelligence Mode).

CONSUMES already-persisted OmniSearchIQ intelligence for ONE owned website:
  - Website Audit V2  (osq_v2_site.scores + site_intelligence, osq_v2_pages)
  - Content Strategy  (osq_v2_content_strategies, latest generated for the audit)
  - Competitor Research(osq_v2_competitor_research, latest analyzed for the website)
  - Business Context   (user supplied)

Architecture (hybrid, per spec):
  FACTUAL EVIDENCE + DETERMINISTIC CHECKS + AI CONTEXTUAL QUALITY JUDGMENTS + BUSINESS CONTEXT
  -> normalized signals -> 2 bounded AI synthesis calls (judgments + execution)
  -> DETERMINISTIC scoring / dedup / reinforcement / sequencing -> persisted strategy.

The numeric category scores are the APPROVED deterministic Website-Audit scores
(scoring.py). AI never invents final numbers; it supplies qualitative reasoning,
initiatives, checklist and roadmap. No recrawl, no source reruns.
"""
import hashlib
import re
from collections import defaultdict
from datetime import datetime, timezone

from ..config import get_db
from . import ai as _ai
from . import scoring as _scoring

SEO_VERSION = "4a.1"
COL = "osq_v2_seo_strategies"
COL_SITE = "osq_v2_site"
COL_PAGES = "osq_v2_pages"
COL_CS = "osq_v2_content_strategies"
COL_CR = "osq_v2_competitor_research"

# The 12 approved scoring dimensions and the execution tab each maps to.
DIMENSIONS = ["Technical SEO", "On-Page SEO", "Content", "AEO", "GEO", "AI Readiness",
              "Topical Authority", "Semantic SEO", "Entity Clarity", "Internal Linking",
              "Structured Data", "Trust & Expertise"]
DIM_TAB = {"Technical SEO": "technical", "Structured Data": "technical",
           "On-Page SEO": "on_page", "Internal Linking": "on_page", "Entity Clarity": "on_page",
           "Content": "content", "Semantic SEO": "content", "Topical Authority": "content",
           "Trust & Expertise": "content", "AEO": "aeo", "GEO": "geo", "AI Readiness": "geo"}
_STOP = {"the", "a", "an", "and", "or", "for", "of", "to", "with", "your", "page", "pages",
         "content", "seo", "site", "website", "create", "build", "improve", "strategy"}


def _now():
    return datetime.now(timezone.utc).isoformat()


def _tok(s):
    return {w for w in re.findall(r"[a-z0-9]+", (s or "").lower()) if len(w) > 2 and w not in _STOP}


# --------------------------------------------------------------------------- sources
async def resolve_sources(audit_id, website_id):
    """Load persisted intelligence for ONE website. No reruns, no recrawl."""
    db = get_db()
    site = await db[COL_SITE].find_one({"audit_id": audit_id}) or {}
    scores = site.get("scores") or {}
    site_intel = site.get("site_intelligence") or {}
    pages = await db[COL_PAGES].find({"audit_id": audit_id}).to_list(2000)

    cs = None
    cs_doc = await db[COL_CS].find_one({"audit_id": audit_id, "strategy": {"$ne": None}},
                                       sort=[("updated_at", -1)])
    if not cs_doc and website_id:
        cs_doc = await db[COL_CS].find_one({"website_id": website_id, "strategy": {"$ne": None}},
                                           sort=[("updated_at", -1)])
    if cs_doc:
        cs = {"id": cs_doc["id"], "name": cs_doc.get("name"), "strategy": cs_doc.get("strategy"),
              "version": cs_doc.get("cs_version"), "generated_at": cs_doc.get("generated_at")}

    cr = None
    cr_doc = await db[COL_CR].find_one({"website_id": website_id, "comparison": {"$ne": None}},
                                       sort=[("updated_at", -1)]) if website_id else None
    if cr_doc:
        cr = {"id": cr_doc["id"], "name": cr_doc.get("name"), "comparison": cr_doc.get("comparison"),
              "competitor_domains": [p.get("domain") for p in (cr_doc.get("competitor_profiles") or [])],
              "version": cr_doc.get("compare_version"), "generated_at": cr_doc.get("updated_at")}

    return {"scores": scores, "site_intel": site_intel, "pages": pages, "content_strategy": cs,
            "competitor_research": cr, "site_scores_version": scores.get("scoring_version")}


def source_availability(sources, business_context):
    return {
        "website_audit": {"included": bool(sources["scores"].get("categories")),
                          "version": sources.get("site_scores_version"),
                          "generated_at": (sources["scores"] or {}).get("calculated_at")},
        "content_strategy": {"included": bool(sources.get("content_strategy")),
                             "name": (sources.get("content_strategy") or {}).get("name"),
                             "generated_at": (sources.get("content_strategy") or {}).get("generated_at")},
        "competitor_research": {"included": bool(sources.get("competitor_research")),
                                "name": (sources.get("competitor_research") or {}).get("name"),
                                "generated_at": (sources.get("competitor_research") or {}).get("generated_at")},
        "business_context": {"included": bool(business_context)},
    }


# --------------------------------------------------------------------------- signals
def build_signals(sources, business_context):
    """Compact, deterministic, customer-safe context for the AI (no internals)."""
    scores = sources["scores"]
    cats = [{"dimension": c["category"], "score": c.get("score"), "status": c.get("score_status"),
             "coverage": c.get("analysis_coverage"), "confidence": c.get("confidence"),
             "positive_pages": c.get("positive_pages"), "negative_pages": c.get("negative_pages")}
            for c in scores.get("categories", [])]

    # deterministic technical/structural findings (reuse audit prioritizer — 0 AI)
    prio = _scoring.prioritize(sources["pages"], sources["site_intel"])
    det_findings = [{"finding": p["title"], "dimension": p.get("category"),
                     "affected_pages": p.get("affected_pages"), "severity": p.get("severity"),
                     "sample_pages": p.get("sample_pages", [])[:3]}
                    for p in prio.get("priorities", [])][:12]

    cs_sig = {}
    if sources.get("content_strategy"):
        cst = sources["content_strategy"]["strategy"] or {}
        cs_sig = {
            "summary": (cst.get("strategy_summary") or "")[:600],
            "top_opportunities": [{"title": o.get("title"), "action": o.get("action"),
                                   "priority": o.get("priority"), "target_url": o.get("target_url"),
                                   "why": (o.get("why_it_exists") or "")[:180]}
                                  for o in (cst.get("opportunities") or [])[:8]],
            "content_gaps": [{"what": g.get("what_is_missing"), "type": g.get("gap_type"),
                              "priority": g.get("priority")} for g in (cst.get("content_gaps") or [])[:8]],
            "clusters": [{"name": c.get("cluster_name"), "missing": c.get("missing_coverage")}
                         for c in (cst.get("topic_clusters") or [])[:6]],
            "aeo_opportunities": [a.get("question") for a in (cst.get("aeo_opportunities") or [])[:6]],
            "geo_state": cst.get("geo_state"),
            "internal_link_opportunities": [{"from": l.get("source_page"), "to": l.get("target_page")}
                                            for l in (cst.get("internal_link_opportunities") or [])[:6]],
        }

    cr_sig = {}
    if sources.get("competitor_research"):
        cmp = sources["competitor_research"]["comparison"] or {}
        cr_sig = {
            "competitors": sources["competitor_research"]["competitor_domains"],
            "position": (cmp.get("overview") or {}).get("position_summary", "")[:400],
            "dimensions": [{"dimension": d.get("dimension"), "category": d.get("category"),
                            "verdict_state": d.get("verdict_state"), "verdict": (d.get("verdict") or "")[:160]}
                           for d in (cmp.get("comparison_dimensions") or [])[:12]],
            "opportunities": [{"title": o.get("title"), "priority": o.get("priority"),
                               "first_step": (o.get("first_step") or "")[:140]}
                              for o in (cmp.get("opportunities") or [])[:6]],
        }

    return {
        "category_scores": cats,
        "overall_score": scores.get("search_presence_score"),
        "overall_status": scores.get("score_status"),
        "analysis_coverage": scores.get("analysis_coverage"),
        "analysis_confidence": scores.get("confidence"),
        "meaningful_pages": scores.get("meaningful_pages"),
        "deterministic_findings": det_findings,
        "site_strengths": (sources["site_intel"] or {}).get("site_strengths", [])[:6],
        "topic_gaps": (sources["site_intel"] or {}).get("topic_gaps", [])[:8],
        "content_strategy": cs_sig,
        "competitor_research": cr_sig,
        "business_context": business_context or {},
    }


# --------------------------------------------------------------------------- page inventory (drilldown, 0 AI)
def page_inventory(sources):
    out = []
    for p in sources["pages"]:
        wc = (p.get("main_content") or {}).get("word_count", 0)
        if wc < 60:
            continue
        ai = p.get("ai_analysis") or {}
        arch = p.get("architecture") or {}
        out.append({
            "url": p["page_identity"]["normalized_url"],
            "title": (p.get("metadata") or {}).get("title"),
            "page_type": ai.get("page_type"),
            "primary_topic": ai.get("primary_topic"),
            "intent": ai.get("primary_intent") or ai.get("search_intent"),
            "word_count": wc,
            "incoming_links": arch.get("incoming_internal_links"),
            "is_orphan": bool(arch.get("is_potential_orphan")),
            "has_schema": bool(p.get("schema")),
            "has_meta": bool((p.get("metadata") or {}).get("meta_description")),
        })
    return out[:120]


# --------------------------------------------------------------------------- AI schemas
_BAND = {"type": "string", "enum": ["High", "Medium", "Low"]}
_RATING = {"type": "string", "enum": ["EXCELLENT", "STRONG", "ADEQUATE", "WEAK", "POOR",
                                      "NOT_APPLICABLE", "INSUFFICIENT_EVIDENCE",
                                      "PLANNED", "RECOMMENDED", "REQUIRED_BEFORE_LAUNCH",
                                      "REQUIRED_AFTER_LAUNCH", "NOT_YET_VERIFIABLE"]}
_STATUS = {"type": "string", "enum": ["PASSED", "NEEDS_ATTENTION", "HIGH_PRIORITY", "PLANNED",
                                      "RECOMMENDED", "NOT_APPLICABLE", "INSUFFICIENT_EVIDENCE",
                                      "EXTERNAL_DATA_REQUIRED", "NOT_YET_VERIFIABLE"]}
_IMPACT = {"type": "string", "enum": ["VERY_HIGH", "HIGH", "MEDIUM", "LOW"]}
_EFFORT = {"type": "string", "enum": ["LOW", "MEDIUM", "HIGH"]}
_CATG = {"type": "string", "enum": ["Technical", "On-Page", "Content", "Off-Page", "AEO", "GEO"]}

SCHEMA_A = {
    "type": "object", "additionalProperties": False,
    "required": ["executive_summary", "dimensions", "pillars", "off_page", "deprioritize"],
    "properties": {
        "executive_summary": {"type": "object", "additionalProperties": False,
            "required": ["current_position", "biggest_constraint", "biggest_opportunity",
                         "strategic_focus", "first_priority", "ninety_day_outcome"],
            "properties": {k: {"type": "string"} for k in
                ["current_position", "biggest_constraint", "biggest_opportunity",
                 "strategic_focus", "first_priority", "ninety_day_outcome"]}},
        "dimensions": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["dimension", "rating", "confidence", "why", "strengths", "weaknesses",
                         "recommended_action", "applicability"],
            "properties": {
                "dimension": {"type": "string", "enum": DIMENSIONS},
                "rating": _RATING, "confidence": _BAND, "why": {"type": "string"},
                "strengths": {"type": "array", "items": {"type": "string"}},
                "weaknesses": {"type": "array", "items": {"type": "string"}},
                "recommended_action": {"type": "string"},
                "applicability": {"type": "string", "enum": ["APPLICABLE", "NOT_APPLICABLE", "INSUFFICIENT_EVIDENCE"]}}}},
        "pillars": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["name", "objective", "why_it_matters", "business_goal", "priority", "confidence"],
            "properties": {"name": {"type": "string"}, "objective": {"type": "string"},
                           "why_it_matters": {"type": "string"}, "business_goal": {"type": "string"},
                           "priority": {"type": "string", "enum": ["CRITICAL", "HIGH", "MEDIUM", "LOW"]},
                           "confidence": _BAND}}},
        "off_page": {"type": "object", "additionalProperties": False,
            "required": ["readiness_state", "current_assets", "missing_assets", "opportunities"],
            "properties": {
                "readiness_state": {"type": "string", "enum": ["STRONG", "ADEQUATE", "DEVELOPING",
                    "WEAK", "LIMITED_EXTERNAL_EVIDENCE", "EXTERNAL_DATA_REQUIRED"]},
                "current_assets": {"type": "array", "items": {"type": "string"}},
                "missing_assets": {"type": "array", "items": {"type": "string"}},
                "opportunities": {"type": "array", "items": {"type": "object", "additionalProperties": False,
                    "required": ["opportunity", "why_fits", "recommended_asset", "target_audience_type",
                                 "priority", "impact", "effort", "owner", "first_step", "expected_outcome", "verification"],
                    "properties": {"opportunity": {"type": "string"}, "why_fits": {"type": "string"},
                                   "recommended_asset": {"type": "string"}, "target_audience_type": {"type": "string"},
                                   "priority": {"type": "string", "enum": ["CRITICAL", "HIGH", "MEDIUM", "LOW"]},
                                   "impact": _IMPACT, "effort": _EFFORT, "owner": {"type": "string"},
                                   "first_step": {"type": "string"}, "expected_outcome": {"type": "string"},
                                   "verification": {"type": "string"}}}}}},
        "deprioritize": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["item", "why_not_now"],
            "properties": {"item": {"type": "string"}, "why_not_now": {"type": "string"}}}},
    },
}

SCHEMA_B = {
    "type": "object", "additionalProperties": False,
    "required": ["initiatives", "checklist", "advanced_opportunities"],
    "properties": {
        "initiatives": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["title", "category", "execution_type", "objective", "rationale",
                         "business_goal_supported", "what_we_found", "evidence_sources", "target_pages",
                         "target_topic", "recommended_action", "first_step", "expected_outcome",
                         "impact", "effort", "confidence", "dependencies", "owner_type", "timing",
                         "acceptance_criteria", "verification_method", "supporting_sources", "blocking",
                         "business_relevance", "search_impact", "journey_importance", "conversion_importance",
                         "coverage_gap", "competitive_relevance", "dependency_importance"],
            "properties": {
                "title": {"type": "string"},
                "category": {"type": "string", "enum": ["Technical", "On-Page", "Content", "Off-Page", "AEO", "GEO"]},
                "execution_type": {"type": "string", "enum": ["FOUNDATIONAL", "QUICK_WIN", "GROWTH", "AUTHORITY", "OPTIMIZATION"]},
                "objective": {"type": "string"}, "rationale": {"type": "string"},
                "business_goal_supported": {"type": "string"}, "what_we_found": {"type": "string"},
                "evidence_sources": {"type": "array", "items": {"type": "string", "enum":
                    ["Website Analysis", "Website Audit", "Content Strategy", "Competitor Research", "Business Context"]}},
                "target_pages": {"type": "array", "items": {"type": "string"}},
                "target_topic": {"type": "string"}, "recommended_action": {"type": "string"},
                "first_step": {"type": "string"}, "expected_outcome": {"type": "string"},
                "impact": _IMPACT, "effort": _EFFORT, "confidence": _BAND,
                "dependencies": {"type": "array", "items": {"type": "object", "additionalProperties": False,
                    "required": ["type", "on", "reason"],
                    "properties": {"type": {"type": "string", "enum": ["HARD", "SOFT", "NONE"]},
                                   "on": {"type": "string"}, "reason": {"type": "string"}}}},
                "owner_type": {"type": "string", "enum": ["SEO", "CONTENT", "DEVELOPER", "DESIGN", "SME", "MARKETING", "PR"]},
                "timing": {"type": "string", "enum": ["days_1_30", "days_31_60", "days_61_90"]},
                "acceptance_criteria": {"type": "string"}, "verification_method": {"type": "string", "enum":
                    ["RECRAWL", "PAGE_REANALYSIS", "ISSUE_VERIFICATION", "CONTENT_REVIEW", "INTERNAL_LINK_RECHECK",
                     "SCHEMA_RECHECK", "MANUAL_CONFIRMATION", "EXTERNAL_DATA_REQUIRED"]},
                "supporting_sources": {"type": "array", "items": {"type": "string"}},
                "blocking": {"type": "boolean"},
                "business_relevance": _BAND, "search_impact": _BAND, "journey_importance": _BAND,
                "conversion_importance": _BAND, "coverage_gap": _BAND, "competitive_relevance": _BAND,
                "dependency_importance": _BAND}}},
        "checklist": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["check", "category", "subcategory", "status", "priority", "impact", "evidence",
                         "what_we_found", "why_it_matters", "recommended_action", "affected_pages",
                         "effort", "owner", "first_step", "verification", "confidence"],
            "properties": {
                "check": {"type": "string"}, "category": _CATG, "subcategory": {"type": "string"},
                "status": _STATUS, "priority": {"type": "string", "enum": ["CRITICAL", "HIGH", "MEDIUM", "LOW", "NONE"]},
                "impact": _IMPACT, "evidence": {"type": "string"}, "what_we_found": {"type": "string"},
                "why_it_matters": {"type": "string"}, "recommended_action": {"type": "string"},
                "affected_pages": {"type": "array", "items": {"type": "string"}}, "effort": _EFFORT,
                "owner": {"type": "string"}, "first_step": {"type": "string"},
                "verification": {"type": "string"}, "confidence": _BAND}}},
        "advanced_opportunities": {"type": "array", "items": {"type": "object", "additionalProperties": False,
            "required": ["title", "category", "observation", "affected_scope", "why_easy_to_miss",
                         "strategic_consequence", "recommended_action", "first_step", "priority", "effort", "confidence"],
            "properties": {
                "title": {"type": "string"},
                "category": {"type": "string", "enum": ["Technical", "On-Page", "Content", "Off-Page", "AEO", "GEO",
                                                        "Architecture", "Semantic", "Entity", "Internal Linking"]},
                "observation": {"type": "string"}, "affected_scope": {"type": "string"},
                "why_easy_to_miss": {"type": "string"}, "strategic_consequence": {"type": "string"},
                "recommended_action": {"type": "string"}, "first_step": {"type": "string"},
                "priority": {"type": "string", "enum": ["CRITICAL", "HIGH", "MEDIUM", "LOW"]},
                "effort": _EFFORT, "confidence": _BAND}}},
    },
}

_SYS_A = (
    "You are OmniSearchIQ Search Intelligence, a senior SEO/AEO/GEO strategist. You produce a connected, "
    "evidence-driven SEO STRATEGY for ONE website from persisted OmniSearchIQ analyses. "
    "AEO = Answer Engine Optimization. GEO = Generative Engine Optimization (readiness for AI answer engines "
    "via entity clarity, fact structure, first-party evidence, definitions, extractable answers) and NEVER "
    "geographic/local SEO. "
    "You return QUALITATIVE judgments only (EXCELLENT/STRONG/ADEQUATE/WEAK/POOR/NOT_APPLICABLE/INSUFFICIENT_EVIDENCE) "
    "- OmniSearchIQ computes all numeric scores deterministically; never output numbers as scores. "
    "Reason in a PAGE-TYPE-AWARE way (homepage, service, location, blog/guide, pricing, comparison, case study, "
    "product each need different criteria) and at SITE LEVEL (clusters, commercial destinations, orphan/journey/topic "
    "gaps, duplicate templates, weak differentiation). For each of the 12 dimensions give a rating + confidence + "
    "concrete strengths/weaknesses/why tied to SPECIFIC pages/topics/entities in the supplied evidence; use "
    "INSUFFICIENT_EVIDENCE rather than guessing. Separate category HEALTH from strategic OPPORTUNITY: a category can "
    "score high and still have opportunities that are not eligibility failures. "
    "Off-Page: you CANNOT see backlinks/referring domains/DR/DA - never fabricate them; assess business-fit "
    "opportunities (digital PR, original research, first-party data, case studies, expert commentary, partnerships, "
    "citations) and set readiness honestly (EXTERNAL_DATA_REQUIRED where real link data is needed). "
    "SAFEGUARDS: never claim schema causes rankings/Local Pack/rich results/AI citations; never promise AI-platform "
    "citations, rankings, traffic, or conversion lift (use 'designed to strengthen', 'addresses the identified gap', "
    "'improves decision clarity'); never require arbitrary word counts or rigid 150-160 meta lengths; never recommend "
    "FAQ accordions or FAQPage/LocalBusiness schema by default. Pillars: 3-6 CONTEXTUAL pillars that emerge from this "
    "site's actual conditions (not generic Technical/Content/Authority). deprioritize: 0-5 honest 'not now' items. "
    "Do NOT invent search volume, difficulty, CPC, rankings, traffic, backlinks or citations. Never use em dashes. "
    "Return ONLY the JSON."
)
_SYS_B = (
    "You are OmniSearchIQ Search Intelligence producing the EXECUTION layer of a connected SEO strategy for ONE "
    "website from persisted analyses (Website Audit + Content Strategy + Competitor Research + Business Context). "
    "CROSS-SOURCE REINFORCEMENT is core: when several sources point at the same underlying problem, output ONE "
    "initiative and list ALL of them in evidence_sources/supporting_sources - do NOT emit near-duplicate initiatives. "
    "DEDUPLICATE semantically similar work into one initiative (but never merge genuinely different page "
    "roles/intents). ANTI-GENERIC RULE: every initiative, checklist item and advanced opportunity must reference a "
    "SPECIFIC page, topic, question, entity, cluster, or competitor observation from the evidence - if it could be "
    "copied unchanged to an unrelated website, rewrite it. "
    "Give each initiative honest qualitative bands (business_relevance, search_impact, journey_importance, "
    "conversion_importance, coverage_gap, competitive_relevance, dependency_importance) - OmniSearchIQ computes the "
    "Strategic Opportunity Score and priority deterministically; never output a numeric score. Set blocking=true "
    "ONLY for work that blocks search accessibility, a primary conversion destination, essential structure, or is a "
    "hard prerequisite for many initiatives (CRITICAL stays rare). Dependencies: HARD only when the target must exist "
    "first. Weight the user's stated business goal. Every initiative needs concrete acceptance_criteria and a "
    "verification_method OmniSearchIQ can actually run; success metrics must be verifiable (issue resolved, page "
    "created, coverage improved, schema valid) - NEVER ranking/traffic/lead/CTR/ROI forecasts. "
    "ADVANCED OPPORTUNITIES: also return 3-7 non-obvious, site-specific insights standard audits miss (e.g. a "
    "strategically isolated commercial page that is technically fine but has no contextual inbound links; an "
    "editorial cluster with no commercial destination; entities implied but never defined; answers that exist but are "
    "buried on the wrong page; statistics without a source/date). Each needs why_easy_to_miss + strategic_consequence. "
    "Checklist (18-28 checks): cover Technical, On-Page, Content, Off-Page, AEO, GEO with specific, page-aware checks; "
    "PASSED for healthy checks (ALWAYS include PASSED for strong dimensions - do not manufacture problems), "
    "EXTERNAL_DATA_REQUIRED for backlink-type checks, honest priority. SAFEGUARDS: for AEO recommend the SPECIFIC "
    "answer format the evidence supports (a concise definition block, a comparison table, ordered process steps, a "
    "pricing explanation in the pricing section) - questions can live in body copy, a comparison/pricing/process "
    "section or a support article, so do NOT default to FAQ accordions or FAQPage schema; recommend structured data "
    "only where the page/entity/content genuinely fits and never to earn rankings/rich-results/AI citations; no "
    "arbitrary word counts or rigid meta lengths. Do NOT output generic advice ('optimize for AI', 'write blogs', "
    "'build backlinks'). Never use em dashes. Return ONLY the JSON."
)


# --------------------------------------------------------------------------- deterministic scoring
_W = {"High": 1.0, "Medium": 0.6, "Low": 0.3}
_EFF_MULT = {"LOW": 1.0, "MEDIUM": 0.85, "HIGH": 0.7}
_SRC_LABEL = {"website audit", "website analysis", "content strategy", "competitor research", "business context"}


def _reinforcement_band(n):
    return "High" if n >= 3 else "Medium" if n == 2 else "Low"


# customer-facing status: internal INSUFFICIENT_EVIDENCE -> "Limited Coverage"
_CUST_STATUS = {"ESTABLISHED": "Established", "PROVISIONAL": "Provisional",
                "INSUFFICIENT_EVIDENCE": "Limited Coverage", "NOT_APPLICABLE": "Not Applicable"}
_CUST_RATING = {"INSUFFICIENT_EVIDENCE": "LIMITED_COVERAGE", "LIMITED_ANALYSIS": "LIMITED_COVERAGE"}
_PROVIDER_TERMS = re.compile(
    r"\b(gpt[-\w.]*|openai|together\s*ai|togetherai|minimax|deepseek|qwen|llm|large language model|"
    r"chain[- ]of[- ]thought|pageknowledge|the model|the ai model|ai model|ai engine|ai parsing)\b", re.I)


def _scrub(obj):
    """Recursively clean customer-facing strings: no em/en dashes, arrows, smart quotes, raw \\u escapes,
    or provider/model terminology."""
    if isinstance(obj, str):
        s = obj
        for esc, ch in (("\\u2014", ", "), ("\\u2013", "-"), ("\\u2019", "'"), ("\\u201c", '"'),
                        ("\\u201d", '"'), ("\\u2192", " to "), ("\\u2026", "..."), ("\\u00b7", "-")):
            s = s.replace(esc, ch)
        s = (s.replace("\u2014", ", ").replace("\u2013", "-").replace("\u2011", "-")
              .replace("\u2192", " to ").replace("\u2026", "...").replace("\u00b7", "-")
              .replace("\u2018", "'").replace("\u2019", "'").replace("\u201c", '"').replace("\u201d", '"'))
        s = _PROVIDER_TERMS.sub("OmniSearchIQ Intelligence", s)
        # soften banned arbitrary SEO rules (rigid meta length / word-count minimums)
        s = re.sub(r"\(?\s*1[45]0\s*(?:-|to|\u2013)\s*1[56]0\s*(?:char(?:acter)?s?)?\s*\)?", "an appropriate length", s, flags=re.I)
        s = re.sub(r"\b\d{2,3}\s*[-\u2013]?\s*\d{0,3}\s*words?\s+(?:below|under|after)\b", "sufficient supporting copy", s, flags=re.I)
        s = re.sub(r"\s+([,.;:!?])", r"\1", s)
        s = re.sub(r"[ \t]{2,}", " ", s)
        return s.strip()
    if isinstance(obj, list):
        return [_scrub(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _scrub(v) for k, v in obj.items()}
    return obj


def _opportunity_score(it, reinforcement_n):
    biz = _W.get(it.get("business_relevance"), 0.6)
    imp = _W.get(it.get("search_impact"), 0.6)
    rein = _W.get(_reinforcement_band(reinforcement_n), 0.3)
    jrn = _W.get(it.get("journey_importance"), 0.6)
    conv = _W.get(it.get("conversion_importance"), 0.6)
    cov = _W.get(it.get("coverage_gap"), 0.6)
    comp = _W.get(it.get("competitive_relevance"), 0.3)
    conf = _W.get(it.get("confidence"), 0.6)
    dep = _W.get(it.get("dependency_importance"), 0.3)
    eff = _EFF_MULT.get(it.get("effort"), 0.85)
    parts = {"business_relevance": round(biz * 22, 1), "search_impact": round(imp * 15, 1),
             "cross_source_reinforcement": round(rein * 12, 1), "journey_importance": round(jrn * 10, 1),
             "conversion_importance": round(conv * 10, 1), "coverage_gap": round(cov * 10, 1),
             "competitive_relevance": round(comp * 8, 1), "confidence": round(conf * 8, 1),
             "dependency_importance": round(dep * 5, 1)}
    score = max(0, min(100, round(sum(parts.values()) * eff)))
    return score, {**parts, "effort_multiplier": eff}


def _priority(it, score):
    if it.get("blocking") and it.get("execution_type") == "FOUNDATIONAL" and \
            it.get("dependency_importance") == "High" and score >= 68:
        return "CRITICAL"
    return "HIGH" if score >= 60 else "MEDIUM" if score >= 40 else "LOW"


def _dedupe(initiatives):
    """Merge semantically near-duplicate initiatives; accumulate reinforcement sources."""
    kept = []
    for it in initiatives:
        sig = _tok(it.get("title", "")) | _tok(it.get("target_topic", ""))
        merged = False
        for k in kept:
            ksig = _tok(k.get("title", "")) | _tok(k.get("target_topic", ""))
            if sig and ksig and k.get("category") == it.get("category"):
                j = len(sig & ksig) / max(1, len(sig | ksig))
                if j >= 0.6:
                    srcs = set(k.get("evidence_sources", [])) | set(it.get("evidence_sources", [])) | \
                        set(k.get("supporting_sources", [])) | set(it.get("supporting_sources", []))
                    k["evidence_sources"] = sorted(srcs)
                    k["_merged_count"] = k.get("_merged_count", 1) + 1
                    merged = True
                    break
        if not merged:
            it["_merged_count"] = 1
            it["evidence_sources"] = sorted(set(it.get("evidence_sources", [])) | set(it.get("supporting_sources", [])))
            kept.append(it)
    return kept


def _finalize(a, b, signals):
    order = {"CRITICAL": 3, "HIGH": 2, "MEDIUM": 1, "LOW": 0}
    inits = _dedupe(b.get("initiatives", []))
    for it in inits:
        n_src = len(set(it.get("evidence_sources", [])))
        rein = max(n_src, it.get("_merged_count", 1))
        it["reinforcement_count"] = rein
        it["supported_by_multiple"] = rein >= 2
        score, comp = _opportunity_score(it, rein)
        it["opportunity_score"] = score
        it["score_components"] = comp
        it["priority"] = _priority(it, score)
        it["quick_win"] = (it.get("execution_type") == "QUICK_WIN" or
                           (it.get("effort") == "LOW" and it.get("impact") in ("VERY_HIGH", "HIGH")
                            and it.get("confidence") in ("High", "Medium")
                            and not any(d.get("type") == "HARD" for d in it.get("dependencies", []))))
        it.pop("_merged_count", None)
    inits.sort(key=lambda x: (-order[x["priority"]], -x["opportunity_score"]))
    for i, it in enumerate(inits):
        it["initiative_id"] = f"init-{i+1:03d}"

    quick_wins = [it for it in inits if it["quick_win"]][:8]
    top5 = sorted(inits, key=lambda x: (-order[x["priority"]], -x["opportunity_score"]))[:5]

    # roadmap buckets straight from timing, foundations first within a bucket
    roadmap = {"days_1_30": [], "days_31_60": [], "days_61_90": []}
    exec_rank = {"FOUNDATIONAL": 0, "QUICK_WIN": 1, "GROWTH": 2, "OPTIMIZATION": 3, "AUTHORITY": 4}
    for it in inits:
        roadmap.setdefault(it.get("timing", "days_31_60"), roadmap["days_31_60"]).append(it["initiative_id"])
    # ensure day1-30 leads with blockers/quick wins
    for bucket in roadmap.values():
        bucket.sort(key=lambda iid: exec_rank.get(next((x["execution_type"] for x in inits if x["initiative_id"] == iid), "GROWTH"), 2))

    # master checklist: AI checks + fold deterministic PASSED signals for strong dimensions
    checklist = b.get("checklist", [])
    _CHK_CAT = {"Technical SEO": "Technical", "Structured Data": "Technical", "On-Page SEO": "On-Page",
                "Internal Linking": "On-Page", "Entity Clarity": "On-Page", "Content": "Content",
                "Semantic SEO": "Content", "Topical Authority": "Content", "Trust & Expertise": "Content",
                "AEO": "AEO", "GEO": "GEO", "AI Readiness": "GEO"}
    for c in signals["category_scores_full"]:
        if (c.get("score") or 0) >= 80 and c.get("score_status") == "ESTABLISHED":
            checklist.append({
                "check": f"{c['category']} foundation is strong within analyzed pages",
                "category": _CHK_CAT.get(c["category"], "Technical"), "subcategory": c["category"],
                "status": "PASSED", "priority": "NONE", "impact": "MEDIUM",
                "evidence": f"Deterministic score {c.get('score')} across {c.get('pages_with_data', 0)} analyzed pages.",
                "what_we_found": f"{c['category']} scored {c.get('score')} with {c.get('positive_pages', 0)} strong pages.",
                "why_it_matters": "Healthy areas are monitored, not reworked.",
                "recommended_action": "Maintain and monitor on the next re-analysis.",
                "affected_pages": [], "effort": "LOW", "owner": "SEO",
                "first_step": "No action required now.", "verification": "Re-analysis comparison.",
                "confidence": c.get("confidence", "High") if isinstance(c.get("confidence"), str) else "High"})
    for i, c in enumerate(checklist):
        c["check_id"] = f"chk-{i+1:03d}"
    counts = defaultdict(int)
    per_cat = defaultdict(lambda: defaultdict(int))
    for c in checklist:
        counts[c.get("status", "NEEDS_ATTENTION")] += 1
        per_cat[c.get("category")][c.get("status", "NEEDS_ATTENTION")] += 1

    # advanced opportunities ("things standard audits miss")
    advanced = b.get("advanced_opportunities", [])
    a_order = {"CRITICAL": 3, "HIGH": 2, "MEDIUM": 1, "LOW": 0}
    advanced.sort(key=lambda x: -a_order.get(x.get("priority"), 1))
    for i, ao in enumerate(advanced):
        ao["advanced_id"] = f"adv-{i+1:03d}"

    # dimensions keyed for tab mapping + approved deterministic numbers + customer status + check counts
    score_by_dim = {c["category"]: c for c in signals["category_scores_full"]}
    _DIM_CHK = {"Technical SEO": "Technical", "Structured Data": "Technical", "On-Page SEO": "On-Page",
                "Internal Linking": "On-Page", "Entity Clarity": "On-Page", "Content": "Content",
                "Semantic SEO": "Content", "Topical Authority": "Content", "Trust & Expertise": "Content",
                "AEO": "AEO", "GEO": "GEO", "AI Readiness": "GEO"}
    dims = []
    for d in a.get("dimensions", []):
        sc = score_by_dim.get(d["dimension"], {})
        st = sc.get("score_status")
        rating = d.get("rating")
        # keep rating consistent with a recalculated/established numeric score
        if sc.get("score") is not None and (rating in ("INSUFFICIENT_EVIDENCE", "LIMITED_ANALYSIS") or st == "ESTABLISHED"):
            n = sc["score"]
            rating = ("EXCELLENT" if n >= 90 else "STRONG" if n >= 80 else "ADEQUATE" if n >= 68
                      else "WEAK" if n >= 50 else "POOR")
        cc = dict(per_cat.get(_DIM_CHK.get(d["dimension"], ""), {}))
        applicable = sum(cc.values())
        dims.append({**d, "tab": DIM_TAB.get(d["dimension"], "content"),
                     "rating": _CUST_RATING.get(rating, rating),
                     "score": sc.get("score"), "score_status": st,
                     "status_label": _CUST_STATUS.get(st, st),
                     "coverage": sc.get("analysis_coverage"), "confidence_score": sc.get("confidence"),
                     "check_summary": {"applicable": applicable, "passed": cc.get("PASSED", 0),
                                       "needs_attention": cc.get("NEEDS_ATTENTION", 0),
                                       "high_priority": cc.get("HIGH_PRIORITY", 0),
                                       "external_data_required": cc.get("EXTERNAL_DATA_REQUIRED", 0)}})

    result = {
        "executive_summary": a.get("executive_summary"),
        "dimensions": dims,
        "pillars": a.get("pillars", []),
        "off_page": a.get("off_page", {}),
        "deprioritize": a.get("deprioritize", []),
        "initiatives": inits,
        "advanced_opportunities": advanced,
        "top_priorities": [it["initiative_id"] for it in top5],
        "quick_wins": [it["initiative_id"] for it in quick_wins],
        "roadmap": roadmap,
        "checklist": checklist,
        "checklist_counts": dict(counts),
        "opportunity_score_formula": ("business_relevance*22 + search_impact*15 + reinforcement*12 + journey*10 "
                                      "+ conversion*10 + coverage_gap*10 + competitive*8 + confidence*8 "
                                      "+ dependency*5, scaled by effort multiplier"),
    }
    return _scrub(result)


def _context_hash(payload):
    return hashlib.md5((str(payload) + SEO_VERSION + _ai.PROMPT_VERSION).encode()).hexdigest()


async def _set_progress(sid, pct, msg):
    try:
        await get_db()[COL].update_one({"id": sid}, {"$set": {"progress_percent": pct,
            "progress_message": msg, "updated_at": _now()}})
    except Exception:  # noqa: BLE001
        pass


# --------------------------------------------------------------------------- generate
async def generate(strategy_doc, force=False):
    if strategy_doc.get("mode") in ("new_website", "new_product"):
        return await _generate_planning(strategy_doc, force=force)
    db = get_db()
    audit_id = strategy_doc.get("audit_id")
    website_id = strategy_doc.get("website_id")
    ctx = strategy_doc.get("business_context") or {}

    sources = await resolve_sources(audit_id, website_id)
    availability = source_availability(sources, ctx)
    signals = build_signals(sources, ctx)
    await _set_progress(strategy_doc["id"], 22, "Understanding your search structure")
    signals["category_scores_full"] = sources["scores"].get("categories", [])
    # Phase 1.2: consume persisted per-page deep intelligence -> recalculated coverage + scores
    try:
        from . import page_intelligence as _pi
        agg = await _pi.aggregate(audit_id)
    except Exception:  # noqa: BLE001
        agg = None
    if agg and agg.get("pages_analyzed"):
        recalced = agg.get("recalculated_categories", {})
        merged = []
        for c in signals["category_scores_full"]:
            r = recalced.get(c.get("category"))
            if r and r.get("score") is not None:
                c = {**c, "score": r["score"], "score_status": r["score_status"],
                     "analysis_coverage": r["analysis_coverage"], "confidence": r["confidence"],
                     "pages_with_data": r.get("pages_with_data"), "recalculated": True}
            merged.append(c)
        signals["category_scores_full"] = merged
        signals["page_intelligence"] = {"pages_analyzed": agg["pages_analyzed"],
                                        "eligible_pages": agg.get("eligible_pages"),
                                        "representative": agg.get("representative"),
                                        "dim_coverage": agg["dim_coverage"]}

    chash = _context_hash({"sig": signals, "ctx": ctx})
    if not force and strategy_doc.get("context_hash") == chash and strategy_doc.get("strategy"):
        return strategy_doc["strategy"], True, 0

    sig_for_ai = {k: v for k, v in signals.items() if k != "category_scores_full"}
    base = (f"BUSINESS CONTEXT (may be partial):\n{ctx}\n\n"
            f"PERSISTED OMNISEARCHIQ INTELLIGENCE (already analyzed - do NOT ask to recrawl):\n{sig_for_ai}\n\n")

    user_a = base + ("Produce the DIAGNOSIS layer: executive_summary (6 fields), a rating+reasoning for EACH of the "
                     "12 dimensions, 3-6 strategic pillars, the off_page readiness + business-fit opportunities, and "
                     "0-5 deprioritize items. Qualitative only - no numbers.")
    await _set_progress(strategy_doc["id"], 34, "Evaluating technical, on-page and content signals")
    res_a = await _ai.chat_json(_SYS_A, user_a, SCHEMA_A, schema_name="seo_strategy_diagnosis", max_tokens=14000)
    meta_a = res_a.pop("_meta", {})

    dims_summary = [{"dimension": d["dimension"], "rating": d["rating"]} for d in res_a.get("dimensions", [])]
    user_b = base + (f"Your diagnosis ratings:\n{dims_summary}\n\n"
                     "Produce the EXECUTION layer: 10-16 connected strategic initiatives (deduplicated, cross-source "
                     "reinforced, with honest bands, dependencies, timing, acceptance_criteria and verification_method), "
                     "3-7 ADVANCED OPPORTUNITIES (non-obvious, site-specific things standard audits miss), and a "
                     "comprehensive master checklist of 18-28 specific checks spanning Technical, On-Page, Content, "
                     "Off-Page, AEO and GEO (at least 2 per category, and mark healthy checks PASSED). One initiative "
                     "per underlying problem; list every supporting source; everything must cite a specific page/topic.")
    await _set_progress(strategy_doc["id"], 60, "Identifying priorities and quick wins")
    res_b = await _ai.chat_json(_SYS_B, user_b, SCHEMA_B, schema_name="seo_strategy_execution", max_tokens=22000)
    meta_b = res_b.pop("_meta", {})
    await _set_progress(strategy_doc["id"], 88, "Building your 90-day roadmap and checklist")

    strategy = _finalize(res_a, res_b, signals)
    strategy["scope"] = strategy_doc.get("scope", "Existing Website")
    strategy["mode"] = strategy_doc.get("mode", "existing")
    strategy["overall"] = {
        "search_presence_score": sources["scores"].get("search_presence_score"),
        "score_status": sources["scores"].get("score_status"),
        "status_label": _CUST_STATUS.get(sources["scores"].get("score_status"), sources["scores"].get("score_status")),
        "score_label": sources["scores"].get("score_label"),
        "analysis_coverage": sources["scores"].get("analysis_coverage"),
        "confidence": sources["scores"].get("confidence"),
    }
    strategy["category_scores"] = signals["category_scores_full"]
    strategy["page_intel_summary"] = signals.get("page_intelligence")
    strategy["source_availability"] = availability
    strategy["page_inventory"] = page_inventory(sources)
    strategy["source_versions"] = {"website_audit": sources.get("site_scores_version"),
                                   "content_strategy": (sources.get("content_strategy") or {}).get("version"),
                                   "competitor_research": (sources.get("competitor_research") or {}).get("version"),
                                   "seo_version": SEO_VERSION, "prompt_version": _ai.PROMPT_VERSION}

    await db[COL].update_one({"id": strategy_doc["id"]},
        {"$set": {"strategy": strategy, "context_hash": chash, "generated_at": _now(),
                  "seo_version": SEO_VERSION, "status": "generated", "progress_percent": 100, "progress_message": "Strategy complete",
                  "_ai_meta": {"diagnosis": meta_a, "execution": meta_b}, "updated_at": _now()}})
    return strategy, False, 2


# --------------------------------------------------------------------------- planning modes (Phase 2)
_SYS_PLAN = (
    "You are OmniSearchIQ Search Intelligence creating a PRE-LAUNCH / LAUNCH SEO strategy from business context only "
    "(the website or offering may not exist yet). AEO = Answer Engine Optimization. GEO = Generative Engine "
    "Optimization (AI answer-engine readiness via entity clarity, fact structure, first-party evidence, definitions, "
    "extractable answers) and NEVER geographic/local SEO. There is NO crawl and NO audit: do NOT invent audit scores, "
    "rankings, traffic, search volume, difficulty, backlinks or AI citations. Use PLANNING states for dimensions: "
    "PLANNED, RECOMMENDED, REQUIRED_BEFORE_LAUNCH, REQUIRED_AFTER_LAUNCH, NOT_YET_VERIFIABLE, NOT_APPLICABLE. "
    "Everything must be specific to the supplied business/offering (never generic). Safeguards: never recommend FAQ "
    "accordions or FAQPage/LocalBusiness schema by default; recommend structured data only where the page/entity "
    "genuinely fits and never to earn rankings/rich-results/AI citations; no arbitrary word counts or rigid meta "
    "lengths; no unsupported outcome promises (use 'designed to strengthen', 'creates a stronger foundation'). "
    "Never use em dashes. Return ONLY the JSON."
)


async def _generate_planning(strategy_doc, force=False):
    db = get_db()
    ctx = strategy_doc.get("business_context") or {}
    mode = strategy_doc["mode"]
    # optional connected website intelligence (new_product only) - read-only, no rerun
    connected = None
    if strategy_doc.get("website_id") and strategy_doc.get("audit_id"):
        src = await resolve_sources(strategy_doc["audit_id"], strategy_doc["website_id"])
        si = (src.get("site_intelligence") or {})
        connected = {"domain": strategy_doc.get("website_domain"),
                     "clusters": [c.get("label") for c in (si.get("clusters") or [])][:12],
                     "topic_gaps": (si.get("topic_gaps") or [])[:8],
                     "categories": [{"category": c.get("category"), "score": c.get("score")}
                                    for c in (src.get("scores") or {}).get("categories", [])]}
    chash = _context_hash({"ctx": ctx, "mode": mode, "connected": connected})
    if not force and strategy_doc.get("context_hash") == chash and strategy_doc.get("strategy"):
        return strategy_doc["strategy"], True, 0

    kind = ("a NEW / UPCOMING WEBSITE (pre-launch)" if mode == "new_website"
            else "a NEW PRODUCT / SERVICE launch")
    base = (f"STRATEGY TYPE: {kind}.\nBUSINESS CONTEXT (may be partial):\n{ctx}\n\n"
            + (f"CONNECTED ANALYZED WEBSITE (reuse; do NOT recrawl):\n{connected}\n\n" if connected else
               "No existing website is connected; produce a standalone launch strategy.\n\n"))
    integ = ("Recommend how to integrate the new offering into the existing site architecture (primary destination "
             "page, supporting pages, topic cluster, internal linking into existing clusters). " if connected else
             "Produce a standalone launch plan (primary destination, supporting pages, topic cluster). ")

    user_a = base + ("Produce the DIAGNOSIS/PLANNING layer: executive_summary (6 fields framed for launch: current "
                     "position=readiness, biggest constraint, biggest opportunity, strategic focus, first priority, "
                     "90-day outcome), a PLANNING rating+reasoning for EACH of the 12 dimensions (use PLANNED/"
                     "RECOMMENDED/REQUIRED_BEFORE_LAUNCH states, NOT audit scores), 3-6 strategic pillars, the "
                     "off_page LAUNCH readiness + business-fit opportunities, and 0-5 deprioritize items.")
    await _set_progress(strategy_doc["id"], 30, "Planning website architecture and content framework")
    res_a = await _ai.chat_json(_SYS_PLAN, user_a, SCHEMA_A, schema_name="seo_strategy_plan_diag", max_tokens=13000)
    meta_a = res_a.pop("_meta", {})

    user_b = base + integ + ("Produce the EXECUTION layer: 10-16 connected launch initiatives (technical foundation, "
             "architecture, URL/navigation, robots/sitemap/canonical/schema planning, on-page framework, content "
             "clusters, commercial + supporting pages, internal linking, AEO, GEO, entity, trust foundation, off-page "
             "launch) with dependencies, timing (days_1_30/31_60/61_90), acceptance_criteria and verification_method; "
             "3-7 advanced opportunities; and a master checklist of 18-28 checks across Technical, On-Page, Content, "
             "Off-Page, AEO, GEO using PLANNED/RECOMMENDED statuses (this is pre-launch, so use PLANNED not PASSED). "
             "Everything specific to the offering; one initiative per underlying need.")
    await _set_progress(strategy_doc["id"], 62, "Building priorities and 90-day roadmap")
    res_b = await _ai.chat_json(_SYS_PLAN, user_b, SCHEMA_B, schema_name="seo_strategy_plan_exec", max_tokens=22000)
    meta_b = res_b.pop("_meta", {})

    signals = {"category_scores_full": []}
    strategy = _finalize(res_a, res_b, signals)
    strategy["scope"] = strategy_doc.get("scope")
    strategy["mode"] = mode
    strategy["planning_mode"] = True
    strategy["overall"] = {"planning_readiness": True, "search_presence_score": None,
                           "score_status": "PLANNING", "status_label": "Planning Readiness",
                           "score_label": "Pre-Launch Plan", "analysis_coverage": None, "confidence": None}
    strategy["category_scores"] = []
    strategy["source_availability"] = {"business_context": {"state": "Included"},
                                       "connected_website": {"state": "Included" if connected else "Not connected"}}
    strategy["source_versions"] = {"seo_version": SEO_VERSION, "prompt_version": _ai.PROMPT_VERSION}
    await db[COL].update_one({"id": strategy_doc["id"]},
        {"$set": {"strategy": strategy, "context_hash": chash, "generated_at": _now(),
                  "seo_version": SEO_VERSION, "status": "generated", "progress_percent": 100, "progress_message": "Strategy complete",
                  "_ai_meta": {"diagnosis": meta_a, "execution": meta_b}, "updated_at": _now()}})
    return strategy, False, 2
