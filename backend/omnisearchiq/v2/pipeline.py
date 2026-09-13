"""V2 crawl + evidence pipeline (Step 1A).

Two passes:
  1) CRAWLING  — SSRF-safe fetch of every eligible page; records crawl facts,
     raw snapshot and per-page DOM extraction; logs every URL in the ledger.
  2) EXTRACTING — cross-page boilerplate detection, main-content finalisation,
     link graph, architecture signals; assembles + persists PageKnowledge.

Finishes at READY_FOR_AI. No scoring, no recommendations, no AI.
"""
import asyncio
import logging
import re
import time
import uuid
from collections import Counter, deque, defaultdict
from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse

from ..config import get_db, get_platform_config
from .. import netsafe
from ..crawler import fetch_robots, fetch_sitemap_urls
from ..storage import save_snapshot
from . import (AUDIT_ENGINE_VERSION, CRAWLER_VERSION, EXTRACTOR_VERSION,
               COL_URLS, COL_PAGES, COL_LINKS, COL_SITE,
               CRAWLING, EXTRACTING, READY_FOR_AI, PARTIAL, FAILED)
from . import urls as U
from . import extract as X
from . import evidence as EV

logger = logging.getLogger("omnisearchiq.v2")

DISCOVERY_SAFETY = 5000
CONCURRENCY = 5


def _now():
    return datetime.now(timezone.utc).isoformat()


def _nid():
    return str(uuid.uuid4())


class _Ctx:
    def __init__(self, concurrency, delay):
        self.sem = asyncio.Semaphore(concurrency)
        self.delay = delay
        self._last = 0.0
        self._lock = asyncio.Lock()

    async def throttle(self):
        async with self._lock:
            now = asyncio.get_event_loop().time()
            wait = self._last + self.delay - now
            if wait > 0:
                await asyncio.sleep(wait)
            self._last = asyncio.get_event_loop().time()


async def run_v2_audit(job, on_phase, on_progress):
    """Entry point invoked by the worker for engine_version == 2.0 jobs."""
    db = get_db()
    cfg = await get_platform_config()
    audit_id = job["audit_id"]
    website = await db.osq_websites.find_one({"id": job["website_id"]})
    root = website["url"]
    if not root.startswith("http"):
        root = "https://" + root
    site_host = U.registrable_host(root)
    page_limit = int(job.get("page_limit") or cfg.get("technical_crawl_max", 500))
    max_depth = int(cfg.get("crawl_max_depth", 5))

    await _set_audit(db, audit_id, status=CRAWLING, current_stage="Discovering URLs",
                     started_at=_now())
    await on_phase(CRAWLING)

    client = netsafe.make_client()
    ctx = _Ctx(CONCURRENCY, netsafe.CRAWLER_DELAY_MS / 1000.0)

    discovered = set()
    ledger_written = set()
    exclusion_events = Counter()
    unique_excluded = set()
    sitemap_urls = set()
    counters = {"crawled": 0, "html": 0, "failed": 0, "max_depth": 0}
    pages_work = []   # in-memory working records for pass 2

    async def log_url(normalized, classification, elig, depth, extra=None):
        doc = {
            "id": _nid(), "audit_id": audit_id, "website_id": job["website_id"],
            "owner_id": job["owner_id"], "engine_version": AUDIT_ENGINE_VERSION,
            "url": normalized, "classification": classification, "depth": depth,
            "eligible_for_crawl": elig["eligible_for_crawl"],
            "eligible_for_analysis": elig["eligible_for_analysis"],
            "eligibility_reason": elig["eligibility_reason"],
            "in_sitemap": normalized in sitemap_urls,
            "crawl_status": "pending", "logged_at": _now(),
        }
        if extra:
            doc.update(extra)
        await db[COL_URLS].insert_one(doc)

    try:
        netsafe.assert_url_safe(U.normalize_url(root))
        await _set_audit(db, audit_id, current_stage="Reading robots.txt")
        rp, sitemaps = await fetch_robots(client, root)
        robots_found = rp is not None

        await _set_audit(db, audit_id, current_stage="Reading sitemap")
        if not sitemaps:
            sitemaps = [urljoin(root, "/sitemap.xml")]
        sitemap_found = False
        for sm in sitemaps[:5]:
            try:
                found = await fetch_sitemap_urls(client, sm, DISCOVERY_SAFETY)
                if found:
                    sitemap_found = True
                for u in found:
                    sitemap_urls.add(U.normalize_url(u))
            except Exception:
                pass

        # ---- frontier seeding ----
        frontier = deque()
        root_norm = U.normalize_url(root)
        discovered.add(root_norm)
        frontier.append((root_norm, 0))
        for u in sitemap_urls:
            if u in discovered:
                continue
            discovered.add(u)
            cls = U.classify_url(u, u, site_host)
            elig = U.eligibility(cls, u, site_host, 1, max_depth, False,
                                 robots_ok=(rp is None or rp.can_fetch(netsafe.USER_AGENT, u)))
            if elig["eligible_for_crawl"]:
                frontier.append((u, 1))
            else:
                exclusion_events[elig["eligibility_reason"]] += 1
                unique_excluded.add(u)
                await log_url(u, cls, elig, 1)
                ledger_written.add(u)

        await _set_audit(db, audit_id, current_stage="Crawling pages")

        async def fetch_one(url, depth):
            counters["max_depth"] = max(counters["max_depth"], depth)
            if rp is not None and not rp.can_fetch(netsafe.USER_AGENT, url):
                elig = {"eligible_for_crawl": False, "eligible_for_analysis": False,
                        "eligibility_reason": "robots.txt blocked"}
                exclusion_events["robots.txt blocked"] += 1
                unique_excluded.add(url)
                await log_url(url, U.INTERNAL_HTML, elig, depth)
                return []
            async with ctx.sem:
                await ctx.throttle()
                t0 = time.perf_counter()
                try:
                    res = await netsafe.safe_get(client, url)
                except netsafe.SSRFError:
                    counters["failed"] += 1
                    await _log_failed(db, log_url, url, depth, "SSRF/security rejection")
                    return []
                except (netsafe.FetchError, Exception) as e:
                    counters["failed"] += 1
                    await _log_failed(db, log_url, url, depth, str(e)[:200])
                    return []
                elapsed = int((time.perf_counter() - t0) * 1000)
            status = res["status_code"]
            ctype = (res["content_type"] or "")
            size = len(res["content"] or b"")
            counters["crawled"] += 1
            is_html = "text/html" in ctype.lower() or "application/xhtml" in ctype.lower()
            crawl_facts = {
                "requested_url": url, "final_url": res["final_url"], "status_code": status,
                "redirect_chain": [{"status": s, "url": u} for (s, u) in res["redirect_chain"]],
                "redirect_count": len(res["redirect_chain"]), "content_type": ctype.split(";")[0],
                "response_size": size, "response_time_ms": elapsed,
                "https": res["final_url"].startswith("https://"),
                "crawl_timestamp": _now(), "waf": res.get("waf"),
            }
            new_links = []
            if is_html and status == 200 and res["content"]:
                html = res["content"].decode("utf-8", "ignore")
                doc = X.parse_document(html, res["final_url"], site_host)
                main_text, boiler_text, main_node, boiler_blocks, method = X.isolate_main_content(html)
                blocks = X.segment_blocks(main_node)
                main_hier = [h for h in doc["heading_hierarchy"]
                             if h.get("region") not in ("navigation", "header", "footer", "chrome")]
                boiler_headings = [h for h in doc["heading_hierarchy"]
                                   if h.get("region") in ("navigation", "header", "footer", "chrome")]
                main_headings = {
                    "h1": [h["text"] for h in main_hier if h["level"] == 1][:60],
                    "h2": [h["text"] for h in main_hier if h["level"] == 2][:60],
                    "h3": [h["text"] for h in main_hier if h["level"] == 3][:60],
                    "hierarchy": main_hier,
                }
                doc["_blocks"] = blocks
                url_path = urlparse(U.normalize_url(url)).path
                evidence = EV.extract_evidence(main_node, doc, boiler_blocks, doc["schema"], url_path, site_host)
                doc.pop("_blocks", None)
                counters["html"] += 1
                page_id = _nid()
                await save_snapshot({
                    "id": _nid(), "page_id": page_id, "audit_id": audit_id,
                    "website_id": job["website_id"], "engine_version": AUDIT_ENGINE_VERSION,
                    "url": url, "final_url": res["final_url"], "html": html,
                    "captured_at": _now(),
                })
                pages_work.append({
                    "page_id": page_id, "url": url, "normalized": U.normalize_url(url),
                    "depth": depth, "crawl_facts": crawl_facts, "doc": doc,
                    "main_text_struct": main_text, "boiler_text": boiler_text,
                    "boiler_blocks": boiler_blocks, "extraction_method": method,
                    "blocks": blocks, "html_len": len(html),
                    "main_headings": main_headings, "boiler_headings": boiler_headings,
                    "evidence": evidence,
                })
                new_links = [(l["normalized"], l["region"]) for l in doc["internal_links"]]
                for e in doc["external_links"][:200]:
                    en = U.normalize_url(e["url"])
                    if en not in ledger_written and en not in discovered:
                        discovered.add(en)
                        ledger_written.add(en)
                        await log_url(en, U.EXTERNAL,
                                      {"eligible_for_crawl": False, "eligible_for_analysis": False,
                                       "eligibility_reason": "external domain"}, depth + 1)
                await log_url(U.normalize_url(url), U.INTERNAL_HTML,
                              {"eligible_for_crawl": True, "eligible_for_analysis": True,
                               "eligibility_reason": None}, depth,
                              extra={"crawl_status": "crawled", "page_id": page_id,
                                     "status_code": status, "final_url": res["final_url"],
                                     "redirected": bool(res["redirect_chain"])})
                ledger_written.add(U.normalize_url(url))
            else:
                st = "redirected" if res["redirect_chain"] else ("error" if status >= 400 else "non_html")
                await log_url(U.normalize_url(url), U.INTERNAL_HTML,
                              {"eligible_for_crawl": True, "eligible_for_analysis": is_html,
                               "eligibility_reason": None if is_html else f"non-HTML ({ctype.split(';')[0]})"},
                              depth, extra={"crawl_status": st, "status_code": status,
                                            "final_url": res["final_url"],
                                            "redirected": bool(res["redirect_chain"]),
                                            "redirect_chain": crawl_facts["redirect_chain"]})
                ledger_written.add(U.normalize_url(url))
            await on_progress(counters["crawled"], len(discovered))
            return [(nl, depth + 1) for (nl, region) in new_links]

        while frontier and counters["crawled"] < page_limit:
            batch = []
            while frontier and len(batch) < 8 and counters["crawled"] + len(batch) < page_limit:
                batch.append(frontier.popleft())
            results = await asyncio.gather(*[fetch_one(u, d) for (u, d) in batch])
            for links in results:
                for (nl, nd) in links:
                    if nl in discovered:
                        exclusion_events["duplicate normalized URL"] += 1
                        continue
                    discovered.add(nl)
                    cls = U.classify_url(nl, nl, site_host)
                    robots_ok = rp is None or rp.can_fetch(netsafe.USER_AGENT, nl)
                    elig = U.eligibility(cls, nl, site_host, nd, max_depth, False, robots_ok=robots_ok)
                    if elig["eligible_for_crawl"]:
                        frontier.append((nl, nd))
                    else:
                        exclusion_events[elig["eligibility_reason"]] += 1
                        unique_excluded.add(nl)
                        if nl not in ledger_written:
                            await log_url(nl, cls, elig, nd)
                            ledger_written.add(nl)

        remaining = len(frontier)
        for (u, d) in list(frontier):
            exclusion_events["crawl page limit"] += 1
            unique_excluded.add(u)
            if u not in ledger_written:
                await log_url(u, U.INTERNAL_HTML,
                              {"eligible_for_crawl": True, "eligible_for_analysis": False,
                               "eligibility_reason": "crawl page limit"}, d,
                              extra={"limit_skipped": True})
                ledger_written.add(u)

        # ---------------- PASS 2: EXTRACTING ----------------
        await _set_audit(db, audit_id, status=EXTRACTING, current_stage="Extracting content & building link graph")
        await on_phase(EXTRACTING)
        await _extract_pass(db, job, audit_id, site_host, root_norm, pages_work, sitemap_urls)

        # ---------------- metrics + site knowledge ----------------
        internal_urls = {p["normalized"] for p in pages_work}
        metrics = {
            "unique_urls_discovered": len(discovered),
            "unique_internal_urls": len([u for u in discovered if U.registrable_host(u) == site_host]),
            "eligible_urls": counters["crawled"] + remaining,
            "html_pages_crawled": counters["html"],
            "urls_crawled": counters["crawled"],
            "unique_excluded_urls": len(unique_excluded),
            "total_exclusion_events": sum(exclusion_events.values()),
            "failed_urls": counters["failed"],
            "remaining_due_to_limit": remaining,
            "max_depth_reached": counters["max_depth"],
            "exclusion_reasons": dict(exclusion_events),
            "robots_found": robots_found, "sitemap_found": sitemap_found,
            "sitemap_url_count": len(sitemap_urls), "page_limit": page_limit,
        }
        status = READY_FOR_AI if counters["html"] > 0 else PARTIAL
        await _set_audit(
            db, audit_id, status=status, current_stage="Ready for AI analysis",
            crawl_status="complete", extraction_status="complete",
            analysis_status="pending", metrics=metrics,
            pages_crawled=counters["crawled"], pages_analyzed=counters["html"],
            pages_discovered=len(discovered), progress_percentage=100,
            completed_at=_now(), last_updated_at=_now(),
        )
        await on_phase(READY_FOR_AI)
        logger.info("[v2] audit=%s READY_FOR_AI html=%s discovered=%s excluded=%s failed=%s",
                    audit_id, counters["html"], len(discovered), len(unique_excluded), counters["failed"])
        return audit_id
    except Exception as e:
        logger.exception("[v2] audit failed audit=%s", audit_id)
        await _set_audit(db, audit_id, status=FAILED, error_summary=str(e)[:500],
                         completed_at=_now())
        raise
    finally:
        await client.aclose()


def _patch_locations(p, main_text, site_locations):
    """Populate grounded location mentions (main vs nav/footer) + Location entities."""
    main_low = main_text.lower()
    boil_low = (p.get("boiler_text") or "").lower()
    content_mentions, nav_footer = [], []
    for loc in site_locations:
        ll = loc.lower()
        cnt = len(re.findall(r"\b" + re.escape(ll) + r"\b", main_low))
        if cnt:
            content_mentions.append({"location": loc, "count": cnt, "provenance": "main_content"})
        if re.search(r"\b" + re.escape(ll) + r"\b", boil_low):
            nav_footer.append({"location": loc, "provenance": "navigation/footer"})
    loc_sig = p["evidence"]["location_signals"]
    loc_sig["content_location_mentions"] = sorted(content_mentions, key=lambda x: -x["count"])[:20]
    loc_sig["navigation_footer_locations"] = nav_footer[:30]
    existing = {e["normalized"] for e in p["evidence"]["entities"]}
    for cm in content_mentions:
        if cm["location"].lower() not in existing:
            p["evidence"]["entities"].append({
                "text": cm["location"], "normalized": cm["location"].lower(),
                "type_candidate": "Location", "confidence": "Medium",
                "evidence": f"site-declared location mentioned {cm['count']}x in main content",
                "provenance": "main_content", "block": None})


async def _extract_pass(db, job, audit_id, site_host, root_norm, pages_work, sitemap_urls):
    """Cross-page boilerplate + main-content finalisation + link graph + PageKnowledge."""
    # 1) site boilerplate n-grams from structural main text across pages
    token_lists = [p["main_text_struct"].split() for p in pages_work if p["main_text_struct"]]
    site_boiler = _site_ngrams(token_lists, n=6, thresh=0.5)

    # 2) build link graph + incoming counts
    incoming = defaultdict(lambda: {"total": 0, "main": 0, "nav": 0})
    link_edges = []
    for p in pages_work:
        for l in p["doc"]["internal_links"]:
            dest = l["normalized"]
            incoming[dest]["total"] += 1
            if l["in_main_content"]:
                incoming[dest]["main"] += 1
            if l["region"] in ("navigation", "header", "footer", "chrome"):
                incoming[dest]["nav"] += 1
            link_edges.append({
                "id": _nid(), "audit_id": audit_id, "website_id": job["website_id"],
                "engine_version": AUDIT_ENGINE_VERSION,
                "source": p["normalized"], "destination": dest, "anchor": l["anchor"],
                "context": l["context"], "region": l["region"],
                "in_main_content": l["in_main_content"], "nofollow": l["nofollow"],
                "position": l["position"],
            })
    if link_edges:
        # chunked insert to stay scalable
        for i in range(0, len(link_edges), 1000):
            await db[COL_LINKS].insert_many(link_edges[i:i + 1000])

    # site-wide location vocabulary (only site-DECLARED locations: schema
    # areaServed / addresses / breadcrumbs) — applied to every page so content
    # mentions are grounded, while main vs nav/footer provenance is preserved.
    site_locations = set()
    for p in pages_work:
        for sc in p["doc"]["schema"]:
            props = sc.get("properties") or {}
            area = props.get("areaServed")
            for a in (area if isinstance(area, list) else [area]):
                nm = a.get("name") if isinstance(a, dict) else a
                if isinstance(nm, str):
                    for part in nm.split(","):
                        part = part.strip()
                        if part:
                            site_locations.add(part)
            addr = props.get("address")
            for a in (addr if isinstance(addr, list) else [addr]):
                if isinstance(a, dict):
                    for k in ("addressLocality", "addressRegion"):
                        if isinstance(a.get(k), str):
                            site_locations.add(a[k].strip())
        for b in (p["doc"].get("breadcrumbs") or []):
            if b and b.lower() != "home":
                site_locations.add(b.strip())
    site_locations = {l for l in site_locations if 2 < len(l) < 40}

    # 3) finalise each page → PageKnowledge
    page_docs = []
    for p in pages_work:
        final_main = X._strip_ngrams(p["main_text_struct"], site_boiler, 6)
        _patch_locations(p, final_main, site_locations)
        wc = len(final_main.split())
        boiler_ratio = 0.0
        total_words = wc + len(p["boiler_text"].split())
        if total_words:
            boiler_ratio = round(len(p["boiler_text"].split()) / total_words, 3)
        doc = p["doc"]
        hashes = X.content_hashes("", final_main, doc)
        hashes["main_content"] = X._md5(final_main.lower())
        path_depth = len([s for s in urlparse(p["normalized"]).path.split("/") if s])
        inc = incoming.get(p["normalized"], {"total": 0, "main": 0, "nav": 0})
        is_orphan = (p["normalized"] != root_norm and inc["main"] == 0)
        confidence, warnings = _confidence(p, final_main, doc)

        pk = {
            "id": p["page_id"], "audit_id": audit_id, "website_id": job["website_id"],
            "owner_id": job["owner_id"], "engine_version": AUDIT_ENGINE_VERSION,
            "crawler_version": CRAWLER_VERSION, "extractor_version": EXTRACTOR_VERSION,
            "evidence_status": "batch_2_facts",  # crawl + deep evidence extraction (facts only)
            "page_identity": {
                "page_id": p["page_id"], "url": p["url"], "normalized_url": p["normalized"],
                "final_url": p["crawl_facts"]["final_url"],
            },
            "crawl_facts": {**p["crawl_facts"], "indexable": doc["indexable"], "depth": p["depth"]},
            "metadata": {
                "title": doc["title"], "title_length": doc["title_length"],
                "meta_description": doc["meta_description"],
                "meta_description_length": doc["meta_description_length"],
                "meta_robots": doc["meta_robots"], "canonical": doc["canonical"],
                "html_lang": doc["html_lang"], "hreflang": doc["hreflang"],
                "author": doc["author"], "published_date": doc["published_date"],
                "modified_date": doc["modified_date"], "breadcrumbs": doc["breadcrumbs"],
            },
            "headings": {
                "h1": p["main_headings"]["h1"], "h1_count": len(p["main_headings"]["h1"]),
                "h2": p["main_headings"]["h2"], "h3": p["main_headings"]["h3"],
                "hierarchy": p["main_headings"]["hierarchy"],
                "boilerplate_headings": p["boiler_headings"],
                "document_h1_count": len(doc["headings"]["h1"]),
            },
            "main_content": {
                "text": final_main[:40000], "word_count": wc,
                "extraction_method": p["extraction_method"], "boilerplate_ratio": boiler_ratio,
            },
            "boilerplate": {
                "text_excerpt": p["boiler_text"][:2000],
                "blocks": p["boiler_blocks"][:40],
                "word_count": len(p["boiler_text"].split()),
                "cross_page_ngrams_stripped": len(site_boiler) > 0,
            },
            "content_blocks": p["blocks"],
            "internal_links": doc["internal_links"][:400],
            "external_links": doc["external_links"][:200],
            "images": doc["images"][:120],
            "image_count": doc["image_count"], "images_missing_alt": doc["images_missing_alt"],
            "schema": doc["schema"], "has_microdata": doc["has_microdata"],
            "content_hashes": hashes,
            "architecture": {
                "depth": p["depth"], "directory_depth": path_depth,
                "incoming_internal_links": inc["total"],
                "incoming_main_content_links": inc["main"],
                "incoming_nav_links": inc["nav"],
                "outgoing_internal_links": len(doc["internal_links"]),
                "outgoing_external_links": len(doc["external_links"]),
                "in_sitemap": p["normalized"] in sitemap_urls,
                "is_potential_orphan": is_orphan,
                "homepage_distance": p["depth"],
            },
            "extraction": {
                "confidence": confidence, "warnings": warnings,
                "crawler_version": CRAWLER_VERSION, "extractor_version": EXTRACTOR_VERSION,
            },
            # Batch-2 evidence (facts + provenance + context; no AI/scoring).
            "questions": p["evidence"]["questions"],
            "claims": p["evidence"]["claims"],
            "sources": p["evidence"]["sources"],
            "authors": p["evidence"]["authors"],
            "entities": p["evidence"]["entities"],
            "entity_relationships": p["evidence"]["entity_relationships"],
            "commercial_signals": p["evidence"]["commercial_signals"],
            "location_signals": p["evidence"]["location_signals"],
            "duplication_signals": {"content_hash": hashes["main_content"]},
            "created_at": _now(),
        }
        page_docs.append(pk)

    if page_docs:
        for i in range(0, len(page_docs), 200):
            await db[COL_PAGES].insert_many(page_docs[i:i + 200])

    # 4) site knowledge aggregate (foundation)
    dup_groups = _duplicate_groups(page_docs)
    consistency = _consistency_foundation(page_docs)
    entity_index = _entity_index(page_docs)
    await db[COL_SITE].update_one(
        {"audit_id": audit_id},
        {"$set": {
            "id": _nid(), "audit_id": audit_id, "website_id": job["website_id"],
            "engine_version": AUDIT_ENGINE_VERSION,
            "site_host": site_host, "page_count": len(page_docs),
            "boilerplate_ngram_count": len(site_boiler),
            "schema_types": _count([s.get("type") for pk in page_docs for s in pk["schema"]]),
            "duplicate_groups": dup_groups,
            "entity_index": entity_index,
            "consistency_foundation": consistency,
            "potential_orphans": [pk["page_identity"]["normalized_url"] for pk in page_docs
                                  if pk["architecture"]["is_potential_orphan"]][:200],
            "sitemap_url_count": len(sitemap_urls), "updated_at": _now(),
        }}, upsert=True)


def _entity_index(page_docs):
    """Cross-page entity occurrences (foundation for future consistency/authority)."""
    idx = defaultdict(lambda: {"type": None, "pages": 0, "provenances": set()})
    for pk in page_docs:
        for e in pk.get("entities", []):
            k = e["normalized"]
            idx[k]["type"] = e["type_candidate"]
            idx[k]["pages"] += 1
            idx[k]["provenances"].add(e["provenance"])
    out = []
    for name, v in idx.items():
        out.append({"entity": name, "type": v["type"], "page_count": v["pages"],
                    "provenances": sorted(v["provenances"])})
    return sorted(out, key=lambda x: -x["page_count"])[:120]


def _consistency_foundation(page_docs):
    """Preserve potentially-conflicting facts across pages (does NOT resolve them)."""
    addresses = defaultdict(list)
    authors = defaultdict(list)
    orgs = defaultdict(list)
    founding = defaultdict(list)
    year_re = re.compile(r"\b(founded|established|since|incorporat\w+|started in)\b.*?\b((?:19|20)\d{2})\b", re.I)
    for pk in page_docs:
        url = pk["page_identity"]["normalized_url"]
        ba = (pk.get("location_signals") or {}).get("business_address")
        if ba:
            addresses[_key(ba)].append(url)
        for a in pk.get("authors", []):
            if not a.get("is_generic"):
                authors[a["name"].lower()].append(url)
        for e in pk.get("entities", []):
            if e["type_candidate"] in ("Organization", "Brand"):
                orgs[e["normalized"]].append(url)
        for cl in pk.get("claims", []):
            m = year_re.search(cl["claim"])
            if m:
                founding[m.group(2)].append(url)
    def _fmt(d):
        return [{"value": k, "pages": v[:20], "page_count": len(v)} for k, v in d.items()]
    return {
        "business_addresses": _fmt(addresses),
        "founding_years": _fmt(founding),
        "distinct_business_addresses": len(addresses),
        "distinct_founding_years": len(founding),
        "note": "Facts preserved for future cross-page consistency analysis; not resolved.",
    }


def _key(d):
    if isinstance(d, dict):
        return ", ".join(str(v) for v in d.values() if v)[:160]
    return str(d)[:160]


def _site_ngrams(token_lists, n=6, thresh=0.5):
    c = Counter()
    N = max(1, len(token_lists))
    for toks in token_lists:
        seen = set()
        for i in range(len(toks) - n + 1):
            g = tuple(toks[i:i + n])
            if g not in seen:
                seen.add(g)
                c[g] += 1
    floor = max(2, int(thresh * N))
    return {g for g, cnt in c.items() if cnt >= floor}


def _duplicate_groups(page_docs):
    by_hash = defaultdict(list)
    for pk in page_docs:
        h = pk["content_hashes"]["main_content"]
        by_hash[h].append(pk["page_identity"]["normalized_url"])
    groups = []
    for h, urls in by_hash.items():
        if len(urls) > 1:
            groups.append({"type": "exact_main_content", "hash": h, "urls": urls[:50],
                           "count": len(urls)})
    # template duplicates: same title
    by_title = defaultdict(list)
    for pk in page_docs:
        t = (pk["metadata"]["title"] or "").strip().lower()
        if t:
            by_title[t].append(pk["page_identity"]["normalized_url"])
    for t, urls in by_title.items():
        if len(urls) > 1:
            groups.append({"type": "duplicate_title", "value": t[:120], "urls": urls[:50],
                           "count": len(urls)})
    return groups[:100]


def _count(items):
    return dict(Counter([i for i in items if i]).most_common(30))


def _confidence(p, main_text, doc):
    warnings = list(doc.get("warnings", []))
    wc = len(main_text.split())
    method = p["extraction_method"]
    score = 3
    if method == "fallback <body>":
        score -= 2
        warnings.append("Main content used <body> fallback (no clear content column)")
    elif method == "density-selected block":
        score -= 1
    if wc < 80:
        score -= 1
        warnings.append(f"Low main-content word count ({wc})")
    if not doc["title"]:
        score -= 1
    if not doc["headings"]["h1"]:
        score -= 1
    level = "High" if score >= 3 else "Medium" if score >= 1 else "Low"
    return level, warnings[:10]


async def _log_failed(db, log_url, url, depth, error):
    await log_url(U.normalize_url(url), U.INTERNAL_HTML,
                  {"eligible_for_crawl": True, "eligible_for_analysis": False,
                   "eligibility_reason": "fetch failed"}, depth,
                  extra={"crawl_status": "failed", "error": error})


async def _set_audit(db, audit_id, **fields):
    fields["last_updated_at"] = _now()
    await db.osq_audits.update_one({"id": audit_id}, {"$set": fields})
