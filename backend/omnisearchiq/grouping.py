"""Issue Group + Occurrence builder for OmniSearchIQ.

Collapses raw per-URL osq_issues into ONE authoritative group per rule (with
nested clusters for duplicate-value rules and broken links), attaches the
human-friendly content library, and persists to osq_issue_groups. Category tabs
are just filtered views of these groups. NO LLM.
"""
import uuid
from collections import defaultdict
from datetime import datetime, timezone

from .config import get_db
from .rulebook import (RULE_META, DUPLICATE_RULES, rule_tab, occurrence_count_for)


def _now():
    return datetime.now(timezone.utc).isoformat()


def _impact(sev, occs):
    imp = max((o.get("importance", 0) for o in occs), default=0)
    if sev in ("Critical", "High") or imp >= 60:
        return "High"
    if sev in ("Medium",):
        return "Medium"
    return "Low"


def _occ(o):
    return {
        "url": o["url"], "page_id": o.get("page_id"),
        "status": o.get("status", "open"), "evidence": o.get("evidence", {}),
        "first_detected": o.get("first_detected"), "last_detected": o.get("last_detected"),
        "fixed_date": o.get("fixed_date"),
    }


def _dup_clusters(rule_id, active):
    key = DUPLICATE_RULES[rule_id]
    buckets = defaultdict(list)
    for o in active:
        ev = o.get("evidence") or {}
        val = ev.get(key) or ev.get("duplicate_title") or ev.get("duplicate_meta") or ev.get("duplicate_h1") or "(shared value)"
        buckets[str(val)].append(o["url"])
    clusters = [{"value": v, "affected_pages": sorted(set(urls)), "affected_page_count": len(set(urls))}
                for v, urls in buckets.items() if len(set(urls)) > 1]
    return sorted(clusters, key=lambda c: -c["affected_page_count"])


def _brokenlink_clusters(active):
    buckets = defaultdict(list)
    for o in active:
        ev = o.get("evidence") or {}
        dest = ev.get("broken_target") or "(unknown destination)"
        buckets[dest].append({"source": o["url"], "status": ev.get("target_status")})
    clusters = [{"destination": d, "sources": s, "source_count": len(s),
                 "http_status": (s[0].get("status") if s else None)}
                for d, s in buckets.items()]
    return sorted(clusters, key=lambda c: -c["source_count"])


def _what_we_found(rule_id, name, affected_pages, occ_count, clusters):
    if rule_id in DUPLICATE_RULES and clusters:
        return (f"{len(clusters)} duplicate group(s) affecting {affected_pages} page(s).")
    if rule_id == "TECH-002" and clusters:
        return (f"{len(clusters)} broken destination(s) linked from {affected_pages} page(s).")
    if occ_count > affected_pages:
        return f"{occ_count} occurrences across {affected_pages} page(s)."
    return f"{affected_pages} page(s) affected."


def _qmetric(rule_id, ev):
    """Quality metric for a finding (higher = better) — used for 'Improved' diffing."""
    if rule_id == "AEO-Q1":
        return 0 if ev.get("no_definition") else ev.get("aeo_answer_quality")
    if rule_id == "GEO-S2":
        return ev.get("unique_value")
    if rule_id == "TPL-1":
        tr = ev.get("template_ratio")
        return (100 - tr) if tr is not None else None
    return None


async def build_issue_groups(audit_id):
    db = get_db()
    audit = await db.osq_audits.find_one({"id": audit_id})
    if not audit:
        return []
    issues = await db.osq_issues.find({"audit_id": audit_id}).to_list(50000)

    # previous completed audit → quality metric map for "Improved" diffing
    prev_map = {}
    prev = await db.osq_audits.find_one(
        {"website_id": audit["website_id"], "analyzed": True,
         "sequence": {"$lt": audit.get("sequence", 1)}}, sort=[("sequence", -1)])
    if prev:
        for it in await db.osq_issues.find({"audit_id": prev["id"]}).to_list(50000):
            mv = _qmetric(it["rule_id"], it.get("evidence") or {})
            if mv is not None:
                prev_map[(it["rule_id"], it["url"])] = mv

    by_rule = defaultdict(list)
    for it in issues:
        by_rule[it["rule_id"]].append(it)

    groups = []
    for rule_id, occs in by_rule.items():
        active = [o for o in occs if o.get("status") not in ("fixed", "ignored")]
        meta = RULE_META.get(rule_id, {})
        sev = occs[0]["severity"]
        cat = occs[0]["category"]
        name = occs[0]["name"]

        if any(o.get("status") == "ignored" for o in occs) and not active:
            status = "ignored"
        elif not active:
            status = "fixed"
        elif any(o.get("status") == "recurring" for o in active):
            status = "recurring"
        else:
            status = "open"

        affected_pages = len({o["url"] for o in active})
        occ_count = sum(occurrence_count_for(rule_id, o) for o in active) or affected_pages

        # "Improved" diffing vs previous audit (quality-based rules)
        improved = 0
        for o in active:
            cur = _qmetric(rule_id, o.get("evidence") or {})
            pm = prev_map.get((rule_id, o["url"]))
            if cur is not None and pm is not None and cur > pm + 5:
                improved += 1
        if improved and status == "open":
            status = "improved"

        clusters = None
        if rule_id in DUPLICATE_RULES:
            clusters = _dup_clusters(rule_id, active)
        elif rule_id == "TECH-002":
            clusters = _brokenlink_clusters(active)

        content = {
            "what_it_means": meta.get("what_it_means", ""),
            "why_it_matters": meta.get("why_it_matters", ""),
            "fix_steps": meta.get("fix_steps", []),
            "verification": (occs[0].get("verification") or ""),
            "what_we_found": _what_we_found(rule_id, name, affected_pages, occ_count, clusters),
        }

        groups.append({
            "id": str(uuid.uuid4()), "audit_id": audit_id, "website_id": audit["website_id"],
            "owner_id": audit["owner_id"], "rule_id": rule_id,
            "rule_version": occs[0].get("rule_version", "1.0"),
            "name": name, "category": cat, "tab": rule_tab(rule_id, cat),
            "subcategory": meta.get("subcategory", ""), "severity": sev,
            "priority": occs[0].get("priority"),
            "recommendation_type": meta.get("recommendation_type", "Direct Fix"),
            "difficulty": meta.get("difficulty", "Moderate"),
            "who_fixes": meta.get("who_fixes", "SEO"),
            "scope": meta.get("scope", "page"),
            "impact": _impact(sev, active or occs), "status": status,
            "improved_count": improved,
            "affected_page_count": affected_pages, "occurrence_count": occ_count,
            "first_detected": min((o.get("first_detected") or "" for o in occs), default=_now()),
            "last_detected": max((o.get("last_detected") or "" for o in occs), default=_now()),
            "cluster_count": (len(clusters) if clusters else 0),
            "clusters": clusters,
            "occurrences": [_occ(o) for o in active][:1000],
            **content,
        })

    await db.osq_issue_groups.delete_many({"audit_id": audit_id})
    if groups:
        await db.osq_issue_groups.insert_many(groups)
    return groups


async def ensure_indexes():
    db = get_db()
    try:
        await db.osq_issues.create_index([("audit_id", 1), ("category", 1)])
        await db.osq_issues.create_index([("audit_id", 1), ("status", 1)])
        await db.osq_issue_groups.create_index([("audit_id", 1), ("tab", 1)])
        await db.osq_issue_groups.create_index([("audit_id", 1), ("category", 1)])
        await db.osq_issue_groups.create_index([("audit_id", 1), ("severity", 1)])
        await db.osq_issue_groups.create_index([("id", 1)])
        await db.osq_audit_pages.create_index([("audit_id", 1), ("crawled", 1), ("status_code", 1)])
        await db.osq_audits.create_index([("website_id", 1), ("sequence", -1)])
    except Exception:
        pass
