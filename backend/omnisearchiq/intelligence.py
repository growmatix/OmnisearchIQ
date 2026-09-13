"""Phase 4 deterministic Search-Intelligence engine for OmniSearchIQ.

Local, rule-based NLP only (TF-IDF, n-grams, cosine similarity) — NO LLM, and
NO claim of actual ChatGPT/Gemini/Perplexity visibility. Consumes crawler +
Phase 3 output and produces AEO / GEO / AI-Readiness / Semantic / Entity /
Topical issues plus Primary-Topic, Topic-Ownership and Topic-Map intelligence.
"""
import re
import math
import logging
from collections import Counter, defaultdict
from urllib.parse import urlparse
from datetime import datetime, timezone
import uuid

from .config import get_db
from .analysis import SEV_POINTS, CATEGORY_WEIGHTS as P3_WEIGHTS

logger = logging.getLogger("omnisearchiq.intelligence")
RULES_VERSION = "1.0"

# Phase 4 category weights (rulebook); merged with Phase 3 for Search Presence.
P4_WEIGHTS = {"aeo": 10, "geo": 10, "ai_readiness": 8, "topical_authority": 9,
              "semantic_seo": 6, "entity_clarity": 5}
FULL_WEIGHTS = {**P3_WEIGHTS, **P4_WEIGHTS}

RULES = {
    "AEO-002": ("Question Heading Without Direct Answer", "aeo", "Medium"),
    "AEO-012": ("Weak FAQ Coverage", "aeo", "Medium"),
    "AEO-016": ("No Concise Explanation of Main Product/Service", "aeo", "High"),
    "AEO-007": ("List Opportunity Not Structured", "aeo", "Opportunity"),
    "GEO-001": ("Unclear Brand Identity", "geo", "High"),
    "GEO-002": ("Product/Service Entity Poorly Defined", "geo", "High"),
    "GEO-011": ("Weak Semantic Structure", "geo", "Medium"),
    "GEO-016": ("Important Information Difficult to Extract", "geo", "High"),
    "AIR-001": ("Core Business Purpose Unclear", "ai_readiness", "High"),
    "AIR-002": ("Primary Services Not Clearly Enumerated", "ai_readiness", "Medium"),
    "AIR-012": ("Main Page Purpose Ambiguous", "ai_readiness", "High"),
    "SEM-001": ("Weak Primary Topic Confidence", "semantic_seo", "Medium"),
    "SEM-002": ("Primary Topic and Body Misalignment", "semantic_seo", "High"),
    "SEM-005": ("Excessive Exact Phrase Repetition", "semantic_seo", "Medium"),
    "SEM-010": ("Page Semantically Isolated From Site Cluster", "semantic_seo", "Medium"),
    "ENTITY-001": ("Brand Name Inconsistent", "entity_clarity", "High"),
    "ENTITY-008": ("Schema Entity and Page Entity Conflict", "entity_clarity", "High"),
    "TOPIC-001": ("Core Topic Insufficient Supporting Content", "topical_authority", "High"),
    "TOPIC-009": ("Topic Coverage Shallow", "topical_authority", "Medium"),
    "TOPIC-012": ("Important Topic No Clear Internal Authority Hub", "topical_authority", "Medium"),
}
VERIF = {
    "AEO-002": "Each question heading is followed by a concise direct answer.",
    "AEO-012": "Page provides multiple clear Q&A pairs.",
    "AEO-016": "Homepage states the main product/service in a concise sentence.",
    "AEO-007": "Enumerable content is presented as a list.",
    "GEO-001": "Brand name appears consistently in title, content and schema.",
    "GEO-002": "Product/service is defined with clear attributes.",
    "GEO-011": "Page uses a clear heading structure.",
    "GEO-016": "Key facts are in extractable sentences/structure.",
    "AIR-001": "Homepage clearly states what the business does.",
    "AIR-002": "Services are listed explicitly.",
    "AIR-012": "Title and H1 express a single clear purpose.",
    "SEM-001": "Primary-topic confidence >= 40.",
    "SEM-002": "Title/H1 terms appear in the body.",
    "SEM-005": "No phrase repeated excessively.",
    "SEM-010": "Page shares vocabulary with at least one other page.",
    "ENTITY-001": "Brand name is spelled/cased consistently.",
    "ENTITY-008": "Schema organization name matches the site brand.",
    "TOPIC-001": "Core topic has >= 3 supporting pages.",
    "TOPIC-009": "Cluster pages have adequate depth.",
    "TOPIC-012": "Core topic has a clear hub/pillar page.",
}

STOP = set("the a an and or of to in for on with is are be this that your you our we it as at by from can will".split())
PRIMARY_WEIGHTS = {"title": 25, "h1": 20, "url": 15, "first": 10, "headings": 10,
                   "anchor": 8, "breadcrumb": 4, "schema": 3, "meta": 2, "body": 3}


def _now(): return datetime.now(timezone.utc).isoformat()
def _nid(): return str(uuid.uuid4())


def tok(text):
    return [w for w in re.findall(r"[a-z0-9]{3,}", (text or "").lower()) if w not in STOP]


def ngrams(tokens, n):
    return [" ".join(tokens[i:i + n]) for i in range(len(tokens) - n + 1)]


def cosine(a, b):
    common = set(a) & set(b)
    if not common:
        return 0.0
    num = sum(a[t] * b[t] for t in common)
    da = math.sqrt(sum(v * v for v in a.values()))
    db = math.sqrt(sum(v * v for v in b.values()))
    return num / (da * db) if da and db else 0.0


async def analyze_intelligence(audit_id):
    db = get_db()
    audit = await db.osq_audits.find_one({"id": audit_id})
    if not audit:
        return
    website = await db.osq_websites.find_one({"id": audit["website_id"]})
    brand = (website.get("business_name") or "").strip()
    target_topic = (website.get("target_topic_override") or "").strip()

    pages = await db.osq_audit_pages.find(
        {"audit_id": audit_id, "status_code": 200, "excluded": {"$ne": True}}).to_list(5000)
    pages = [p for p in pages if "html" in (p.get("content_type") or "")]
    snaps = await db.osq_page_snapshots.find(
        {"audit_id": audit_id},
        {"page_id": 1, "url": 1, "headings": 1, "internal_links": 1, "structured_data": 1, "visible_text": 1},
    ).to_list(5000)
    snap_by_pid = {s["page_id"]: s for s in snaps}

    # ---- per-page term vectors + advanced primary topic ----
    docs = {}          # url -> tf counter
    df = Counter()
    page_meta = {}
    for p in pages:
        s = snap_by_pid.get(p["id"], {})
        text = (s.get("visible_text") or "")[:8000]
        headings = s.get("headings") or {}
        h1 = p.get("h1_text") or (headings.get("h1") or [""])[0]
        title = p.get("title") or ""
        tokens = tok(title + " " + h1 + " " + text)
        tf = Counter(tokens)
        docs[p["url"]] = tf
        for t in set(tokens):
            df[t] += 1
        # primary topic (weighted signals)
        path = urlparse(p["url"]).path
        signal_terms = Counter()
        for w, src in [(PRIMARY_WEIGHTS["title"], title), (PRIMARY_WEIGHTS["h1"], h1),
                       (PRIMARY_WEIGHTS["url"], path.replace("-", " ").replace("/", " ")),
                       (PRIMARY_WEIGHTS["headings"], " ".join((headings.get("h2") or []) + (headings.get("h3") or []))),
                       (PRIMARY_WEIGHTS["meta"], p.get("meta_description") or "")]:
            for t in set(tok(src)):
                signal_terms[t] += w
        top = [t for t, _ in signal_terms.most_common(6)]
        conf = min(100, (25 if title else 0) + (20 if h1 else 0) + 15 + (10 if top else 0))
        page_meta[p["url"]] = {
            "detected_primary_topic": (top[0] if top else (title[:60] or "unknown")),
            "secondary_topics": top[1:4],
            "confidence": conf,
            "intent": p.get("_intent") or "Informational",
            "content_type": p.get("_ptype") or "Other",
            "supporting_concepts": [t for t, _ in tf.most_common(8) if t not in top][:6],
            "importance": p.get("_importance", 0),
            "word_count": p.get("word_count", 0),
            "headings": headings,
            "text": text,
        }

    N = max(1, len(docs))
    def tfidf(tf):
        return {t: (c / max(tf.values())) * math.log(N / (1 + df[t])) for t, c in tf.items()}
    vecs = {u: tfidf(tf) for u, tf in docs.items()}

    issues = []
    def add(rule_id, url, evidence, importance=0):
        name, cat, sev = RULES[rule_id]
        issues.append({
            "id": _nid(), "audit_id": audit_id, "website_id": audit["website_id"],
            "owner_id": audit["owner_id"], "rule_id": rule_id, "rule_version": RULES_VERSION,
            "name": name, "category": cat, "severity": sev, "url": url, "evidence": evidence,
            "priority": ("Fix First" if sev == "Critical" else "High Impact" if sev == "High" else "Strategic" if sev == "Medium" else "Quick Win"),
            "verification": VERIF.get(rule_id, ""), "status": "open", "first_detected": _now(),
            "last_detected": _now(), "occurrence_count": 1, "importance": importance,
        })

    # ---- per-page rules ----
    homepage = next((p for p in pages if p.get("_ptype") == "Homepage"), None)
    brand_terms = set(tok(brand))
    for p in pages:
        u = p["url"]
        m = page_meta[u]
        s = snap_by_pid.get(p["id"], {})
        headings = m["headings"]
        text = m["text"]
        all_h = (headings.get("h2") or []) + (headings.get("h3") or []) + (headings.get("h4") or [])
        q_headings = [h for h in all_h if h.strip().endswith("?")]

        # AEO: question heading w/o direct answer (heuristic: fewer answers than questions & short text)
        if q_headings and m["word_count"] < len(q_headings) * 40:
            add("AEO-002", u, {"question_headings": q_headings[:4], "word_count": m["word_count"]}, m["importance"])
        # AEO list opportunity: long text, no list markers in headings and low structure
        if m["word_count"] > 600 and len(all_h) < 3:
            add("AEO-007", u, {"word_count": m["word_count"], "subheadings": len(all_h)}, m["importance"])

        # GEO weak semantic structure
        if m["word_count"] > 300 and len(all_h) == 0:
            add("GEO-011", u, {"subheadings": 0, "word_count": m["word_count"]}, m["importance"])
        if m["word_count"] > 400 and len(all_h) < 2 and not p.get("has_structured_data"):
            add("GEO-016", u, {"structure": "low", "schema": False}, m["importance"])

        # SEM confidence + body alignment
        if m["confidence"] < 40:
            add("SEM-001", u, {"confidence": m["confidence"]}, m["importance"])
        title_terms = set(tok(p.get("title") or ""))
        body_terms = set(docs[u].keys())
        if title_terms and len(title_terms & body_terms) / max(1, len(title_terms)) < 0.4:
            add("SEM-002", u, {"title_terms": list(title_terms)[:6], "in_body": list(title_terms & body_terms)[:6]}, m["importance"])
        # excessive phrase repetition (bigram)
        bg = Counter(ngrams(tok(text), 2))
        if bg:
            top_bg, cnt = bg.most_common(1)[0]
            if cnt >= 8 and m["word_count"] > 100:
                add("SEM-005", u, {"phrase": top_bg, "count": cnt}, m["importance"])

        # ENTITY brand inconsistency (brand terms absent from important page title/body)
        if brand_terms and p.get("_importance", 0) >= 40:
            if not (brand_terms & (title_terms | body_terms)):
                add("ENTITY-001", u, {"brand": brand, "found": False}, m["importance"])

    # ---- semantic isolation (cosine) ----
    urls = list(vecs.keys())
    for u in urls:
        best = 0.0
        for v in urls:
            if v == u:
                continue
            c = cosine(vecs[u], vecs[v])
            if c > best:
                best = c
            if best >= 0.15:
                break
        if best < 0.06 and page_meta[u]["word_count"] > 150:
            add("SEM-010", u, {"max_similarity": round(best, 3)}, page_meta[u]["importance"])

    # ---- homepage / brand-level rules ----
    if homepage:
        hp = page_meta[homepage["url"]]
        hp_text = hp["text"].lower()
        if hp["word_count"] < 120 or (brand and brand.lower() not in (homepage.get("title") or "").lower() + hp_text):
            add("GEO-001", homepage["url"], {"brand": brand, "word_count": hp["word_count"]}, hp["importance"])
        mps = (website.get("main_product_service") or "").strip()
        if mps and mps.lower() not in hp_text:
            add("AEO-016", homepage["url"], {"main_product_service": mps, "mentioned": False}, hp["importance"])
        if hp["word_count"] < 80:
            add("AIR-001", homepage["url"], {"word_count": hp["word_count"]}, hp["importance"])
    # AIR-012 ambiguous purpose: important page missing title or h1
    for p in pages:
        if p.get("_importance", 0) >= 50 and (not p.get("title") or not p.get("h1_count")):
            add("AIR-012", p["url"], {"title": bool(p.get("title")), "h1": p.get("h1_count")}, p.get("_importance", 0))
    # AIR-002 services not enumerated (service pages with no list-like structure)
    for p in pages:
        if p.get("_ptype") == "Service":
            s = snap_by_pid.get(p["id"], {})
            hs = (s.get("headings") or {})
            if len((hs.get("h2") or []) + (hs.get("h3") or [])) < 2:
                add("AIR-002", p["url"], {"service_subsections": "few"}, p.get("_importance", 0))

    # ENTITY-008 + GEO-002 from schema
    for p in pages:
        s = snap_by_pid.get(p["id"], {})
        for block in (s.get("structured_data") or []):
            low = block.lower()
            if brand_terms and ('"organization"' in low or '"name"' in low):
                if brand and brand.lower().split()[0] not in low:
                    add("ENTITY-008", p["url"], {"brand": brand, "schema_conflict": True}, p.get("_importance", 0))
                    break

    # ---- clustering + topical authority + topic map ----
    # cluster by dominant primary topic term
    clusters = defaultdict(list)
    for u, m in page_meta.items():
        clusters[m["detected_primary_topic"]].append(u)

    # collect questions across site
    all_questions = []
    for u, m in page_meta.items():
        for h in ((m["headings"].get("h2") or []) + (m["headings"].get("h3") or [])):
            if h.strip().endswith("?"):
                all_questions.append(h.strip())

    topic_ownership = []
    for topic, us in sorted(clusters.items(), key=lambda x: -len(x[1]))[:8]:
        pagecount = len(us)
        # internal connections: links among cluster pages
        conns = 0
        cluster_norm = {urlparse(x).path for x in us}
        for u in us:
            pid = next((p["id"] for p in pages if p["url"] == u), None)
            s = snap_by_pid.get(pid, {})
            for l in (s.get("internal_links") or []):
                if urlparse(l["url"]).path in cluster_norm:
                    conns += 1
        breadth = len({t for u in us for t in list(docs[u].keys())[:30]})
        q_ans = sum(1 for u in us for h in (page_meta[u]["headings"].get("h2") or []) if h.strip().endswith("?"))
        coverage = min(100, pagecount * 18 + min(30, conns * 3) + min(20, q_ans * 4))
        missing = []
        if pagecount < 3:
            missing.append("More supporting pages")
        if q_ans == 0:
            missing.append("Question/FAQ content")
        if conns < pagecount:
            missing.append("Stronger internal linking")
        if target_topic and target_topic.lower() not in topic.lower():
            pass
        topic_ownership.append({
            "topic": topic, "coverage_score": coverage, "relevant_pages": us[:12],
            "relevant_page_count": pagecount, "supporting_topics": [],
            "questions_answered": q_ans, "internal_connections": conns,
            "semantic_breadth": breadth, "missing_areas": missing,
        })
        # topical rules
        rep = us[0]
        if pagecount < 3 and any(page_meta[u]["importance"] >= 40 for u in us):
            add("TOPIC-001", rep, {"topic": topic, "supporting_pages": pagecount}, 50)
        avg_wc = sum(page_meta[u]["word_count"] for u in us) / max(1, pagecount)
        if avg_wc < 300:
            add("TOPIC-009", rep, {"topic": topic, "avg_word_count": round(avg_wc)}, 40)
        if pagecount >= 3 and max(page_meta[u]["importance"] for u in us) < 40:
            add("TOPIC-012", rep, {"topic": topic, "no_hub": True}, 40)

    main_topic = topic_ownership[0]["topic"] if topic_ownership else (target_topic or "unknown")
    topic_map = {
        "main_topic": target_topic or main_topic,
        "subtopics": [{"name": t["topic"], "page_count": t["relevant_page_count"],
                       "pages": t["relevant_pages"][:6],
                       "supporting_topics": t["supporting_topics"]} for t in topic_ownership],
        "questions": list(dict.fromkeys(all_questions))[:20],
        "missing_areas": sorted({m for t in topic_ownership for m in t["missing_areas"]}),
    }

    # ---- persist issues (Phase 4 categories only; keep Phase 3 issues intact) ----
    p4_cats = list(P4_WEIGHTS.keys())
    await db.osq_issues.delete_many({"audit_id": audit_id, "category": {"$in": p4_cats}})
    if issues:
        await db.osq_issues.insert_many(issues)

    # ---- recompute FULL scoring (Phase 3 + Phase 4) ----
    all_issues = await db.osq_issues.find({"audit_id": audit_id}).to_list(20000)
    eligible = max(1, len(pages))
    DIV = 18
    cat_pen = Counter()
    for it in all_issues:
        if it.get("status") in ("fixed", "ignored"):
            continue
        cat_pen[it["category"]] += SEV_POINTS.get(it["severity"], 1)
    scores = {}
    for cat in FULL_WEIGHTS:
        scores[cat] = max(0, round(100 - 100 * cat_pen.get(cat, 0) / (eligible * DIV)))
    tw = sum(FULL_WEIGHTS.values())
    sp = round(sum(scores[c] * FULL_WEIGHTS[c] for c in FULL_WEIGHTS) / tw)

    prev = (audit.get("analysis") or {})
    active = [i for i in all_issues if i.get("status") not in ("fixed", "ignored")]
    summary = {
        **prev, "search_presence_score": sp, "category_scores": scores,
        "issue_counts": {
            "total": len(active),
            "critical": sum(1 for i in active if i["severity"] == "Critical"),
            "high": sum(1 for i in active if i["severity"] == "High"),
            "medium": sum(1 for i in active if i["severity"] == "Medium"),
            "low": sum(1 for i in active if i["severity"] == "Low"),
            "opportunity": sum(1 for i in active if i["severity"] == "Opportunity"),
        },
        "rules_version": RULES_VERSION, "analyzed_at": _now(),
        "eligible_pages": eligible, "phase4": True,
    }
    intelligence = {
        "primary_topics": {u: {k: v for k, v in m.items() if k not in ("headings", "text")}
                           for u, m in list(page_meta.items())[:200]},
        "topic_ownership": topic_ownership,
        "topic_map": topic_map,
        "target_topic_override": target_topic or None,
        "disclaimer": "Readiness signals are derived from your website content only. "
                      "OmniSearchIQ does not measure actual visibility in ChatGPT, Gemini or Perplexity.",
        "computed_at": _now(),
    }
    await db.osq_audits.update_one({"id": audit_id}, {"$set": {
        "analysis": summary, "intelligence": intelligence, "intelligence_done": True}})
    await db.osq_scores.update_one({"audit_id": audit_id}, {"$set": summary}, upsert=True)
    logger.info("[intelligence] audit=%s SP=%s p4_issues=%s topics=%s", audit_id, sp, len(issues), len(topic_ownership))
    return {"summary": summary, "intelligence": intelligence}
