"""Deterministic, auditable scoring for OmniSearchIQ (Phase 3-5 correction).

Prevalence-based penalties (no page-count dilution), per-category auditability,
severity caps, coverage + confidence, and full "why this score" reconciliation.
Categories with no eligible checks are NEVER scored 100 — they are `not_analyzed`
and excluded from the Search Presence weighting. NO LLM.
"""
from collections import defaultdict

from .rulebook import CATEGORY_META, SEV_BASE, RULE_META, SITEWIDE_RULES

SCORING_VERSION = "2.0"


def _impact_label(sev):
    return {"Critical": "High", "High": "High", "Medium": "Medium",
            "Low": "Low", "Opportunity": "Low"}.get(sev, "Medium")


def compute_scores(all_issues, eligible_pages, targeted_pages):
    """all_issues: every issue doc for the audit (any status). Returns summary dict."""
    active = [i for i in all_issues if i.get("status") not in ("fixed", "ignored")]

    by_cat_rule = defaultdict(list)
    for i in active:
        by_cat_rule[(i["category"], i["rule_id"])].append(i)

    scorecards = {}
    for cat, meta in CATEGORY_META.items():
        # eligible rules for this category = every rule registered for it (whether or
        # not it fired). This is what makes a genuine 100 distinct from "not analysed".
        elig_rule_ids = [rid for rid, c in _STATIC_RULE_CAT.items() if c == cat]
        eligible_rules = len(elig_rule_ids)
        failed = [(rid, by_cat_rule[(cat, rid)]) for rid in elig_rule_ids
                  if by_cat_rule.get((cat, rid))]

        penalty = 0.0
        breakdown = []
        has_crit = has_high = False
        for rid, occs in failed:
            sev = occs[0]["severity"]
            if sev == "Critical":
                has_crit = True
            elif sev == "High":
                has_high = True
            affected = len({o["url"] for o in occs})
            if rid in SITEWIDE_RULES:
                prevalence = 1.0
            else:
                prevalence = min(1.0, affected / max(1, eligible_pages))
            avg_imp = sum(o.get("importance", 0) for o in occs) / max(1, len(occs))
            imp_factor = max(0.7, min(1.3, 0.7 + 0.6 * avg_imp / 100))
            pts = SEV_BASE.get(sev, 2) * (0.3 + 0.7 * prevalence) * imp_factor
            penalty += pts
            breakdown.append({"rule_id": rid, "name": occs[0]["name"], "severity": sev,
                              "affected_pages": affected, "points": round(pts, 1)})
        penalty = min(100.0, penalty)

        # severity ceilings: a live Critical/High cannot sit next to a near-perfect score
        cap = 100
        if has_crit:
            cap = 72
        elif has_high:
            cap = 88
        raw = 100 - penalty
        score = int(max(0, min(raw, cap)))

        if eligible_pages == 0 or eligible_rules == 0:
            status, score = "not_analyzed", None
        elif eligible_pages < 3:
            status = "insufficient_data"
        else:
            status = "complete"

        scorecards[cat] = {
            "label": meta["label"], "weight": meta["weight"], "tab": meta["tab"],
            "score": score, "status": status, "penalty": round(penalty, 1),
            "eligible_rules": eligible_rules, "failed_rules": len(failed),
            "passed_rules": max(0, eligible_rules - len(failed)),
            "eligible_pages": eligible_pages, "analyzed_pages": eligible_pages,
            "has_critical": has_crit, "has_high": has_high,
            "cap_applied": (cap if cap < 100 else None),
            "breakdown": sorted(breakdown, key=lambda x: -x["points"])[:8],
        }

    weights = {c: CATEGORY_META[c]["weight"] for c in CATEGORY_META}
    scored = {c: v for c, v in scorecards.items() if v["score"] is not None}
    tw = sum(weights[c] for c in scored) or 1
    sp = round(sum(scorecards[c]["score"] * weights[c] for c in scored) / tw) if scored else None

    coverage = round(100 * eligible_pages / max(1, targeted_pages))
    coverage = max(0, min(100, coverage))
    confidence = ("Complete Analysis" if coverage >= 85 and eligible_pages >= 10 else
                  "Partial Analysis" if coverage >= 50 else
                  "Limited Analysis" if coverage >= 20 else "Insufficient Data")

    counts = {
        "total": len(active),
        "critical": sum(1 for i in active if i["severity"] == "Critical"),
        "high": sum(1 for i in active if i["severity"] == "High"),
        "medium": sum(1 for i in active if i["severity"] == "Medium"),
        "low": sum(1 for i in active if i["severity"] == "Low"),
        "opportunity": sum(1 for i in active if i["severity"] == "Opportunity"),
        "fixed": sum(1 for i in all_issues if i.get("status") == "fixed"),
        "recurring": sum(1 for i in all_issues if i.get("status") == "recurring"),
        "new": sum(1 for i in all_issues if i.get("status") == "new"),
    }

    return {
        "search_presence_score": sp,
        "category_scores": {c: v["score"] for c, v in scorecards.items()},
        "category_scorecards": scorecards,
        "issue_counts": counts,
        "analysis_coverage": coverage,
        "confidence": confidence,
        "provisional": coverage < 50,
        "eligible_pages": eligible_pages,
        "targeted_pages": targeted_pages,
        "scoring_version": SCORING_VERSION,
    }


# static rule_id -> category (mirrors analysis.py + intelligence.py registries so
# eligible-rule counts are correct even when a rule has zero active occurrences)
_STATIC_RULE_CAT = {
    "TECH-001": "technical", "TECH-003": "technical", "TECH-004": "technical",
    "TECH-005": "technical", "TECH-007": "technical", "TECH-009": "technical",
    "TECH-012": "technical", "TECH-014": "technical", "TECH-023": "technical",
    "TECH-025": "technical", "TECH-028": "technical", "TECH-031": "technical",
    "TECH-002": "technical",
    "ONPAGE-001": "on_page", "ONPAGE-002": "on_page", "ONPAGE-003": "on_page",
    "ONPAGE-004": "on_page", "ONPAGE-005": "on_page", "ONPAGE-007": "on_page",
    "ONPAGE-008": "on_page", "ONPAGE-010": "on_page", "ONPAGE-012": "on_page",
    "ONPAGE-016": "on_page",
    "CONTENT-001": "content", "CONTENT-002": "content", "CONTENT-003": "content",
    "IMAGE-002": "images", "IMAGE-008": "images",
    "LINK-001": "internal_linking", "LINK-006": "internal_linking",
    "SCHEMA-001": "structured_data", "SCHEMA-003": "structured_data",
    "TRUST-001": "trust", "TRUST-002": "trust",
    "AEO-002": "aeo", "AEO-012": "aeo", "AEO-016": "aeo", "AEO-007": "aeo",
    "AEO-Q1": "aeo", "AEO-Q2": "aeo",
    "GEO-001": "geo", "GEO-002": "geo", "GEO-011": "geo", "GEO-016": "geo",
    "GEO-S1": "geo", "GEO-S2": "geo", "GEO-S3": "geo", "FACT-1": "geo",
    "TPL-1": "content", "LINK-CTX": "internal_linking",
    "AIR-001": "ai_readiness", "AIR-002": "ai_readiness", "AIR-012": "ai_readiness",
    "SEM-001": "semantic_seo", "SEM-002": "semantic_seo", "SEM-005": "semantic_seo",
    "SEM-010": "semantic_seo",
    "ENTITY-001": "entity_clarity", "ENTITY-008": "entity_clarity",
    "TOPIC-001": "topical_authority", "TOPIC-009": "topical_authority",
    "TOPIC-012": "topical_authority",
}
