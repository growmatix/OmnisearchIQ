"""Deterministic crawler core for OmniSearchIQ.

Pure crawl/extract logic with NO FastAPI dependency so it can later run as a
separate external worker. Persists Audits, AuditPages and PageSnapshots with
full crawl statistics and exclusion reasons (never silently discards URLs).
"""
import asyncio
import re
import logging
from collections import deque, Counter
from urllib.parse import urlparse, urljoin, urlunparse, parse_qsl, urlencode
from urllib.robotparser import RobotFileParser
from datetime import datetime, timezone
import uuid
import xml.etree.ElementTree as ET

from bs4 import BeautifulSoup

from .config import get_db, get_platform_config
from . import netsafe
from .storage import save_snapshot

logger = logging.getLogger("omnisearchiq.crawler")

_TRACKING = re.compile(r"^(utm_|fbclid$|gclid$|gbraid$|wbraid$|mc_|ref$|fp_)", re.I)
_EXCLUDED_EXT = (
    ".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".ico", ".bmp", ".tiff",
    ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".zip", ".rar",
    ".gz", ".tar", ".mp4", ".mp3", ".avi", ".mov", ".wmv", ".css", ".js",
    ".json", ".xml", ".rss", ".woff", ".woff2", ".ttf", ".eot", ".dmg", ".exe",
)
MAX_EXCLUDED_STORE = 3000


def _now():
    return datetime.now(timezone.utc).isoformat()


def _nid():
    return str(uuid.uuid4())


def normalize_url(url, base=None):
    """Canonicalize a URL for dedup."""
    if base:
        url = urljoin(base, url)
    p = urlparse(url)
    scheme = (p.scheme or "https").lower()
    host = (p.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    port = p.port
    if port and not ((scheme == "http" and port == 80) or (scheme == "https" and port == 443)):
        netloc = f"{host}:{port}"
    else:
        netloc = host
    q = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=True) if not _TRACKING.match(k)]
    q.sort()
    query = urlencode(q)
    path = p.path or "/"
    if len(path) > 1 and path.endswith("/"):
        path = path.rstrip("/")
    return urlunparse((scheme, netloc, path, "", query, ""))


def registrable_host(url):
    h = (urlparse(url).hostname or "").lower()
    return h[4:] if h.startswith("www.") else h


def is_html(content_type):
    ct = (content_type or "").lower()
    return "text/html" in ct or "application/xhtml" in ct


def has_excluded_ext(url):
    path = urlparse(url).path.lower()
    return path.endswith(_EXCLUDED_EXT)


def _strip_ns(tag):
    return tag.split("}")[-1] if "}" in tag else tag


async def fetch_robots(client, root):
    rp = RobotFileParser()
    sitemaps = []
    robots_url = urljoin(root, "/robots.txt")
    try:
        res = await netsafe.safe_get(client, robots_url)
        if res["status_code"] == 200:
            text = res["content"].decode("utf-8", "ignore")
            rp.parse(text.splitlines())
            for line in text.splitlines():
                if line.lower().startswith("sitemap:"):
                    sitemaps.append(line.split(":", 1)[1].strip())
        else:
            rp = None
    except Exception:
        rp = None
    return rp, sitemaps


async def fetch_sitemap_urls(client, sitemap_url, limit, seen=None, depth=0):
    if seen is None:
        seen = set()
    if depth > 3 or sitemap_url in seen:
        return []
    seen.add(sitemap_url)
    urls = []
    try:
        res = await netsafe.safe_get(client, sitemap_url)
        if res["status_code"] != 200:
            return []
        root = ET.fromstring(res["content"])
        tag = _strip_ns(root.tag)
        if tag == "sitemapindex":
            for sm in root:
                loc = next((c.text for c in sm if _strip_ns(c.tag) == "loc"), None)
                if loc:
                    urls += await fetch_sitemap_urls(client, loc.strip(), limit, seen, depth + 1)
                if len(urls) >= limit:
                    break
        elif tag == "urlset":
            for u in root:
                loc = next((c.text for c in u if _strip_ns(c.tag) == "loc"), None)
                if loc:
                    urls.append(loc.strip())
                if len(urls) >= limit:
                    break
    except Exception:
        return urls
    return urls


def extract_page(html, final_url, site_host):
    soup = BeautifulSoup(html, "lxml")
    html_tag = soup.find("html")
    html_lang = html_tag.get("lang") if html_tag else None
    title = soup.title.get_text(strip=True) if soup.title else None

    def meta(name=None, prop=None):
        t = soup.find("meta", attrs={"name": name}) if name else soup.find("meta", attrs={"property": prop})
        return t.get("content").strip() if t and t.get("content") else None

    meta_description = meta(name="description")
    meta_robots = meta(name="robots")
    headings = {}
    for level in ["h1", "h2", "h3", "h4", "h5", "h6"]:
        headings[level] = [h.get_text(" ", strip=True) for h in soup.find_all(level)][:50]
    canonical = None
    link_canon = soup.find("link", rel=lambda v: v and "canonical" in v)
    if link_canon and link_canon.get("href"):
        canonical = urljoin(final_url, link_canon["href"])
    hreflang = []
    for lk in soup.find_all("link", rel=lambda v: v and "alternate" in v):
        if lk.get("hreflang"):
            hreflang.append({"lang": lk.get("hreflang"), "href": urljoin(final_url, lk.get("href", ""))})
    images = []
    for img in soup.find_all("img"):
        src = img.get("src") or img.get("data-src")
        if src:
            images.append({"src": urljoin(final_url, src), "alt": (img.get("alt") or "").strip()})
    images = images[:200]
    structured_data = []
    for s in soup.find_all("script", attrs={"type": "application/ld+json"}):
        txt = s.string or s.get_text()
        if txt:
            structured_data.append(txt.strip()[:20000])
    microdata = bool(soup.find(attrs={"itemscope": True}))
    internal_links, external_links = [], []
    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if href.startswith(("mailto:", "tel:", "javascript:", "#")):
            continue
        abs_url = urljoin(final_url, href)
        h = urlparse(abs_url).hostname or ""
        h = h[4:] if h.startswith("www.") else h
        if h == site_host:
            internal_links.append({"url": abs_url, "anchor": a.get_text(" ", strip=True)[:160]})
        elif h:
            external_links.append(abs_url)
    seen_l, dedup_links = set(), []
    for l in internal_links:
        n = normalize_url(l["url"])
        if n not in seen_l:
            seen_l.add(n)
            dedup_links.append(l)
    ext_seen, dedup_ext = set(), []
    for e in external_links:
        n = normalize_url(e)
        if n not in ext_seen:
            ext_seen.add(n)
            dedup_ext.append(e)
    for tag in soup(["script", "style", "noscript", "template", "svg"]):
        tag.decompose()
    visible_text = re.sub(r"\s+", " ", soup.get_text(" ", strip=True)).strip()
    word_count = len(visible_text.split())
    indexable = not (meta_robots and "noindex" in meta_robots.lower())
    return {
        "html_lang": html_lang, "title": title, "meta_description": meta_description,
        "meta_robots": meta_robots, "headings": headings, "canonical": canonical,
        "hreflang": hreflang, "images": images, "image_count": len(images),
        "images_missing_alt": sum(1 for i in images if not i["alt"]),
        "structured_data": structured_data,
        "has_structured_data": bool(structured_data) or microdata,
        "internal_links": dedup_links[:500], "internal_link_count": len(dedup_links),
        "external_links": dedup_ext[:500], "external_link_count": len(dedup_ext),
        "visible_text": visible_text, "word_count": word_count, "indexable": indexable,
    }


class CrawlContext:
    def __init__(self, page_limit, max_depth, concurrency, per_host_delay):
        self.page_limit = page_limit
        self.max_depth = max_depth
        self.sem = asyncio.Semaphore(concurrency)
        self.per_host_delay = per_host_delay
        self._last = 0.0
        self._lock = asyncio.Lock()

    async def rate_limit(self):
        async with self._lock:
            now = asyncio.get_event_loop().time()
            wait = self._last + self.per_host_delay - now
            if wait > 0:
                await asyncio.sleep(wait)
            self._last = asyncio.get_event_loop().time()


async def run_crawl(job, on_phase, on_progress):
    """Main crawl routine. Deterministic. Returns audit id.

    on_phase(str) and on_progress(crawled, discovered) are async callbacks.
    """
    db = get_db()
    cfg = await get_platform_config()
    website = await db.osq_websites.find_one({"id": job["website_id"]})
    page_limit = int(job.get("page_limit") or cfg.get("technical_crawl_max", 500))
    max_depth = int(cfg.get("crawl_max_depth", 5))
    discovery_safety = int(cfg.get("discovery_safety_limit", 5000))

    audit_id = job["audit_id"]
    root = website["url"]
    if not root.startswith("http"):
        root = "https://" + root
    site_host = registrable_host(root)

    await on_phase("preparing")
    client = netsafe.make_client()
    ctx = CrawlContext(page_limit, max_depth, concurrency=5,
                       per_host_delay=netsafe.CRAWLER_DELAY_MS / 1000.0)

    discovered = set()          # unique normalized URLs seen (any host)
    excluded_reasons = Counter()   # UNIQUE URL exclusions (customer-facing)
    exclusion_events = Counter()   # ALL exclusion events incl. duplicates (advanced)
    stored_excluded = {"n": 0}
    counters = {"crawled": 0, "html": 0, "failed": 0, "max_depth": 0}
    root_norm = normalize_url(root)
    robots_found = False
    sitemap_found = False

    async def record_excluded(url, reason, depth=0):
        excluded_reasons[reason] += 1
        exclusion_events[reason] += 1
        if stored_excluded["n"] < MAX_EXCLUDED_STORE:
            stored_excluded["n"] += 1
            await db.osq_audit_pages.insert_one({
                "id": _nid(), "audit_id": audit_id, "website_id": job["website_id"],
                "owner_id": job["owner_id"], "url": url, "final_url": url, "depth": depth,
                "status_code": None, "excluded": True, "crawled": False,
                "exclusion_reason": reason, "fetched_at": _now(),
            })

    def consider(url, depth):
        """Classify a newly discovered URL. Returns True if eligible to crawl."""
        n = normalize_url(url)
        if n in discovered:
            exclusion_events["duplicate normalized URL"] += 1
            return None
        discovered.add(n)
        p = urlparse(n)
        if p.scheme not in ("http", "https"):
            return ("unsupported protocol", n)
        if not p.hostname:
            return ("invalid URL", n)
        if registrable_host(n) != site_host:
            return ("external domain", n)
        if has_excluded_ext(n):
            return ("excluded extension", n)
        if depth > max_depth:
            return ("crawl depth limit", n)
        if len(discovered) > discovery_safety:
            return ("discovery safety limit", n)
        return ("__eligible__", n)

    try:
        netsafe.assert_url_safe(root_norm)
        await on_phase("reading_robots")
        rp, sitemaps = await fetch_robots(client, root)
        robots_found = rp is not None

        await on_phase("reading_sitemap")
        if not sitemaps:
            sitemaps = [urljoin(root, "/sitemap.xml")]
        sitemap_seeds = []
        for sm in sitemaps[:5]:
            try:
                sm_urls = await fetch_sitemap_urls(client, sm, discovery_safety)
                if sm_urls:
                    sitemap_found = True
                sitemap_seeds += sm_urls
            except Exception:
                pass

        await on_phase("discovering")
        frontier = deque()
        # seed root first
        r = consider(root_norm, 0)
        if r and r[0] == "__eligible__":
            frontier.append((r[1], 0))
        for u in sitemap_seeds:
            res = consider(u, 1)
            if res is None:
                continue
            reason, n = res
            if reason == "__eligible__":
                frontier.append((n, 1))
            else:
                await record_excluded(n, reason, 1)

        await on_phase("crawling")

        async def process(url, depth):
            counters["max_depth"] = max(counters["max_depth"], depth)
            if rp is not None and not rp.can_fetch(netsafe.USER_AGENT, url):
                logger.info("[crawl] robots DISALLOW url=%s", url)
                await record_excluded(url, "robots.txt blocked", depth)
                return []
            async with ctx.sem:
                await ctx.rate_limit()
                try:
                    res = await netsafe.safe_get(client, url)
                except netsafe.SSRFError as e:
                    await record_excluded(url, "SSRF/security rejection", depth)
                    logger.info("[crawl] SSRF reject url=%s err=%s", url, e)
                    return []
                except netsafe.FetchError as e:
                    counters["failed"] += 1
                    await _store_failed(db, audit_id, job, url, depth, str(e))
                    return []
                except Exception as e:
                    counters["failed"] += 1
                    await _store_failed(db, audit_id, job, url, depth, str(e))
                    return []
            status = res["status_code"]
            ctype = res["content_type"]
            counters["crawled"] += 1
            new_links = []
            if is_html(ctype) and status == 200 and res["content"]:
                html = res["content"].decode("utf-8", "ignore")
                extracted = extract_page(html, res["final_url"], site_host)
                counters["html"] += 1
                new_links = [l["url"] for l in extracted["internal_links"]]
                ext = extracted.get("external_links", [])
                await _store_page(db, audit_id, job, url, depth, status, None, res, extracted, html)
                for e in ext:
                    res_e = consider(e, depth + 1)
                    if res_e is not None and res_e[0] != "__eligible__":
                        await record_excluded(res_e[1], res_e[0], depth + 1)
            else:
                await _store_page(db, audit_id, job, url, depth, status, None, res, None, None)
            await on_progress(counters["crawled"], len(discovered))
            return [(nl, depth + 1) for nl in new_links]

        while frontier and counters["crawled"] < page_limit:
            batch = []
            while frontier and len(batch) < 8 and counters["crawled"] + len(batch) < page_limit:
                batch.append(frontier.popleft())
            results = await asyncio.gather(*[process(u, d) for (u, d) in batch])
            for links in results:
                for (nl, nd) in links:
                    res = consider(nl, nd)
                    if res is None:
                        continue
                    reason, n = res
                    if reason == "__eligible__":
                        frontier.append((n, nd))
                    else:
                        await record_excluded(n, reason, nd)

        # remaining eligible URLs not crawled because page limit was hit
        remaining = len(frontier)
        for (u, d) in list(frontier):
            exclusion_events["crawl page limit"] += 1
            if stored_excluded["n"] < MAX_EXCLUDED_STORE:
                stored_excluded["n"] += 1
                await db.osq_audit_pages.insert_one({
                    "id": _nid(), "audit_id": audit_id, "website_id": job["website_id"],
                    "owner_id": job["owner_id"], "url": u, "final_url": u, "depth": d,
                    "status_code": None, "excluded": True, "crawled": False,
                    "exclusion_reason": "crawl page limit", "limit_skipped": True,
                    "fetched_at": _now()})

        await on_phase("processing")
        unique_excluded = sum(excluded_reasons.values())
        eligible = counters["crawled"] + remaining
        stats = {
            "urls_discovered": len(discovered),
            "urls_eligible": eligible,
            "urls_crawled": counters["crawled"],
            "html_pages": counters["html"],
            "urls_excluded": unique_excluded,
            "unique_urls_excluded": unique_excluded,
            "total_exclusion_events": sum(exclusion_events.values()),
            "urls_failed": counters["failed"],
            "remaining_due_to_limit": remaining,
            "max_depth_reached": counters["max_depth"],
            "exclusion_reasons": dict(excluded_reasons),
            "robots_found": robots_found,
            "sitemap_found": sitemap_found,
            "page_limit": page_limit,
        }

        root_page = await db.osq_audit_pages.find_one({"audit_id": audit_id, "url": root_norm})
        root_status = (root_page or {}).get("status_code")
        base = {**stats, "pages_crawled": counters["crawled"], "finished_at": _now(),
                "discovered": len(discovered)}

        if counters["crawled"] == 0 and root_status in (401, 403, 429):
            msg = (f"The website returned HTTP {root_status} and denied crawler access. "
                   "This can happen because of firewall, CDN, WAF or bot-protection rules. "
                   "Allow OmniSearchIQBot in your website security configuration and run the audit again.")
            logger.info("[crawl] ACCESS_RESTRICTED audit=%s status=%s", audit_id, root_status)
            await db.osq_audits.update_one({"id": audit_id}, {"$set": {
                **base, "status": "access_restricted", "access_restricted": True,
                "restriction_status": root_status, "restriction_message": msg}})
        else:
            await db.osq_audits.update_one({"id": audit_id}, {"$set": {
                **base, "status": "complete", "access_restricted": False}})
        await on_phase("completed")
        return audit_id
    finally:
        await client.aclose()


async def _store_page(db, audit_id, job, url, depth, status, error, res, extracted, html=None):
    page_id = _nid()
    redirect_chain = res["redirect_chain"] if res else []
    final_url = res["final_url"] if res else url
    page = {
        "id": page_id, "audit_id": audit_id, "website_id": job["website_id"],
        "owner_id": job["owner_id"], "url": url, "final_url": final_url, "depth": depth,
        "status_code": status, "error": error, "crawled": True, "excluded": False,
        "redirected": bool(redirect_chain), "redirect_chain": redirect_chain,
        "content_type": res["content_type"] if res else None, "fetched_at": _now(),
    }
    if extracted:
        page.update({
            "title": extracted["title"], "meta_description": extracted["meta_description"],
            "meta_robots": extracted["meta_robots"], "canonical": extracted["canonical"],
            "html_lang": extracted["html_lang"], "h1_count": len(extracted["headings"]["h1"]),
            "word_count": extracted["word_count"], "image_count": extracted["image_count"],
            "images_missing_alt": extracted["images_missing_alt"],
            "internal_link_count": extracted["internal_link_count"],
            "external_link_count": extracted["external_link_count"],
            "has_structured_data": extracted["has_structured_data"],
            "hreflang_count": len(extracted["hreflang"]), "indexable": extracted["indexable"],
        })
    await db.osq_audit_pages.insert_one(page)
    if extracted:
        import hashlib
        _txt = (extracted.get("visible_text") or "").strip().lower()
        page["content_hash"] = hashlib.md5(_txt.encode("utf-8", "ignore")).hexdigest() if _txt else None
        page["h1_text"] = (extracted["headings"]["h1"][0] if extracted["headings"]["h1"] else None)
        await db.osq_audit_pages.update_one({"id": page_id}, {"$set": {
            "content_hash": page["content_hash"], "h1_text": page["h1_text"]}})
    if extracted is not None and html is not None:
        await save_snapshot({
            "id": _nid(), "page_id": page_id, "audit_id": audit_id,
            "website_id": job["website_id"], "url": url, "final_url": final_url,
            "html": html, "html_lang": extracted["html_lang"], "title": extracted["title"],
            "meta_description": extracted["meta_description"], "meta_robots": extracted["meta_robots"],
            "canonical": extracted["canonical"], "headings": extracted["headings"],
            "hreflang": extracted["hreflang"], "images": extracted["images"],
            "structured_data": extracted["structured_data"],
            "internal_links": extracted["internal_links"], "visible_text": extracted["visible_text"],
            "word_count": extracted["word_count"], "captured_at": _now(),
        })


async def _store_failed(db, audit_id, job, url, depth, error):
    await db.osq_audit_pages.insert_one({
        "id": _nid(), "audit_id": audit_id, "website_id": job["website_id"],
        "owner_id": job["owner_id"], "url": url, "final_url": url, "depth": depth,
        "status_code": None, "error": (error or "")[:300], "failed": True,
        "crawled": False, "excluded": False, "fetched_at": _now(),
    })
