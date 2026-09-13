"""Step 3A — Competitor Research foundation (crawl + evidence + site profile).

Reuses the approved SSRF-safe fetch (netsafe), robots handling and the Step 1A
extractor. Competitor evidence is stored in its OWN collections, never mixed
with the user's Website Audit data. Crawl once, then develop comparison
intelligence against persisted evidence (no repeated recrawls).
"""
import asyncio
import hashlib
import time
from collections import Counter
from datetime import datetime, timezone
from urllib.parse import urlparse

from ..config import get_db
from .. import netsafe
from ..crawler import fetch_robots, fetch_sitemap_urls
from . import urls as U
from .extract import parse_document, isolate_main_content

COL_RESEARCH = "osq_v2_competitor_research"
COL_COMP_PAGES = "osq_v2_competitor_pages"
CRAWLER_VERSION = "c3a.1"
EVIDENCE_VERSION = "c3a.1"

DEFAULT_MAX_PAGES = 100          # production default (configurable)
MEANINGFUL_MIN_WORDS = 120
HARD_FETCH_CAP = 260             # safety ceiling on total requests per competitor

_EXCLUDE_HINTS = ("privacy", "terms", "cookie", "login", "signin", "sign-in", "register",
                  "cart", "checkout", "account", "thank-you", "thankyou", "/tag/", "/tags/",
                  "wp-admin", "wp-login", "/feed", "unsubscribe", "sitemap", "/search")
_HIGH_HINTS = ("service", "solution", "product", "workspace", "office", "coworking", "space",
               "pricing", "plans", "membership", "location", "city", "compare", "vs",
               "case-stud", "customer", "guide", "resource", "industry", "enterprise", "meeting")


def _now():
    return datetime.now(timezone.utc).isoformat()


def _domain(url):
    u = (url or "").strip()
    if u and not u.startswith("http"):
        u = "https://" + u
    net = urlparse(u).netloc.lower()
    return net[4:] if net.startswith("www.") else net


def validate_competitor(url, primary_domain, existing):
    """Return (ok, domain_or_reason). SSRF-safe, deduped, blocks primary/self."""
    dom = _domain(url)
    if not dom or "." not in dom:
        return False, "Invalid domain"
    if dom == primary_domain:
        return False, "Cannot add the primary website as a competitor"
    if dom in existing:
        return False, "Duplicate competitor"
    try:
        netsafe.assert_url_safe("https://" + dom)   # blocks localhost/private IPs/bad schemes
    except netsafe.SSRFError:
        return False, "Unsafe or private host"
    return True, dom


def _page_type(path, headings, schema_types):
    p = path.lower()
    if p in ("", "/"):
        return "homepage"
    if any(h in p for h in ("privacy", "terms", "cookie", "login", "cart", "account", "thank")):
        return "utility"
    if any(h in p for h in ("pricing", "plans", "membership")):
        return "pricing"
    if "vs" in p or "compare" in p or "comparison" in p:
        return "comparison"
    if "case-stud" in p or "customer" in p or "success" in p:
        return "case_study"
    if any(h in p for h in ("location", "/city", "cities")):
        return "location"
    if any(h in p for h in ("service", "solution", "workspace", "office", "coworking", "space", "meeting", "enterprise")):
        return "service"
    if "product" in p:
        return "product"
    if "industr" in p:
        return "industry"
    if any(h in p for h in ("guide", "resource", "learn", "how-")):
        return "guide"
    if any(h in p for h in ("/blog", "/article", "/news", "/post")):
        return "blog"
    if "faq" in p or "support" in p or "help" in p:
        return "faq"
    if "about" in p:
        return "about"
    if "contact" in p:
        return "contact"
    if "Product" in schema_types or "Service" in schema_types:
        return "service"
    return "content"


def _priority(url, path):
    if path in ("", "/"):
        return 100
    s = 40
    low = url.lower()
    for h in _HIGH_HINTS:
        if h in low:
            s += 12
    if any(h in low for h in _EXCLUDE_HINTS):
        s -= 60
    return s


def _evidence(url, doc, main_text, page_type):
    heads = [h for h in (doc.get("headings") or []) if h][:12]
    hier = doc.get("heading_hierarchy") or []
    h1 = next((h.get("text") for h in hier if h.get("level") == 1), None)
    raw_schema = doc.get("schema") or []
    schema_types = []
    for s in (raw_schema if isinstance(raw_schema, list) else [raw_schema]):
        if isinstance(s, str):
            schema_types.append(s)
        elif isinstance(s, dict):
            t = s.get("@type") or s.get("type")
            if isinstance(t, list):
                schema_types.extend([str(x) for x in t])
            elif t:
                schema_types.append(str(t))
    return {
        "url": url,
        "title": doc.get("title"),
        "meta_description": doc.get("meta_description"),
        "h1": h1,
        "headings": heads,
        "word_count": len((main_text or "").split()),
        "page_type": page_type,
        "schema_types": schema_types if isinstance(schema_types, list) else [],
        "internal_link_count": len(doc.get("internal_links") or []),
        "has_author": bool(doc.get("author")),
        "content_excerpt": (main_text or "")[:600],
        "content_hash": hashlib.md5((main_text or "").encode("utf-8", "ignore")).hexdigest(),
    }


async def crawl_competitor(db, research_id, domain, max_pages):
    """Bounded, polite, SSRF-safe crawl of one competitor. Persists evidence.
    Returns coverage stats. Skips if fresh evidence already stored."""
    existing = await db[COL_COMP_PAGES].count_documents({"research_id": research_id, "domain": domain})
    if existing:
        return {"domain": domain, "reused": True, "meaningful_pages": existing}

    root = "https://" + domain
    client = netsafe.make_client()
    discovered, crawled, excluded = set(), 0, Counter()
    kept = []
    try:
        rp, sitemaps = await fetch_robots(client, root)
        site_host = U.registrable_host(root)
        seeds = [U.normalize_url(root)]
        for sm in (sitemaps or [])[:3]:
            try:
                seeds += await fetch_sitemap_urls(client, sm, 400)
            except Exception:
                pass
        # unique in-host seeds
        seen = set()
        queue = []
        for s in seeds:
            n = U.normalize_url(s)
            if n and U.registrable_host(n) == site_host and n not in seen:
                seen.add(n)
                discovered.add(n)
                queue.append(n)
        queue.sort(key=lambda u: -_priority(u, urlparse(u).path))

        sem = asyncio.Semaphore(6)

        async def fetch(u):
            nonlocal crawled
            if rp is not None and not rp.can_fetch(netsafe.USER_AGENT, u):
                excluded["robots blocked"] += 1
                return None
            async with sem:
                try:
                    res = await netsafe.safe_get(client, u)
                except netsafe.SSRFError:
                    excluded["unsafe"] += 1
                    return None
                except Exception:
                    excluded["fetch failed"] += 1
                    return None
            crawled += 1
            ctype = (res.get("content_type") or "").lower()
            if "html" not in ctype:
                excluded["non-html"] += 1
                return None
            html = (res.get("content") or b"").decode("utf-8", "ignore")
            final = res.get("final_url") or u
            try:
                doc = parse_document(html, final, site_host)
                main_text, _b, _n, _bb, _m = isolate_main_content(html)
            except Exception:
                excluded["parse failed"] += 1
                return None
            path = urlparse(final).path
            ptype = _page_type(path, doc.get("headings") or [], doc.get("schema") or [])
            ev = _evidence(final, doc, main_text, ptype)
            if ptype == "utility" or any(h in final.lower() for h in _EXCLUDE_HINTS):
                excluded["utility/thin"] += 1
                return {"links": doc.get("internal_links") or []}
            if ev["word_count"] < MEANINGFUL_MIN_WORDS:
                excluded["thin"] += 1
                return {"links": doc.get("internal_links") or []}
            return {"evidence": ev, "links": doc.get("internal_links") or []}

        # bounded BFS in priority waves
        while queue and len(kept) < max_pages and crawled < HARD_FETCH_CAP:
            batch = queue[:8]
            queue = queue[8:]
            results = await asyncio.gather(*[fetch(u) for u in batch])
            new = []
            for r in results:
                if not r:
                    continue
                if r.get("evidence") and len(kept) < max_pages:
                    kept.append(r["evidence"])
                for ln in r.get("links", []):
                    href = ln if isinstance(ln, str) else (ln.get("url") or ln.get("href"))
                    n = U.normalize_url(href, root) if href else None
                    if n and U.registrable_host(n) == site_host and n not in seen:
                        seen.add(n)
                        discovered.add(n)
                        new.append(n)
            queue = sorted(set(queue + new), key=lambda u: -_priority(u, urlparse(u).path))
    finally:
        await client.aclose()

    if kept:
        docs = [{**e, "research_id": research_id, "domain": domain,
                 "crawler_version": CRAWLER_VERSION, "evidence_version": EVIDENCE_VERSION,
                 "crawled_at": _now()} for e in kept]
        for i in range(0, len(docs), 100):
            await db[COL_COMP_PAGES].insert_many(docs[i:i + 100])

    return {"domain": domain, "reused": False, "pages_discovered": len(discovered),
            "pages_crawled": crawled, "meaningful_pages": len(kept),
            "excluded": dict(excluded), "crawl_budget": max_pages,
            "coverage_confidence": _coverage_conf(len(kept), len(discovered))}


def _coverage_conf(meaningful, discovered):
    if meaningful == 0:
        return "INSUFFICIENT_EVIDENCE"
    if meaningful >= 25:
        return "HIGH_CONFIDENCE"
    if meaningful >= 10:
        return "MODERATE_CONFIDENCE"
    return "LOW_CONFIDENCE"


def build_profile(domain, pages):
    """Deterministic competitor site profile from stored evidence (ZERO AI)."""
    type_mix = Counter(p.get("page_type") for p in pages)
    schema = Counter(s for p in pages for s in (p.get("schema_types") or []))
    # crude topic signal from headings + titles
    tokens = Counter()
    for p in pages:
        text = " ".join([(p.get("title") or "")] + (p.get("headings") or []))
        for w in text.lower().replace("|", " ").replace("-", " ").split():
            if len(w) > 3 and w.isalpha():
                tokens[w] += 1
    themes = [w for w, _ in tokens.most_common(20)]
    locations = sorted({p["url"] for p in pages if p.get("page_type") == "location"})
    return {
        "domain": domain,
        "meaningful_pages": len(pages),
        "page_type_mix": dict(type_mix),
        "schema_types": dict(schema),
        "primary_themes": themes,
        "location_pages": len(locations),
        "has_pricing": type_mix.get("pricing", 0) > 0,
        "has_comparison": type_mix.get("comparison", 0) > 0,
        "has_case_studies": type_mix.get("case_study", 0) > 0,
        "has_guides": type_mix.get("guide", 0) + type_mix.get("blog", 0),
        "coverage_confidence": _coverage_conf(len(pages), len(pages)),
    }
