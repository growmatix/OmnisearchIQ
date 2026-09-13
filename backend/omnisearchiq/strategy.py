"""Phase 5 deterministic Strategy Intelligence for OmniSearchIQ.

Builds SEO Strategy, Content Strategy, 90-Day Roadmap and Today's Focus ONLY
from real audit findings (Phase 3 issues + Phase 4 intelligence). No LLM, no
external paid APIs, and no fabricated keyword volume/difficulty/CPC.
"""
import logging
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
import uuid

from .config import get_db
from .analysis import SEV_POINTS

logger = logging.getLogger("omnisearchiq.strategy")

CAT_LABEL = {
    "technical": "Technical", "on_page": "On-Page", "content": "Content",
    "internal_linking": "Internal Linking", "structured_data": "Structured Data",
    "trust": "Trust & Expertise", "aeo": "AEO", "geo": "GEO",
    "ai_readiness": "AI Readiness", "semantic_seo": "Semantic SEO",
    "entity_clarity": "Entity Clarity", "topical_authority": "Topical Authority",
    "images": "Images",
}
EFFORT = {"Critical": "High", "High": "Medium", "Medium": "Medium", "Low": "Low", "Opportunity": "Low"}


def _now(): return datetime.now(timezone.utc).isoformat()


def _impact(sev, importance):
    base = SEV_POINTS.get(sev, 1)
    return "High" if base >= 7 or importance >= 60 else "Medium" if base >= 4 else "Low"


def _active(issues):
    return [i for i in issues if i.get("status") not in ("fixed", "ignored")]


def _rank(i):
    return SEV_POINTS.get(i["severity"], 1) * (1 + i.get("importance", 0) / 100)


async def _load(audit_id):
    db = get_db()
    audit = await db.osq_audits.find_one({"id": audit_id})
    issues = _active(await db.osq_issues.find({"audit_id": audit_id}).to_list(20000))
    return db, audit, issues


def todays_focus(issues, limit=5):
    focus = []
    for i in sorted(issues, key=_rank, reverse=True)[:limit]:
        focus.append({
            "issue": i["name"], "rule_id": i["rule_id"], "affected_url": i["url"],
            "why_it_matters": i.get("verification", ""),
            "priority": i.get("priority", "Strategic"),
            "impact": _impact(i["severity"], i.get("importance", 0)),
            "effort": EFFORT.get(i["severity"], "Medium"),
            "suggested_fix": f"Resolve '{i['name']}' on this page and re-audit to verify.",
            "evidence": i.get("evidence", {}),
        })
    return focus


def _cat_strategy(issues, cat):
    ci = [i for i in issues if i["category"] == cat]
    if not ci:
        return {"status": "healthy", "summary": f"No major {CAT_LABEL.get(cat, cat)} issues found.", "actions": []}
    by_rule = Counter(i["name"] for i in ci)
    actions = [{"action": name, "occurrences": n,
                "example_urls": [x["url"] for x in ci if x["name"] == name][:3]}
               for name, n in by_rule.most_common(6)]
    return {"status": "needs_work", "summary": f"{len(ci)} {CAT_LABEL.get(cat, cat)} findings across the site.",
            "actions": actions}


async def generate_seo_strategy(audit_id):
    db, audit, issues = await _load(audit_id)
    if not audit or not audit.get("analysis"):
        return None
    scores = audit["analysis"].get("category_scores", {})
    sp = audit["analysis"].get("search_presence_score")

    strengths = [CAT_LABEL[c] for c, s in scores.items() if s is not None and s >= 75]
    weaknesses = [CAT_LABEL[c] for c, s in scores.items() if s is not None and s <= 55]
    band = ("strong" if (sp or 0) >= 75 else "developing" if (sp or 0) >= 50 else "at-risk")

    top5 = [{"issue": i["name"], "url": i["url"], "priority": i.get("priority"),
             "severity": i["severity"], "category": CAT_LABEL.get(i["category"], i["category"])}
            for i in sorted(issues, key=_rank, reverse=True)[:5]]
    quick_wins = [{"issue": i["name"], "url": i["url"], "effort": "Low"}
                  for i in issues if i["severity"] in ("Opportunity", "Low")][:6]

    # roadmap buckets from real issues
    foundation = [i for i in issues if i["category"] in ("technical", "on_page") and i["severity"] in ("Critical", "High")]
    authority = [i for i in issues if i["category"] in ("content", "structured_data", "internal_linking", "aeo", "geo", "entity_clarity")]
    growth = [i for i in issues if i["category"] in ("topical_authority", "semantic_seo", "ai_readiness")] + \
             [i for i in issues if i["severity"] == "Opportunity"]

    def _tasks(lst, n=8):
        seen, out = set(), []
        for i in sorted(lst, key=_rank, reverse=True):
            if i["name"] in seen:
                continue
            seen.add(i["name"])
            out.append({"task": i["name"], "category": CAT_LABEL.get(i["category"], i["category"]),
                        "example_url": i["url"], "priority": i.get("priority")})
            if len(out) >= n:
                break
        return out

    strategy = {
        "executive_summary": (f"Your Search Presence Score is {sp}/100 ({band}). "
                              f"We identified {len(issues)} active findings. Focus first on "
                              f"{'the critical technical and on-page fixes' if foundation else 'content and authority improvements'}, "
                              "then strengthen topical authority and answer/entity clarity."),
        "current_position": {"search_presence_score": sp, "band": band, "category_scores": scores},
        "strengths": strengths or ["No standout category yet — run improvements to build strengths."],
        "weaknesses": weaknesses or ["No critical weaknesses detected."],
        "top_priorities": top5,
        "quick_wins": quick_wins,
        "technical_strategy": _cat_strategy(issues, "technical"),
        "on_page_strategy": _cat_strategy(issues, "on_page"),
        "content_strategy": _cat_strategy(issues, "content"),
        "aeo_strategy": _cat_strategy(issues, "aeo"),
        "geo_strategy": _cat_strategy(issues, "geo"),
        "topical_authority_strategy": _cat_strategy(issues, "topical_authority"),
        "internal_linking_strategy": _cat_strategy(issues, "internal_linking"),
        "structured_data_strategy": _cat_strategy(issues, "structured_data"),
        "roadmap": {
            "days_1_30_foundation": _tasks(foundation),
            "days_31_60_authority": _tasks(authority),
            "days_61_90_growth": _tasks(growth),
        },
        "todays_focus": todays_focus(issues),
        "derived_from": {"audit_id": audit_id, "issue_count": len(issues)},
        "generated_at": _now(),
        "disclaimer": "Strategy is derived entirely from your website's real audit findings.",
    }
    await db.osq_audits.update_one({"id": audit_id}, {"$set": {"seo_strategy": strategy}})
    logger.info("[strategy] SEO strategy generated audit=%s", audit_id)
    return strategy


def _sem_coverage(m):
    wc = m.get("word_count", 0) or 0
    hs = m.get("headings") or {}
    nh = len((hs.get("h2") or []) + (hs.get("h3") or []))
    q = sum(1 for h in ((hs.get("h2") or []) + (hs.get("h3") or [])) if str(h).strip().endswith("?"))
    score = min(40, wc / 25) + min(20, nh * 3) + min(20, len(m.get("secondary_topics") or []) * 6) + (20 if q else 0)
    return int(min(100, score))


def _dedupe_questions(qs):
    seen, out = set(), []
    for q in qs:
        key = " ".join(sorted(t for t in re.findall(r"[a-z]+", q.lower()) if t not in
                              {"what", "is", "a", "an", "the", "does", "do", "of", "in", "for", "to", "how", "are"}))
        if key and key not in seen:
            seen.add(key)
            out.append(q)
    return out


def _gen_questions(topic, ptype, intent):
    t = topic
    qs = [f"What is {t}?", f"What are the benefits of {t}?", f"Who is {t} for?"]
    if ptype in ("Service", "Service + Location", "Product", "Location") or intent == "Commercial":
        qs += [f"How much does {t} cost?", f"What is included in {t}?", f"How do I get started with {t}?"]
    if ptype == "Comparison" or " vs " in t.lower():
        qs += [f"Which is better in {t}?", f"What is the difference in {t}?"]
    if ptype in ("Guide", "Article", "List"):
        qs += [f"How does {t} work?", f"What should I consider for {t}?"]
    return qs[:6]


async def generate_content_strategy(audit_id):
    db, audit, issues = await _load(audit_id)
    if not audit:
        return None
    intel = audit.get("intelligence") or {}
    tmap = intel.get("topic_map") or {}
    ownership = intel.get("topic_ownership") or []
    primary = intel.get("primary_topics") or {}
    quality = intel.get("analysis_quality") or {"state": "Reliable", "flags": []}

    # per-url issue categories
    url_cats = defaultdict(set)
    for i in issues:
        url_cats[i["url"]].add(i["category"])

    # ---- Existing content (strategic) ----
    existing = []
    for u, m in primary.items():
        cats = url_cats.get(u, set())
        cov = _sem_coverage(m)
        wc = m.get("word_count", 0) or 0
        if wc < 150:
            action, reason = "Expand", "Very little content for the topic."
        elif "content" in cats and any(i["rule_id"] == "CONTENT-003" for i in issues if i["url"] == u):
            action, reason = "Consolidate / Review", "Overlaps heavily with another page."
        elif cov < 55:
            action, reason = "Improve", "Limited depth and supporting concepts."
        elif cov < 72:
            action, reason = "Refresh", "Solid base but missing questions or structure."
        else:
            action, reason = "Keep", "Well-covered for its topic."
        existing.append({
            "url": u, "page_type": m.get("content_type"), "primary_topic": m.get("detected_primary_topic"),
            "purpose": m.get("purpose"), "purpose_secondary": m.get("purpose_secondary"),
            "secondary_topics": m.get("secondary_topics", []), "intent": m.get("intent"),
            "cluster": (m.get("detected_primary_topic") or "").split(" in ")[0],
            "semantic_coverage": cov, "confidence": m.get("confidence"),
            "seo": "on_page" not in cats, "aeo": "aeo" not in cats, "geo": "geo" not in cats,
            "recommended_action": action, "reason": reason,
            "priority": ("High Priority" if action in ("Expand", "Improve") and m.get("importance", 0) >= 40
                         else "Strategic Expansion" if action in ("Expand", "Improve") else "Maintenance"),
        })
    existing.sort(key=lambda x: -(1 if x["recommended_action"] in ("Expand", "Improve") else 0))

    # ---- Clusters (topical authority) ----
    def _pages_of(us):
        return [primary[u] for u in us if u in primary]
    clusters = []
    for t in ownership:
        us = t["relevant_pages"]
        pm = _pages_of(us)
        types = Counter(x.get("content_type") for x in pm)
        pillar = max(us, key=lambda u: primary.get(u, {}).get("importance", 0)) if us else None
        clusters.append({
            "cluster": t["topic"], "coverage_score": t["coverage_score"],
            "page_count": t["relevant_page_count"], "pages": us[:8],
            "pillar_page": pillar, "pillar_status": ("Strengthen Existing Pillar" if t["relevant_page_count"] >= 3 else "Pillar Opportunity"),
            "page_types": dict(types), "questions_answered": t.get("questions_answered", 0),
            "internal_connections": t.get("internal_connections", 0), "missing_areas": t.get("missing_areas", []),
            "aeo_readiness": max(0, 100 - sum(1 for x in pm for c in [url_cats.get(x_url, set()) for x_url in us] if "aeo" in c) * 10) if pm else 0,
        })

    # ---- Content gaps (multi-level) ----
    gaps = []

    def _gap(name, gtype, parent, cov, why, action, priority="High Priority", intent="", existing_page=None, suggested=None):
        gaps.append({"gap": name, "type": gtype, "parent_topic": parent, "current_coverage": cov,
                     "why": why, "recommended_action": action, "intent": intent,
                     "existing_page": existing_page, "suggested_page": suggested,
                     "aeo_value": "High" if gtype in ("Question Gap", "AEO Gap") else "Medium",
                     "geo_value": "High" if gtype == "GEO Gap" else "Medium",
                     "priority": priority, "confidence": "Medium"})
    for t in ownership:
        if t["relevant_page_count"] < 3:
            _gap(f"Strengthen the '{t['topic']}' cluster", "Topic Cluster Gap", t["topic"],
                 f"{t['relevant_page_count']} page(s)", "Only a few pages support this topic — add supporting content to build authority.",
                 "Create Supporting Page", suggested=f"More content around {t['topic']}")
        if t.get("questions_answered", 0) == 0:
            _gap(f"Answer key questions about '{t['topic']}'", "Question Gap", t["topic"], "0 Q&A",
                 "This topic has no clear question/answer content for answer engines.", "Add FAQ / direct answers", intent="Informational")
    for i in issues:
        if i["rule_id"] in ("CONTENT-001", "CONTENT-002"):
            _gap(f"Deepen: {(primary.get(i['url']) or {}).get('detected_primary_topic', i['url'])}", "Page Gap",
                 (primary.get(i["url"]) or {}).get("detected_primary_topic", ""), f"{i.get('evidence', {}).get('word_count', '?')} words",
                 "Page is thin for its topic and page type.", "Expand this page", existing_page=i["url"], priority="High Priority")
        elif i["category"] == "aeo":
            _gap(f"Improve answer readiness: {i['name']}", "AEO Gap", (primary.get(i["url"]) or {}).get("detected_primary_topic", ""),
                 "Partial", "Content is hard to extract as a direct answer.", "Add concise direct answers", existing_page=i["url"], priority="Quick Win")
        elif i["category"] == "geo":
            _gap(f"Improve generative readiness: {i['name']}", "GEO Gap", (primary.get(i["url"]) or {}).get("detected_primary_topic", ""),
                 "Partial", "Entities/facts are hard for AI systems to extract and attribute.", "Clarify entities & add evidence", existing_page=i["url"], priority="Strategic Expansion")
    # de-dup gaps by (name)
    seen, gaps_u = set(), []
    for g in gaps:
        if g["gap"] not in seen:
            seen.add(g["gap"])
            gaps_u.append(g)
    gaps = gaps_u[:40]

    # ---- Topic opportunities ----
    topic_opps = []
    for t in ownership:
        cov = t["coverage_score"]
        action = ("Build Pillar Page" if t["relevant_page_count"] >= 3 and t.get("internal_connections", 0) < t["relevant_page_count"]
                  else "Expand Existing Topic" if cov >= 60 else "Strengthen Weak Cluster")
        topic_opps.append({"topic": t["topic"], "ownership": f"{t['relevant_page_count']} pages", "coverage": cov,
                           "pages": t["relevant_pages"][:6], "semantic_coverage": cov,
                           "aeo": "Opportunity" if t.get("questions_answered", 0) == 0 else "OK",
                           "geo": "Opportunity", "missing_areas": t.get("missing_areas", []),
                           "recommended_action": action,
                           "priority": ("High Priority" if cov < 60 else "Strategic Expansion")})

    # ---- Question opportunities (generated + deduped) ----
    existing_qs = set()
    for u, m in primary.items():
        for h in ((m.get("headings") or {}).get("h2") or []) + ((m.get("headings") or {}).get("h3") or []):
            if str(h).strip().endswith("?"):
                existing_qs.add(str(h).strip().lower())
    q_out = []
    for u, m in list(primary.items()):
        if m.get("importance", 0) < 30:
            continue
        for q in _gen_questions(m["detected_primary_topic"], m.get("content_type"), m.get("intent")):
            answered = any(qq in existing_qs for qq in [q.lower()] if qq)
            q_out.append({"question": q, "parent_topic": m["detected_primary_topic"], "intent": m.get("intent"),
                          "journey_stage": ("Decision" if "cost" in q.lower() or "get started" in q.lower()
                                            else "Evaluation" if "difference" in q.lower() or "better" in q.lower() or "included" in q.lower()
                                            else "Discovery"),
                          "answered": answered, "recommended_page": u,
                          "recommended_format": ("Comparison table" if "difference" in q.lower() or "better" in q.lower()
                                                 else "Direct answer + FAQ"),
                          "aeo_value": "High", "priority": ("Quick Win" if not answered else "Maintenance")})
    # dedupe canonical questions
    dd = _dedupe_questions([q["question"] for q in q_out])
    q_seen, questions = set(), []
    for q in q_out:
        if q["question"] in dd and q["question"] not in q_seen:
            q_seen.add(q["question"])
            questions.append(q)
    questions = [q for q in questions if not q["answered"]][:24]

    _sc = sorted(ownership, key=lambda t: -t["coverage_score"])
    strong = [t["topic"] for t in _sc if t["coverage_score"] >= 70][:8]
    if not strong and _sc:
        strong = [t["topic"] for t in _sc[:3] if t["coverage_score"] >= 55]
    weak = [t["topic"] for t in _sc if t["coverage_score"] < 55 and t["topic"] not in strong][:8]
    if not weak and len(_sc) > len(strong):
        weak = [t["topic"] for t in reversed(_sc) if t["topic"] not in strong][:3]
    to_improve = [e for e in existing if e["recommended_action"] in ("Improve", "Expand", "Refresh")][:20]

    def _brief(topic, cluster_name, pages):
        cl = [t for t in ownership if t["topic"] == cluster_name]
        subs = (cl[0].get("supporting_topics") if cl else []) or []
        dest = next((u for u in pages if (primary.get(u) or {}).get("content_type") in ("Service", "Service + Location", "Product")), None)
        ents = list({e for u in pages[:5] for e in ((primary.get(u) or {}).get("entities") or [])})[:8]
        return {
            "working_title": f"{topic}: A Complete Guide",
            "primary_topic": topic, "secondary_topics": subs[:5],
            "audience_intent": "Informational \u2192 Commercial", "journey_stage": "Education \u2192 Evaluation",
            "recommended_h1": topic,
            "recommended_h2s": [f"What is {topic}?", f"Benefits of {topic}", f"Who is {topic} for?",
                                f"How {topic} works", f"{topic} vs alternatives", "FAQs"],
            "questions_to_answer": [f"What is {topic}?", f"How much does {topic} cost?", f"Who is {topic} for?"],
            "entities_to_explain": ents,
            "internal_links_in": [u for u in pages[:3]],
            "internal_links_out": [dest] if dest else [],
            "schema_opportunity": "FAQPage + Article" ,
            "cta_objective": "Drive enquiry to the relevant service page",
            "review_state": "Business Input Required",
        }
    to_create = [{"suggested_topic": t["topic"], "reason": "Under-covered topic cluster",
                  "content_type": "Supporting article", "priority": "Strategic Expansion",
                  "brief": _brief(t["topic"], t["topic"], t["relevant_pages"])}
                 for t in ownership if t["coverage_score"] < 60][:10]

    # ---- SERP / Search-Appearance eligibility hints (honest language) ----
    serp_ops = []
    for u, m in sorted(primary.items(), key=lambda x: -(x[1].get("importance", 0)))[:40]:
        hints = []
        pt2 = m.get("content_type")
        if m.get("purpose") in ("Educate", "Explain", "Answer Questions") and not m.get("answers"):
            hints.append(("Definition block", f"Add a concise ~40-70 word definition of \u201c{m.get('detected_primary_topic')}\u201d under a clear heading."))
        if pt2 in ("Guide",) and not m.get("lists"):
            hints.append(("Ordered steps", "Break the process into a numbered step list."))
        if pt2 == "Comparison" and not m.get("tables"):
            hints.append(("Comparison table", "Present the options side-by-side in a table with clear criteria."))
        if (m.get("question_count", 0) or 0) == 0 and m.get("importance", 0) >= 40:
            hints.append(("Concise Q&A", "Add 2-3 real questions with direct answers beneath each."))
        if pt2 in ("Service", "Service + Location", "Product") and "structured_data" in url_cats.get(u, set()):
            hints.append(("Structured data", "Add schema that matches the visible content (e.g. Service/LocalBusiness/Product)."))
        if hints:
            serp_ops.append({"url": u, "page_type": pt2, "primary_topic": m.get("detected_primary_topic"),
                             "hints": [{"format": h, "action": a} for h, a in hints[:4]]})

    # keyword themes (own content only)
    kw = Counter()
    for m in primary.values():
        kw[m.get("detected_primary_topic", "")] += 2
        for s in (m.get("secondary_topics") or []):
            kw[s] += 1
    intents = Counter(m.get("intent", "Informational") for m in primary.values())
    stages = ["Informational", "Commercial", "Transactional", "Navigational", "Local"]

    strategy = {
        "analysis_quality": quality,
        "content_health_summary": (f"Your site covers {len(ownership)} topic clusters. "
                                   f"{len(strong)} are strong, {len(weak)} need work, and we found "
                                   f"{len(gaps)} content gaps and {len(questions)} question opportunities."),
        "strong_topics": strong, "weak_topics": weak,
        "clusters": clusters,
        "content_gaps": gaps,
        "missing_topics": [{"topic": t["topic"], "coverage_score": t["coverage_score"], "missing": t["missing_areas"]}
                           for t in ownership if t["coverage_score"] < 60][:12],
        "topic_opportunities": topic_opps,
        "pages_to_improve": to_improve,
        "pages_to_create": to_create,
        "serp_opportunities": serp_ops,
        "serp_note": "These are content-format opportunities that may improve eligibility for richer search presentation and answer extraction. They do not guarantee rankings, featured snippets or AI citations.",
        "question_opportunities": questions,
        "existing_content": existing,
        "keyword_intelligence": {"note": "Derived from your own content — no external volume/difficulty/CPC.",
                                 "themes": [{"term": t, "prominence": n} for t, n in kw.most_common(25) if t]},
        "search_journey": {"coverage": {s: intents.get(s, 0) for s in stages},
                           "missing_stages": [s for s in stages if intents.get(s, 0) == 0 and s in ("Commercial", "Transactional")]},
        "content_plan": {
            "top_priorities": [g["gap"] for g in gaps if g["priority"] == "High Priority"][:6],
            "pages_to_improve": [e["url"] for e in to_improve][:8],
            "content_to_create": [t["suggested_topic"] for t in to_create][:8],
            "questions_to_answer": [q["question"] for q in questions][:8],
            "days_1_30": [g["gap"] for g in gaps if g["priority"] == "High Priority"][:6],
            "days_31_60": [o["topic"] for o in topic_opps if o["priority"] == "High Priority"][:6],
            "days_61_90": [t["suggested_topic"] for t in to_create][:6],
        },
        "topic_map": tmap,
        "generated_at": _now(),
        "disclaimer": "Content strategy is derived from your real crawl and topic analysis. It improves readiness — it does not guarantee rankings, traffic or AI citations.",
    }
    await db.osq_audits.update_one({"id": audit_id}, {"$set": {"content_strategy": strategy}})
    logger.info("[strategy] content strategy generated audit=%s gaps=%s q=%s", audit_id, len(gaps), len(questions))
    return strategy
