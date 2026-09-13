"""Phase 3 deterministic Rule Engine + Scoring for OmniSearchIQ.

Consumes crawler output (osq_audit_pages + osq_page_snapshots) and produces
osq_issues (evidence + real URLs + verification logic) and osq_scores.
Categories implemented: Technical, On-Page, Content, Images, Internal Linking,
Structured Data, Trust. Everything is deterministic. NO LLM.
"""
import json
import logging
import re
from collections import Counter, defaultdict
from urllib.parse import urlparse
from datetime import datetime, timezone
import uuid

from .config import get_db, get_platform_config

logger = logging.getLogger("omnisearchiq.analysis")

RULES_VERSION = "1.0"
SEV_POINTS = {"Critical": 10, "High": 7, "Medium": 4, "Low": 2, "Opportunity": 1}

# category key -> default weight (from rulebook; only implemented cats used/renormalised)
CATEGORY_WEIGHTS = {
    "technical": 18, "on_page": 10, "content": 10, "internal_linking": 6,
    "structured_data": 4, "trust": 4,
}
# images roll up into on_page display but scored under technical-ish; keep separate light cat
CATEGORY_WEIGHTS["images"] = 3

# rule registry: id -> (name, category, severity)
RULES = {
    "TECH-001": ("Non-200 Internal Page", "technical", "High"),
    "TECH-003": ("Server Error", "technical", "Critical"),
    "TECH-004": ("Redirect Chain", "technical", "Medium"),
    "TECH-005": ("Redirect Loop", "technical", "Critical"),
    "TECH-007": ("HTTP Page on HTTPS Site", "technical", "High"),
    "TECH-009": ("Missing Canonical", "technical", "Medium"),
    "TECH-012": ("Canonical Points to Redirect", "technical", "High"),
    "TECH-014": ("Unexpected Non-Self Canonical", "technical", "Medium"),
    "TECH-023": ("Unexpected Noindex on Important Page", "technical", "Critical"),
    "TECH-025": ("Excessive Crawl Depth", "technical", "Medium"),
    "TECH-028": ("Duplicate URL Variants", "technical", "High"),
    "TECH-031": ("Missing HTML Language", "technical", "Low"),
    "TECH-002": ("Broken Internal Link", "technical", "High"),
    "ONPAGE-001": ("Missing Title", "on_page", "High"),
    "ONPAGE-002": ("Duplicate Title", "on_page", "High"),
    "ONPAGE-003": ("Very Short Title", "on_page", "Low"),
    "ONPAGE-004": ("Excessively Long Title", "on_page", "Low"),
    "ONPAGE-005": ("Generic Title", "on_page", "Medium"),
    "ONPAGE-007": ("Missing Meta Description", "on_page", "Low"),
    "ONPAGE-008": ("Duplicate Meta Description", "on_page", "Medium"),
    "ONPAGE-010": ("Missing H1", "on_page", "High"),
    "ONPAGE-012": ("Duplicate H1 Across Important Pages", "on_page", "Medium"),
    "ONPAGE-016": ("Primary Topic Missing From Main Content", "on_page", "High"),
    "CONTENT-001": ("Extremely Thin Content", "content", "High"),
    "CONTENT-002": ("Low Content Depth", "content", "Medium"),
    "CONTENT-003": ("Exact Duplicate Content", "content", "High"),
    "IMAGE-002": ("Missing Alt Attribute", "images", "Low"),
    "IMAGE-008": ("Repeated Image Alt Text", "images", "Low"),
    "LINK-001": ("Orphan Page", "internal_linking", "High"),
    "LINK-006": ("Generic Anchor Text Overuse", "internal_linking", "Medium"),
    "SCHEMA-001": ("Invalid JSON-LD Syntax", "structured_data", "High"),
    "SCHEMA-003": ("Missing Organization Schema", "structured_data", "Opportunity"),
    "TRUST-001": ("Missing About Page", "trust", "Medium"),
    "TRUST-002": ("Missing Contact Information", "trust", "Medium"),
}

VERIFICATION = {
    "TECH-001": "Recrawl returns HTTP 2xx for the URL.",
    "TECH-003": "Recrawl returns non-5xx status.",
    "TECH-004": "Redirect chain length <= 1.",
    "TECH-005": "No repeated URL in the redirect chain.",
    "TECH-007": "Page URL uses https on an https site.",
    "TECH-009": "A canonical link is present.",
    "TECH-012": "Canonical target returns 2xx (not a redirect).",
    "TECH-014": "Canonical points to the page's own URL (or is intended).",
    "TECH-023": "Important page no longer carries noindex.",
    "TECH-025": "Page reachable within the configured depth.",
    "TECH-028": "Only one canonical variant of the URL is indexable.",
    "TECH-031": "html lang attribute present.",
    "TECH-002": "Linked internal URL returns 2xx.",
    "ONPAGE-001": "Page has a non-empty <title>.",
    "ONPAGE-002": "Title is unique across important pages.",
    "ONPAGE-003": "Title length >= 20 chars.",
    "ONPAGE-004": "Title length <= 65 chars.",
    "ONPAGE-005": "Title is specific (not a generic placeholder).",
    "ONPAGE-007": "Meta description present.",
    "ONPAGE-008": "Meta description is unique.",
    "ONPAGE-010": "Page has exactly one H1.",
    "ONPAGE-012": "H1 is unique across important pages.",
    "ONPAGE-016": "Primary-topic terms appear in the main content.",
    "CONTENT-001": "Word count >= 150.",
    "CONTENT-002": "Word count >= 400 for the page type.",
    "CONTENT-003": "Content hash is unique across pages.",
    "IMAGE-002": "All informative images have alt text.",
    "IMAGE-008": "Alt text is not duplicated across many images.",
    "LINK-001": "Page receives at least one internal link.",
    "LINK-006": "Anchor text is descriptive (not 'click here').",
    "SCHEMA-001": "All JSON-LD blocks parse as valid JSON.",
    "SCHEMA-003": "Organization/LocalBusiness schema present on homepage.",
    "TRUST-001": "An About page exists.",
    "TRUST-002": "Contact information/page exists.",
}

GENERIC_TITLES = {"home", "untitled", "home page", "welcome", "index", "new page"}
GENERIC_ANCHORS = {"click here", "read more", "here", "learn more", "more", "link", "this"}


def _now():
    return datetime.now(timezone.utc).isoformat()


def _nid():
    return str(uuid.uuid4())


def classify_page(page, site_host, brand=""):
    """Deterministic page type + primary/secondary search intent + importance.
    Returns dict: page_type, intent, intent_secondary, importance."""
    url = (page.get("url") or "").lower()
    path = urlparse(url).path
    title = (page.get("title") or "").lower()
    h1 = (page.get("h1_text") or "").lower()
    blob = f"{path} {title} {h1}"
    depth = page.get("depth", 0)

    has_vs = (" vs " in f" {title} ") or ("-vs-" in path) or (" versus " in blob)
    has_in_loc = bool(re.search(r"\bin\s+[a-z]", title)) or bool(re.search(r"-in-[a-z]", path))
    is_blog = any(k in path for k in ("/blog/", "/insights/", "/articles/", "/article/", "/news/", "/resources/", "/post/"))
    is_service = any(k in path for k in ("/service", "/solutions", "/workspace", "/office", "/coworking", "/desk", "/space")) or "services" in title
    is_product = any(k in path for k in ("/product", "/shop", "/item", "/plans", "/pricing"))

    ptype = "Other"
    if path in ("", "/"):
        ptype = "Homepage"
    elif any(k in path for k in ("/contact",)):
        ptype = "Contact"
    elif any(k in path for k in ("/about", "/about-us", "/team", "/who-we-are")):
        ptype = "About"
    elif any(k in path for k in ("/privacy", "/terms", "/legal", "/disclaimer", "/refund", "/cookie")):
        ptype = "Legal"
    elif any(k in path for k in ("/author/", "/authors/")):
        ptype = "Author"
    elif any(k in blob for k in ("/faq", "faqs", "frequently asked")):
        ptype = "FAQ"
    elif has_vs:
        ptype = "Comparison"
    elif is_blog:
        if any(k in blob for k in ("how to", "how-to", "/guide", "guide", "tutorial", "step by step")):
            ptype = "Guide"
        elif re.search(r"\b(top|best)\b|\b\d+\s+(ways|tips|things|reasons|types)\b", title) or re.search(r"/\d+-", path):
            ptype = "List"
        elif any(k in blob for k in ("case study", "case-study", "success story")):
            ptype = "Case Study"
        else:
            ptype = "Article"
    elif is_service and has_in_loc:
        ptype = "Service + Location"
    elif has_in_loc and any(k in blob for k in ("office", "space", "coworking", "desk", "workspace", "location", "near")):
        ptype = "Location"
    elif is_service:
        ptype = "Service"
    elif is_product:
        ptype = "Product"
    elif any(k in path for k in ("/category", "/collection", "/topics")):
        ptype = "Category"

    # ---- intent (primary + secondary) ----
    intent, intent_secondary = "Informational", None
    if any(k in blob for k in ("buy", "cart", "checkout", "sign-up", "signup", "order", "book ", "book-", "get-started", "get started", "free trial", "demo", "quote")):
        intent, intent_secondary = "Transactional", ("Local" if has_in_loc else "Commercial")
    elif ptype in ("Service + Location", "Location"):
        intent, intent_secondary = "Commercial", "Local"
    elif ptype == "Comparison":
        intent, intent_secondary = "Commercial", "Informational"
    elif ptype in ("Service", "Product", "Category") or any(k in blob for k in ("pricing", "plans", "best ", "review", "top ", "alternatives", "solutions")):
        intent, intent_secondary = "Commercial", ("Local" if has_in_loc else None)
    elif ptype in ("Homepage", "About") or any(k in path for k in ("/login", "/account", "/dashboard")):
        intent = "Navigational"
    elif ptype in ("Article", "Guide", "List", "FAQ", "Case Study") or any(k in blob for k in ("what is", "what-is", "how does", "why ", "how to")):
        intent, intent_secondary = "Informational", ("Commercial" if is_service else None)
    if has_in_loc and intent != "Local" and intent_secondary != "Local":
        intent_secondary = intent_secondary or "Local"

    inl = page.get("_inbound", 0)
    imp = max(0, 40 - depth * 12) + min(40, inl * 4)
    if ptype == "Homepage":
        imp += 25
    if ptype in ("Service", "Service + Location", "Product", "Category", "Location"):
        imp += 12
    importance = max(0, min(100, imp))
    return {"page_type": ptype, "intent": intent, "intent_secondary": intent_secondary, "importance": importance}


def primary_topic(page):
    """Foundation: derive a primary topic phrase + confidence from title/H1/URL."""
    title = (page.get("title") or "").strip()
    h1 = (page.get("h1_text") or "").strip()
    signals = 0
    if title:
        signals += 25
    if h1:
        signals += 20
    if page.get("url"):
        signals += 15
    topic = title or h1 or urlparse(page.get("url", "")).path.strip("/").replace("-", " ")
    # cheap term set from title+h1
    import re
    terms = re.findall(r"[a-z0-9]{3,}", (title + " " + h1).lower())
    return {
        "detected_primary_topic": topic[:120],
        "confidence": min(100, signals),
        "terms": list(dict.fromkeys(terms))[:12],
    }


def _priority(severity, importance):
    if severity == "Critical":
        return "Fix First" if importance >= 50 else "High Impact"
    if severity == "High":
        return "High Impact" if importance >= 50 else "Strategic"
    if severity == "Medium":
        return "Strategic"
    if severity == "Opportunity":
        return "Quick Win"
    return "Maintenance"


async def analyze_audit(audit_id):
    db = get_db()
    audit = await db.osq_audits.find_one({"id": audit_id})
    if not audit:
        return
    website = await db.osq_websites.find_one({"id": audit["website_id"]})
    site_host = urlparse(website["url"] if website["url"].startswith("http") else "https://" + website["url"]).hostname or ""
    site_host = site_host[4:] if site_host.startswith("www.") else site_host
    site_scheme = "https"  # normalize_url forces https unless explicit

    # crawled HTML pages (status 200, not excluded/failed)
    pages = await db.osq_audit_pages.find(
        {"audit_id": audit_id, "excluded": {"$ne": True}, "failed": {"$ne": True}}
    ).to_list(5000)

    # status map by normalized url for link checks
    def norm(u):
        p = urlparse(u)
        h = (p.hostname or "").lower()
        h = h[4:] if h.startswith("www.") else h
        path = p.path or "/"
        if len(path) > 1 and path.endswith("/"):
            path = path.rstrip("/")
        return f"{h}{path}"
    status_by_url = {norm(p["url"]): p.get("status_code") for p in pages}

    # load snapshots (light projection) for links/images/schema
    snaps = await db.osq_page_snapshots.find(
        {"audit_id": audit_id},
        {"page_id": 1, "url": 1, "internal_links": 1, "images": 1, "structured_data": 1, "headings": 1},
    ).to_list(5000)
    snap_by_pid = {s["page_id"]: s for s in snaps}

    # inbound link counts (for orphan + importance)
    inbound = Counter()
    for s in snaps:
        for l in (s.get("internal_links") or []):
            inbound[norm(l["url"])] += 1
    for p in pages:
        p["_inbound"] = inbound.get(norm(p["url"]), 0)

    html_pages = [p for p in pages if (p.get("status_code") == 200 and (p.get("content_type") or "").find("html") >= 0)]

    # ignore rules
    ignores = await db.osq_ignores.find({"website_id": audit["website_id"]}).to_list(1000)

    def is_ignored(rule_id, url):
        for ig in ignores:
            if ig.get("rule_id") and ig["rule_id"] != rule_id:
                continue
            sc = ig.get("scope")
            if sc == "rule":  # rule globally
                if not ig.get("url") and not ig.get("directory"):
                    return True
            if sc == "url" and norm(ig.get("url", "")) == norm(url):
                return True
            if sc == "directory" and ig.get("directory") and urlparse(url).path.startswith(ig["directory"]):
                return True
            if sc == "issue":
                continue  # handled per-issue id elsewhere
        return False

    # classify pages
    for p in pages:
        c = classify_page(p, site_host)
        p["_ptype"], p["_intent"], p["_importance"] = c["page_type"], c["intent"], c["importance"]
        p["_intent2"] = c["intent_secondary"]

    issues = []

    def add(rule_id, page, evidence):
        name, cat, sev = RULES[rule_id]
        url = page.get("url") if isinstance(page, dict) else page
        if is_ignored(rule_id, url):
            return
        imp = page.get("_importance", 0) if isinstance(page, dict) else 0
        issues.append({
            "rule_id": rule_id, "rule_version": RULES_VERSION, "name": name,
            "category": cat, "severity": sev, "url": url, "evidence": evidence,
            "priority": _priority(sev, imp), "verification": VERIFICATION.get(rule_id, ""),
            "importance": imp,
        })

    IMPORTANT = lambda p: p.get("_importance", 0) >= 40 or p.get("_ptype") == "Homepage"

    # ---- Technical ----
    for p in pages:
        sc = p.get("status_code")
        u = p["url"]
        if sc and sc >= 500:
            add("TECH-003", p, {"status_code": sc})
        elif sc and (sc >= 400):
            add("TECH-001", p, {"status_code": sc})
        chain = p.get("redirect_chain") or []
        if len(chain) >= 2:
            add("TECH-004", p, {"hops": len(chain), "chain": [c[1] for c in chain][:5]})
        urls_in_chain = [c[1] for c in chain]
        if len(urls_in_chain) != len(set(urls_in_chain)) and urls_in_chain:
            add("TECH-005", p, {"chain": urls_in_chain[:6]})
        if u.startswith("http://"):
            add("TECH-007", p, {"url": u})
        if p.get("depth", 0) > 5:
            add("TECH-025", p, {"depth": p["depth"]})
        if not p.get("html_lang") and sc == 200 and "html" in (p.get("content_type") or ""):
            add("TECH-031", p, {"html_lang": None})
        # canonical checks (200 html pages)
        if sc == 200 and "html" in (p.get("content_type") or ""):
            canon = p.get("canonical")
            if not canon:
                add("TECH-009", p, {"canonical": None})
            else:
                cn = norm(canon)
                if cn in status_by_url and status_by_url[cn] and status_by_url[cn] >= 300 and status_by_url[cn] < 400:
                    add("TECH-012", p, {"canonical": canon, "target_status": status_by_url[cn]})
                elif cn != norm(u):
                    add("TECH-014", p, {"canonical": canon, "page": u})
        # unexpected noindex on important page
        mr = (p.get("meta_robots") or "").lower()
        if "noindex" in mr and IMPORTANT(p):
            add("TECH-023", p, {"meta_robots": p.get("meta_robots"), "importance": p["_importance"]})

    # duplicate URL variants (same normalized path, different raw)
    variants = defaultdict(list)
    for p in pages:
        variants[norm(p["url"])].append(p["url"])
    for n, raws in variants.items():
        if len(set(raws)) > 1:
            add("TECH-028", {"url": raws[0], "_importance": 40}, {"variants": list(set(raws))[:5]})

    # broken internal links (link target crawled and >=400)
    for s in snaps:
        src = s["url"]
        seen = set()
        for l in (s.get("internal_links") or []):
            tn = norm(l["url"])
            if tn in seen:
                continue
            seen.add(tn)
            st = status_by_url.get(tn)
            if st and st >= 400:
                add("TECH-002", {"url": src, "_importance": 40}, {"broken_target": l["url"], "target_status": st})
                break  # one occurrence per source page (avoid flooding)

    # ---- On-Page ----
    titles = defaultdict(list)
    metas = defaultdict(list)
    h1s = defaultdict(list)
    for p in html_pages:
        t = (p.get("title") or "").strip()
        if not t:
            add("ONPAGE-001", p, {"title": None})
        else:
            if len(t) < 20:
                add("ONPAGE-003", p, {"title": t, "length": len(t)})
            if len(t) > 65:
                add("ONPAGE-004", p, {"title": t, "length": len(t)})
            if t.strip().lower() in GENERIC_TITLES:
                add("ONPAGE-005", p, {"title": t})
            titles[t.lower()].append(p)
        md = (p.get("meta_description") or "").strip()
        if not md:
            add("ONPAGE-007", p, {"meta_description": None})
        else:
            metas[md.lower()].append(p)
        if not p.get("h1_count"):
            add("ONPAGE-010", p, {"h1_count": 0})
        h1 = (p.get("h1_text") or "").strip().lower()
        if h1 and IMPORTANT(p):
            h1s[h1].append(p)
        # primary topic in content
        pt = primary_topic(p)
        # cannot cheaply check body here without visible_text; use word_count + title presence proxy
    for t, ps in titles.items():
        if len(ps) > 1:
            for p in ps:
                add("ONPAGE-002", p, {"duplicate_title": t, "count": len(ps)})
    for m, ps in metas.items():
        if len(ps) > 1:
            for p in ps:
                add("ONPAGE-008", p, {"duplicate_meta": m[:80], "count": len(ps)})
    for h, ps in h1s.items():
        if len(ps) > 1:
            for p in ps:
                add("ONPAGE-012", p, {"duplicate_h1": h[:80], "count": len(ps)})

    # ---- Content ----
    hashes = defaultdict(list)
    for p in html_pages:
        wc = p.get("word_count")
        if wc is not None:
            if wc < 150:
                add("CONTENT-001", p, {"word_count": wc})
            elif wc < 400:
                add("CONTENT-002", p, {"word_count": wc})
        if p.get("content_hash"):
            hashes[p["content_hash"]].append(p)
    for h, ps in hashes.items():
        if len(ps) > 1:
            for p in ps:
                add("CONTENT-003", p, {"duplicate_of": [x["url"] for x in ps if x["url"] != p["url"]][:4]})

    # ---- Images ----
    for p in html_pages:
        s = snap_by_pid.get(p["id"])
        if not s:
            if p.get("images_missing_alt"):
                add("IMAGE-002", p, {"missing_alt": p["images_missing_alt"], "total": p.get("image_count")})
            continue
        imgs = s.get("images") or []
        missing = [i["src"] for i in imgs if not i.get("alt")]
        if missing:
            add("IMAGE-002", p, {"missing_alt": len(missing), "examples": missing[:3]})
        alts = [i.get("alt") for i in imgs if i.get("alt")]
        rep = [a for a, c in Counter(alts).items() if c >= 3]
        if rep:
            add("IMAGE-008", p, {"repeated_alt": rep[:3]})

    # ---- Internal Linking ----
    for p in html_pages:
        if p.get("_ptype") != "Homepage" and inbound.get(norm(p["url"]), 0) == 0:
            add("LINK-001", p, {"inbound_links": 0})
    for s in snaps:
        generic = [l["anchor"] for l in (s.get("internal_links") or []) if (l.get("anchor") or "").strip().lower() in GENERIC_ANCHORS]
        if len(generic) >= 3:
            add("LINK-006", {"url": s["url"], "_importance": 30}, {"generic_anchors": len(generic), "examples": generic[:4]})

    # ---- Structured Data ----
    homepage = next((p for p in html_pages if p.get("_ptype") == "Homepage"), None)
    org_schema_found = False
    for p in html_pages:
        s = snap_by_pid.get(p["id"])
        if not s:
            continue
        for block in (s.get("structured_data") or []):
            try:
                data = json.loads(block)
                txt = json.dumps(data).lower()
                if '"organization"' in txt or '"localbusiness"' in txt:
                    org_schema_found = True
            except Exception:
                add("SCHEMA-001", p, {"invalid_jsonld": block[:120]})
                break
    if homepage and not org_schema_found:
        add("SCHEMA-003", homepage, {"organization_schema": False})

    # ---- Trust ----
    paths = {urlparse(p["url"]).path.lower() for p in pages}
    has_about = any("about" in pth for pth in paths)
    has_contact = any("contact" in pth for pth in paths)
    if homepage and not has_about:
        add("TRUST-001", homepage, {"about_page": False})
    if homepage and not has_contact:
        add("TRUST-002", homepage, {"contact_page": False})

    # ---------- lifecycle vs previous complete audit ----------
    prev = await db.osq_audits.find_one(
        {"website_id": audit["website_id"], "status": {"$in": ["complete"]},
         "sequence": {"$lt": audit.get("sequence", 1)}}, sort=[("sequence", -1)])
    prev_issues = {}
    if prev:
        for it in await db.osq_issues.find({"audit_id": prev["id"]}).to_list(10000):
            prev_issues[(it["rule_id"], it["url"])] = it

    now = _now()
    current_keys = set()
    for it in issues:
        key = (it["rule_id"], it["url"])
        current_keys.add(key)
        old = prev_issues.get(key)
        if old is None:
            it["status"] = "new"
            it["first_detected"] = now
            it["occurrence_count"] = 1
        elif old.get("status") == "fixed":
            it["status"] = "recurring"
            it["first_detected"] = old.get("first_detected", now)
            it["occurrence_count"] = old.get("occurrence_count", 1) + 1
        else:
            it["status"] = "open"
            it["first_detected"] = old.get("first_detected", now)
            it["occurrence_count"] = old.get("occurrence_count", 1) + 1
        it.update({"id": _nid(), "audit_id": audit_id, "website_id": audit["website_id"],
                   "owner_id": audit["owner_id"], "last_detected": now})

    # fixed issues: present before (active), absent now
    for key, old in prev_issues.items():
        if key not in current_keys and old.get("status") in ("new", "open", "recurring"):
            name, cat, sev = RULES.get(old["rule_id"], (old.get("name", ""), old.get("category", ""), old.get("severity", "Low")))
            issues.append({
                "id": _nid(), "audit_id": audit_id, "website_id": audit["website_id"],
                "owner_id": audit["owner_id"], "rule_id": old["rule_id"], "rule_version": RULES_VERSION,
                "name": name, "category": cat, "severity": sev, "url": old["url"],
                "evidence": {}, "priority": "Maintenance", "verification": VERIFICATION.get(old["rule_id"], ""),
                "status": "fixed", "first_detected": old.get("first_detected", now),
                "last_detected": old.get("last_detected", now), "fixed_date": now,
                "occurrence_count": old.get("occurrence_count", 1), "importance": 0,
            })

    # persist issues (replace any existing for this audit for idempotency)
    await db.osq_issues.delete_many({"audit_id": audit_id})
    if issues:
        await db.osq_issues.insert_many(issues)

    # ---------- deterministic scoring (prevalence-based, auditable) ----------
    from .scoring import compute_scores
    eligible = len(html_pages)
    queued = await db.osq_audit_pages.count_documents(
        {"audit_id": audit_id, "excluded": {"$ne": True},
         "failed": {"$ne": True}, "crawled": {"$ne": True}})
    targeted = eligible + queued
    summary = compute_scores(issues, eligible, targeted)
    summary["rules_version"] = RULES_VERSION
    summary["analyzed_at"] = now
    summary["audit_version"] = audit.get("sequence", 1)

    await db.osq_audits.update_one({"id": audit_id}, {"$set": {
        "analysis": summary, "analyzed": True}})
    await db.osq_scores.delete_many({"audit_id": audit_id})
    await db.osq_scores.insert_one({"id": _nid(), "audit_id": audit_id,
                                    "website_id": audit["website_id"], **summary})
    logger.info("[analysis] audit=%s SP=%s issues=%s", audit_id,
                summary.get("search_presence_score"), len(issues))
    return summary
