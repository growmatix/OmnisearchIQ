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
from .analysis import SEV_POINTS, CATEGORY_WEIGHTS as P3_WEIGHTS, classify_page
from .contextual import build_knowledge_profile

logger = logging.getLogger("omnisearchiq.intelligence")
RULES_VERSION = "1.0"

BRAND_SEP = re.compile(r"\s*[\|\-–—:·»<>]\s*")
GENERIC_TOPIC = {"home", "homepage", "welcome", "untitled", "index", "blog", "page", "services", "products"}
SMALL_WORDS = {"in", "of", "for", "as", "to", "the", "a", "an", "and", "or", "vs", "at", "on", "with", "by", "your"}


def _title_case(s):
    ws = s.split()
    out = []
    for i, w in enumerate(ws):
        if w.isupper() and len(w) <= 4:
            out.append(w)
        elif w.lower() in SMALL_WORDS and 0 < i < len(ws) - 1:
            out.append(w.lower())
        else:
            out.append(w[:1].upper() + w[1:])
    return " ".join(out)


def _clean_title(title, brand):
    if not title:
        return ""
    parts = [p.strip() for p in BRAND_SEP.split(title) if p.strip()]
    if brand:
        bl = brand.lower()
        kept = [p for p in parts if bl not in p.lower()]
        parts = kept or parts
    # pick the longest meaningful segment (usually the topic, not the brand)
    parts.sort(key=lambda p: -len(p.split()))
    return parts[0] if parts else title.strip()


def _humanize_slug(url):
    seg = urlparse(url).path.strip("/").split("/")
    seg = [s for s in seg if s]
    last = seg[-1] if seg else ""
    last = re.sub(r"\.(html?|php|aspx|jsp)$", "", last)
    words = [w for w in re.split(r"[-_%]+", last) if w and not w.isdigit()]
    return " ".join(words).strip()


def _phrase_topic(title, h1, url, brand, text):
    """Choose a meaningful multi-word primary topic from real page evidence."""
    ct = _clean_title(title, brand)
    slug = _humanize_slug(url)
    h1c = _clean_title(h1, brand)
    candidates = []
    for c, base in ((ct, 30), (h1c, 22), (slug, 20)):
        n = len((c or "").split())
        if c and c.lower() not in GENERIC_TOPIC and 2 <= n <= 10:
            candidates.append((base + min(n, 6), c))
    chosen = ""
    if candidates:
        candidates.sort(key=lambda x: -x[0])
        chosen = candidates[0][1]
    else:
        chosen = ct or slug or h1c or (title or "").strip()
    chosen = _title_case(re.sub(r"\s+", " ", chosen)).strip()[:90] or "Untitled"

    # confidence from cross-signal agreement + body prominence
    ptoks = set(tok(chosen))
    agree, total = 0, 0
    for src in (title, h1, slug):
        if src and ptoks:
            total += 1
            if len(ptoks & set(tok(src))) / max(1, len(ptoks)) >= 0.5:
                agree += 1
    body_hit = (len(ptoks & set(tok(text))) / max(1, len(ptoks))) if ptoks else 0
    conf = int(min(100, (agree / max(1, total)) * 60 + body_hit * 40)) if total else 40
    level = "High" if conf >= 75 else "Medium" if conf >= 50 else "Low"
    return chosen, conf, level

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
    # ---- Batch 2/3 quality-based (contextual) ----
    "AEO-Q1": ("Weak or Indirect Answer", "aeo", "High"),
    "AEO-Q2": ("Important Question Left Unanswered", "aeo", "Medium"),
    "GEO-S1": ("Unsupported Third-Party Claim", "geo", "Medium"),
    "GEO-S2": ("Low Sourceworthiness / Generic Content", "geo", "Medium"),
    "GEO-S3": ("Weak Entity Clarity", "geo", "Medium"),
    "FACT-1": ("Potential Factual Inconsistency Across Pages", "geo", "High"),
    "TPL-1": ("Template Dominance / Low Unique Value", "content", "Medium"),
    "LINK-CTX": ("Missing Contextual Internal Link", "internal_linking", "Medium"),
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
    "AEO-Q1": "The answer leads with a direct, self-contained response that names the subject.",
    "AEO-Q2": "An important question implied by the topic is now clearly answered on the page.",
    "GEO-S1": "Third-party statistics/claims have a nearby source, or are rephrased as first-party.",
    "GEO-S2": "Page contains genuinely unique, specific information (data, examples, expertise).",
    "GEO-S3": "Named entities are explained and connected to the page's topic.",
    "FACT-1": "The same fact is stated consistently across all pages.",
    "TPL-1": "The page now carries enough unique, page-specific content beyond the shared template.",
    "LINK-CTX": "A relevant contextual internal link now connects this page to its cluster destination.",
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


def _analysis_quality(page_meta):
    """Deterministic sanity checks on topic/intent/type extraction quality."""
    n = max(1, len(page_meta))
    metas = list(page_meta.values())
    single = sum(1 for m in metas if len((m["detected_primary_topic"] or "").split()) <= 1) / n
    other = sum(1 for m in metas if m["content_type"] == "Other") / n
    intents = Counter(m["intent"] for m in metas)
    top_intent = (intents.most_common(1)[0][1] / n) if intents else 0
    confs = Counter(m["confidence"] for m in metas)
    flat_conf = (confs.most_common(1)[0][1] / n) if confs else 0
    flags = []
    if single > 0.4:
        flags.append("Many pages have single-word topics")
    if other > 0.6:
        flags.append("Most pages are unclassified")
    if top_intent > 0.9:
        flags.append("Search intent looks uniform")
    if flat_conf > 0.8:
        flags.append("Topic confidence looks uniform")
    state = "Reliable" if not flags else "Needs Review" if len(flags) >= 2 else "Partial"
    return {"state": state, "flags": flags,
            "single_word_topic_pct": round(single * 100),
            "unclassified_pct": round(other * 100)}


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

    # detect sitewide boilerplate (menus/footers repeated across pages)
    from .contextual import site_boilerplate
    boiler = site_boilerplate([(s.get("visible_text") or "")[:2000].split() for s in snaps])

    # ---- per-page term vectors + advanced primary topic ----
    docs = {}          # url -> tf counter
    df = Counter()
    page_meta = {}
    for p in pages:
        s = snap_by_pid.get(p["id"], {})
        headings = s.get("headings") or {}
        h1 = p.get("h1_text") or (headings.get("h1") or [""])[0]
        title = p.get("title") or ""
        # real page-type + intent + deep contextual knowledge profile
        cls = classify_page(p, "", brand)
        p["_ptype"], p["_intent"], p["_importance"] = cls["page_type"], cls["intent"], cls["importance"]
        profile = build_knowledge_profile(s, cls["page_type"], cls["intent"], boiler)
        text = profile["main_text"] or (s.get("visible_text") or "")[:8000]
        tokens = tok(title + " " + h1 + " " + text)
        tf = Counter(tokens)
        docs[p["url"]] = tf
        for t in set(tokens):
            df[t] += 1
        # phrase-first primary topic from real evidence
        primary, conf, conf_level = _phrase_topic(title, h1, p["url"], brand, text)
        # secondary topics from cleaned subheadings
        subs = []
        for hh in ((headings.get("h2") or []) + (headings.get("h3") or []))[:12]:
            c = _clean_title(hh, brand)
            if c and 2 <= len(c.split()) <= 8 and c.lower() != primary.lower():
                subs.append(_title_case(c)[:70])
        seen, secondary = set(), []
        for sname in subs:
            k = sname.lower()
            if k not in seen:
                seen.add(k)
                secondary.append(sname)
        # location entities (proper-noun after "in")
        locs = re.findall(r"\bin\s+([A-Z][a-zA-Z]+(?:\s+[A-Z][a-zA-Z]+)?)", title + " " + h1)
        page_meta[p["url"]] = {
            "detected_primary_topic": primary,
            "secondary_topics": secondary[:4],
            "confidence": conf,
            "confidence_level": conf_level,
            "intent": cls["intent"],
            "intent_secondary": cls["intent_secondary"],
            "content_type": cls["page_type"],
            "location_entities": list(dict.fromkeys(locs))[:3],
            "supporting_concepts": [t for t, _ in tf.most_common(10) if t not in set(tok(primary))][:6],
            "importance": cls["importance"] or p.get("_importance", 0),
            "word_count": p.get("word_count", 0),
            "headings": headings,
            "text": text,
            # ---- Batch 1 contextual quality profile ----
            "purpose": profile["purpose"], "purpose_secondary": profile["purpose_secondary"],
            "aeo_answer_quality": profile["aeo_answer_quality"],
            "question_count": profile["question_count"], "answered_count": profile["answered_count"],
            "answers": profile["answers"], "questions": profile["questions"],
            "claims": profile["claims"], "first_party_claims": profile["first_party_claims"],
            "third_party_unsourced": profile["third_party_unsourced"],
            "entities": profile["entities"], "entity_relationships": profile["entity_relationships"],
            "lists": profile["lists"], "tables": profile["tables"],
            "has_form": profile["has_form"], "has_cta": profile["has_cta"], "has_pricing": profile["has_pricing"],
            "generic_ratio": profile["generic_ratio"], "unique_value": profile["unique_value"],
            "main_content_ratio": profile["main_content_ratio"],
            "extraction_confidence": profile["extraction_confidence"],
        }

    N = max(1, len(docs))
    def tfidf(tf):
        return {t: (c / max(tf.values())) * math.log(N / (1 + df[t])) for t, c in tf.items()}
    vecs = {u: tfidf(tf) for u, tf in docs.items()}

    issues = []
    def add(rule_id, url, evidence, importance=0, extra=None):
        name, cat, sev = RULES[rule_id]
        ev = dict(evidence)
        if extra:
            ev.update(extra)
        issues.append({
            "id": _nid(), "audit_id": audit_id, "website_id": audit["website_id"],
            "owner_id": audit["owner_id"], "rule_id": rule_id, "rule_version": RULES_VERSION,
            "name": name, "category": cat, "severity": sev, "url": url, "evidence": ev,
            "priority": ("Fix First" if sev == "Critical" else "High Impact" if sev == "High" else "Strategic" if sev == "Medium" else "Quick Win"),
            "verification": VERIF.get(rule_id, ""), "status": "open", "first_detected": _now(),
            "last_detected": _now(), "occurrence_count": 1, "importance": importance,
        })

    def rec(current, gap, change, reason, confidence, impact, review="Review Recommended"):
        return {"recommendation": {"current_text": current[:240] if current else "",
                                   "detected_gap": gap, "recommended_change": change,
                                   "reason": reason, "confidence": confidence,
                                   "impact": impact, "review_state": review}}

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

        # ===== Batch 2: AEO answer-quality (grade the answer, not its presence) =====
        weak = [a for a in (m.get("answers") or []) if a.get("level") in ("Low", "Missing")]
        head = " ".join((m.get("detected_primary_topic") or "").split()[:2])
        intro = (text or "")[:600].lower()
        defn = bool(head) and bool(re.search(
            re.escape(head.lower().split()[0]) + r"\w*\s+(is|are|refers?\s+to|means?)\b", intro)) if head else True
        if weak:
            worst = weak[0]
            add("AEO-Q1", u, {"question": worst["question"], "answer_preview": worst.get("answer_preview", ""),
                              "detected_issues": worst.get("issues", []),
                              "weak_answers": [{"q": a["question"], "level": a["level"]} for a in weak[:4]],
                              "aeo_answer_quality": m.get("aeo_answer_quality", 0)},
                m["importance"],
                rec(worst.get("answer_preview", ""),
                    f"The answer to \u201c{worst['question']}\u201d " + (worst["issues"][0].lower() if worst.get("issues") else "is indirect or incomplete") + ".",
                    f"Rewrite so the first sentence directly answers \u201c{worst['question']}\u201d, naming the subject, then add supporting detail below.",
                    "Users and answer engines cannot extract a clear answer from this page, so it is unlikely to be surfaced as a direct answer.",
                    "High" if worst["level"] == "Missing" else "Moderate",
                    ["AEO", "SEO", "Semantic"]))
        elif head and not defn and m.get("purpose") in ("Educate", "Explain", "Answer Questions") and m["word_count"] > 250:
            add("AEO-Q1", u, {"topic": m.get("detected_primary_topic"), "intro_preview": (text or "")[:220],
                              "no_definition": True}, m["importance"],
                rec((text or "")[:220],
                    f"The page discusses \u201c{m.get('detected_primary_topic')}\u201d but does not open with a concise definition of what it is.",
                    f"Add a heading \u201cWhat is {m.get('detected_primary_topic')}?\u201d near the top, followed by a 40-70 word self-contained definition, then expand.",
                    "Answer engines and readers arriving cold need a direct definition before the supporting detail; without it the page can't win the definitional answer.",
                    "Moderate", ["AEO", "SEO", "Semantic"]))
        elif m.get("question_count", 0) and m.get("answered_count", 0) < m["question_count"] * 0.5:
            add("AEO-Q2", u, {"question_count": m["question_count"], "answered_count": m.get("answered_count", 0),
                              "questions": m.get("questions", [])[:5]}, m["importance"],
                rec("", f"{m['question_count'] - m.get('answered_count', 0)} question(s) on this page lack a clear answer directly beneath them.",
                    "Add a concise, self-contained answer immediately under each question heading before expanding.",
                    "Question headings without a direct answer beneath are poor candidates for answer-engine extraction.",
                    "Moderate", ["AEO", "SEO"]))

        # ===== Batch 3: GEO source-quality + sourceworthiness =====
        if m.get("third_party_unsourced", 0) >= 2:
            tp = [c for c in (m.get("claims") or []) if c["party"] == "third-party"][:3]
            add("GEO-S1", u, {"unsourced_claims": tp, "count": m["third_party_unsourced"]}, m["importance"],
                rec(tp[0]["text"] if tp else "",
                    f"{m['third_party_unsourced']} statistic/market claim(s) appear without a nearby source.",
                    "Add the original source next to each third-party statistic, or rephrase it as a first-party observation you can stand behind.",
                    "AI systems and readers discount unattributed statistics; supported claims are more citable and trustworthy.",
                    "Moderate", ["GEO", "Trust"], review="Business Input Required"))
        if m["word_count"] > 300 and m.get("unique_value", 100) < 45:
            add("GEO-S2", u, {"unique_value": m.get("unique_value"), "generic_ratio": m.get("generic_ratio"),
                              "first_party_claims": m.get("first_party_claims", 0), "purpose": m.get("purpose")}, m["importance"],
                rec("",
                    "Page is mostly generic and lacks distinctive first-party information (data, examples, expertise).",
                    "Add at least one genuinely unique element: an original example, operational detail, named expert insight, real numbers or a case observation.",
                    f"For a '{m.get('purpose')}' page, generic content gives readers and generative engines no reason to prefer or cite it.",
                    "Moderate", ["GEO", "Content", "Semantic"], review="Business Input Required"))
        if p.get("_importance", 0) >= 40 and m.get("entities") and not m.get("entity_relationships"):
            add("GEO-S3", u, {"entities": m["entities"][:5]}, m["importance"],
                rec(", ".join(m["entities"][:3]),
                    f"The page names {', '.join(m['entities'][:2])} but does not clearly explain what it is or how it relates to the topic.",
                    f"Add a sentence connecting {m['entities'][0]} to this page's service/topic and location so the relationship is explicit.",
                    "Clear entity relationships help search and AI systems understand and attribute your content.",
                    "Moderate", ["GEO", "Semantic", "Schema"]))
        if m.get("template_ratio", 0) >= 55 and m.get("unique_value", 100) < 50 and \
                m["content_type"] in ("Location", "Service + Location", "Service", "Category"):
            add("TPL-1", u, {"template_ratio": m.get("template_ratio"), "unique_value": m.get("unique_value")}, m["importance"],
                rec("", f"About {m.get('template_ratio')}% of this page repeats sitewide template content; little is unique to this page.",
                    "Add page-specific detail: local amenities, access/landmarks, who it suits, real workspace features — specifics that apply only here.",
                    f"For a '{m['content_type']}' page, near-identical templated content competes with your own other pages and gives users nothing distinctive.",
                    "Moderate", ["SEO", "Content", "Semantic"], review="Business Input Required"))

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
    # cluster by the core concept of each primary topic (strip location + modifiers)
    def _cluster_key(topic, locs):
        t = topic.lower()
        for loc in (locs or []):
            t = t.replace(" in " + loc.lower(), "").replace(loc.lower(), "")
        toks = [w for w in tok(t) if w not in STOP]
        # drop trailing location-ish / generic single tokens, keep first 2 meaningful
        head = toks[:2] if len(toks) >= 2 else toks[:1]
        return _title_case(" ".join(head)) if head else topic

    clusters = defaultdict(list)
    for u, m in page_meta.items():
        clusters[_cluster_key(m["detected_primary_topic"], m.get("location_entities"))].append(u)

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
        # RELATIONAL topical authority: quality-weighted, not just page count
        avg_uv = sum(page_meta[u].get("unique_value", 0) for u in us) / max(1, pagecount)
        coverage = min(100, round(min(45, pagecount * 12) + min(20, conns * 3) +
                                  min(15, q_ans * 4) + avg_uv * 0.20))
        missing = []
        if pagecount < 3:
            missing.append("More supporting pages")
        if q_ans == 0:
            missing.append("Question/FAQ content")
        if conns < pagecount:
            missing.append("Stronger internal linking")
        if avg_uv < 45:
            missing.append("More unique/first-party depth")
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
        # contextual internal-link opportunity: guides/articles → cluster commercial page
        dest = next((u for u in us if page_meta[u]["content_type"] in ("Service", "Service + Location", "Product")), None)
        if dest:
            dest_path = urlparse(dest).path
            for u in us:
                if u == dest or page_meta[u]["content_type"] not in ("Guide", "Article", "List", "Comparison"):
                    continue
                pid = next((p["id"] for p in pages if p["url"] == u), None)
                links = {urlparse(l.get("url", "")).path for l in (snap_by_pid.get(pid, {}).get("internal_links") or [])}
                if dest_path not in links:
                    add("LINK-CTX", u, {"destination": dest, "cluster": topic}, page_meta[u]["importance"],
                        rec("", f"This '{page_meta[u]['content_type']}' page about \u201c{topic}\u201d does not link to its commercial destination page.",
                            f"Add a contextual link from this page to {dest} using descriptive anchor text about {topic} (avoid 'click here'/'read more').",
                            f"The {page_meta[u]['content_type'].lower()} serves evaluation intent; linking it to the commercial page guides users toward the decision and passes topical authority.",
                            "High", ["SEO", "Internal Authority", "Journey"], review="Safe to Implement"))

    main_topic = topic_ownership[0]["topic"] if topic_ownership else (target_topic or "unknown")
    topic_map = {
        "main_topic": target_topic or main_topic,
        "subtopics": [{"name": t["topic"], "page_count": t["relevant_page_count"],
                       "pages": t["relevant_pages"][:6],
                       "supporting_topics": t["supporting_topics"]} for t in topic_ownership],
        "questions": list(dict.fromkeys(all_questions))[:20],
        "missing_areas": sorted({m for t in topic_ownership for m in t["missing_areas"]}),
    }

    # ---- Batch 3: cross-page factual consistency (founding year) ----
    year_re = re.compile(r"\b(?:since|founded|established|est\.?|inception|incorporated)\s+(?:in\s+)?((?:19|20)\d{2})", re.I)
    found_years = {}
    for u, m in page_meta.items():
        for y in set(year_re.findall(m.get("text") or "")):
            found_years.setdefault(y, []).append(u)
    if len(found_years) > 1:
        pages_ranked = sorted(found_years.items(), key=lambda x: -len(x[1]))
        target = homepage["url"] if homepage else pages_ranked[0][1][0]
        add("FACT-1", target,
            {"fact": "Founding / established year", "conflicting_values": [
                {"value": y, "pages": us[:3], "page_count": len(us)} for y, us in pages_ranked]},
            60,
            rec("", f"Different founding years appear across the site: {', '.join(sorted(found_years))}.",
                "Confirm the correct year and make it consistent everywhere it is stated (and in schema).",
                "Contradictory facts reduce trust and confuse both readers and AI systems building an entity profile.",
                "Moderate", ["GEO", "Trust"], review="Business Input Required"))

    # ---- persist issues (Phase 4 categories only; keep Phase 3 issues intact) ----
    p4_cats = list(P4_WEIGHTS.keys())
    await db.osq_issues.delete_many({"audit_id": audit_id, "category": {"$in": p4_cats}})
    if issues:
        await db.osq_issues.insert_many(issues)

    # ---- recompute authoritative scoring (Phase 3 + Phase 4, prevalence-based) ----
    from .scoring import compute_scores
    from .grouping import build_issue_groups
    all_issues = await db.osq_issues.find({"audit_id": audit_id}).to_list(50000)
    eligible = len(pages)
    queued = await db.osq_audit_pages.count_documents(
        {"audit_id": audit_id, "excluded": {"$ne": True},
         "failed": {"$ne": True}, "crawled": {"$ne": True}})
    targeted = eligible + queued
    summary = compute_scores(all_issues, eligible, targeted)
    summary["rules_version"] = RULES_VERSION
    summary["analyzed_at"] = _now()
    summary["phase4"] = True
    summary["audit_version"] = audit.get("sequence", 1)
    intelligence = {
        "primary_topics": {u: {k: v for k, v in m.items() if k not in ("headings", "text")}
                           for u, m in list(page_meta.items())[:200]},
        "topic_ownership": topic_ownership,
        "topic_map": topic_map,
        "target_topic_override": target_topic or None,
        "analysis_quality": _analysis_quality(page_meta),
        "disclaimer": "Readiness signals are derived from your website content only. "
                      "OmniSearchIQ does not measure actual visibility in ChatGPT, Gemini or Perplexity.",
        "computed_at": _now(),
    }
    await db.osq_audits.update_one({"id": audit_id}, {"$set": {
        "analysis": summary, "intelligence": intelligence, "intelligence_done": True}})
    await db.osq_scores.update_one({"audit_id": audit_id}, {"$set": summary}, upsert=True)
    await build_issue_groups(audit_id)
    logger.info("[intelligence] audit=%s SP=%s p4_issues=%s topics=%s", audit_id,
                summary.get("search_presence_score"), len(issues), len(topic_ownership))
    return {"summary": summary, "intelligence": intelligence}
