"""Website Audit V2.1 — Foundation: canonical checkpoint registry + deterministic validators.

Phase 1 only. No scoring/UI changes. Runs over STORED audit data (osq_v2_pages + osq_v2_site);
does NOT recrawl. Robots/sitemap/llms raw-file validators accept optionally-fetched content
(supplied by the audit pipeline) and otherwise emit ANALYSIS_PENDING.

Findings use STABLE checkpoint_ids so scoring, re-audits and issue lifecycle can rely on them.
"""
from urllib.parse import urlparse

COL_FINDINGS = "osq_v2_findings"
FOUNDATION_VERSION = "2.1.0"

# Customer-facing status vocabulary (no "insufficient evidence")
PASS, WARNING, FAIL, OPPORTUNITY = "PASS", "WARNING", "FAIL", "OPPORTUNITY"
NOT_APPLICABLE, EXTERNAL_DATA_REQUIRED = "NOT_APPLICABLE", "EXTERNAL_DATA_REQUIRED"
LIMITED_CONTEXT, ANALYSIS_PENDING = "LIMITED_CONTEXT", "ANALYSIS_PENDING"

CUSTOMER_STATUS = {
    PASS: "Passed", WARNING: "Needs Attention", FAIL: "Issue", OPPORTUNITY: "Opportunity",
    NOT_APPLICABLE: "Not Applicable", EXTERNAL_DATA_REQUIRED: "External Data Required",
    LIMITED_CONTEXT: "Limited Context", ANALYSIS_PENDING: "Analysis Pending",
}

# ---- Canonical checkpoint registry (stable IDs) ----
REGISTRY = {
    "TECH.HTTP.STATUS_HEALTH": dict(category="Technical & Indexing", subcategory="Technical Health",
        name="HTTP status health", evaluation_type="DETERMINISTIC", impact_weight=5,
        description="Pages should respond 2xx; 4xx/5xx on crawled URLs indicate broken destinations."),
    "TECH.HTTP.HTTPS_CONSISTENCY": dict(category="Technical & Indexing", subcategory="Technical Health",
        name="HTTPS consistency", evaluation_type="DETERMINISTIC", impact_weight=4,
        description="All crawled pages should be served over HTTPS."),
    "INDEX.INDEXABILITY": dict(category="Technical & Indexing", subcategory="Indexability",
        name="Indexability", evaluation_type="DETERMINISTIC", impact_weight=5,
        description="Important pages should be indexable (not noindex / not blocked)."),
    "INDEX.NOINDEX_IMPORTANT": dict(category="Technical & Indexing", subcategory="Indexability",
        name="Noindex on important page", evaluation_type="CONTEXTUAL", impact_weight=5,
        description="Shallow/important pages marked noindex remove them from search."),
    "CANON.MISSING": dict(category="Technical & Indexing", subcategory="Canonicals",
        name="Missing canonical", evaluation_type="DETERMINISTIC", impact_weight=3,
        description="Pages should declare a canonical URL to consolidate duplicate signals."),
    "CANON.TARGET_STATUS": dict(category="Technical & Indexing", subcategory="Canonicals",
        name="Canonical target reachable", evaluation_type="CROSS_PAGE", impact_weight=5,
        description="Canonical should point to a reachable 2xx, non-redirecting, indexable URL."),
    "CANON.HOST_SCHEME": dict(category="Technical & Indexing", subcategory="Canonicals",
        name="Canonical host/scheme consistency", evaluation_type="DETERMINISTIC", impact_weight=4,
        description="Canonical should use the preferred host and HTTPS."),
    "REDIR.CHAIN": dict(category="Technical & Indexing", subcategory="Redirects",
        name="Redirect chains", evaluation_type="DETERMINISTIC", impact_weight=3,
        description="Crawled URLs should resolve without multi-hop redirect chains."),
    "REDIR.FINAL_STATUS": dict(category="Technical & Indexing", subcategory="Redirects",
        name="Redirect resolves to 2xx", evaluation_type="DETERMINISTIC", impact_weight=5,
        description="Redirects must end at a reachable 2xx URL, not a 4xx/5xx."),
    "URLSIG.CONSISTENCY": dict(category="Technical & Indexing", subcategory="URL Signals",
        name="URL signal consistency", evaluation_type="CROSS_PAGE", impact_weight=5,
        description="Status, canonical, robots and indexability should agree on the preferred URL."),
    "HREFLANG.PRESENT": dict(category="Technical & Indexing", subcategory="Hreflang",
        name="Hreflang applicability", evaluation_type="SITE_LEVEL", impact_weight=2,
        description="Multi-locale sites should declare valid, reciprocal hreflang."),
    "ROBOTS.VALIDITY": dict(category="Technical & Indexing", subcategory="Robots",
        name="robots.txt validity", evaluation_type="EXTERNAL_DATA_REQUIRED", impact_weight=4,
        description="robots.txt should be reachable, valid, and not block important URLs/assets."),
    "SITEMAP.VALIDITY": dict(category="Technical & Indexing", subcategory="Sitemaps",
        name="XML sitemap validity", evaluation_type="EXTERNAL_DATA_REQUIRED", impact_weight=4,
        description="Sitemap should be valid XML listing reachable, indexable, canonical URLs."),
    "LLMS.READINESS": dict(category="GEO & AI Readiness", subcategory="AI Readiness",
        name="llms.txt readiness", evaluation_type="EXTERNAL_DATA_REQUIRED", impact_weight=1,
        severity_default="OPPORTUNITY",
        description="An llms.txt file can help AI systems understand your site (emerging, optional)."),
}


def _finding(cid, status, severity, what, why, action, affected=None, effect=None, confidence="high", supporting=None):
    r = REGISTRY[cid]
    return {
        "checkpoint_id": cid, "category": r["category"], "subcategory": r["subcategory"],
        "name": r["name"], "status": status, "status_label": CUSTOMER_STATUS[status],
        "severity": severity, "scope": "page" if affected else "site",
        "affected_urls": affected or [], "affected_count": len(affected or []),
        "what_we_found": what, "why_it_matters": why, "recommended_action": action,
        "expected_search_effect": effect or "", "verification_method": "Re-run audit after implementation.",
        "supporting_signals": supporting or [], "confidence": confidence,
    }


def _host(u):
    try:
        return urlparse(u).netloc.lower()
    except Exception:
        return ""


def _norm(u):
    return (u or "").rstrip("/").lower()


def run_deterministic(pages, site):
    """pages: list of osq_v2_pages docs. site: osq_v2_site doc. Returns list[finding]. No I/O, no AI."""
    findings = []
    if not pages:
        return findings
    site_host = (site or {}).get("site_host") or _host(pages[0].get("crawl_facts", {}).get("final_url", ""))
    # index of crawled URLs -> status/indexable for cross-page checks
    by_url = {}
    for p in pages:
        cf = p.get("crawl_facts", {})
        by_url[_norm(cf.get("final_url"))] = cf
        by_url[_norm(cf.get("requested_url"))] = cf

    bad_status, non_https = [], []
    noindex_pages, missing_canon = [], []
    canon_bad_target, canon_host, redir_chains, redir_bad_final, urlsig_conflict = [], [], [], [], []

    for p in pages:
        cf = p.get("crawl_facts", {})
        md = p.get("metadata", {})
        url = cf.get("final_url") or p.get("page_identity", {}).get("normalized_url")
        code = cf.get("status_code")
        depth = cf.get("depth", 99)
        if code and (code >= 400):
            bad_status.append(url)
        if cf.get("https") is False:
            non_https.append(url)

        robots = (md.get("meta_robots") or "").lower()
        noindex = ("noindex" in robots) or (cf.get("indexable") is False)
        if noindex and depth <= 1:
            noindex_pages.append(url)

        canon = md.get("canonical")
        if code == 200 and not noindex:
            if not canon:
                missing_canon.append(url)
            else:
                if _host(canon) and _host(canon) != site_host:
                    canon_host.append(f"{url} -> {canon}")
                elif canon.startswith("http://"):
                    canon_host.append(f"{url} -> {canon}")
                # canonical target reachable within crawled set
                tgt = by_url.get(_norm(canon))
                if tgt is not None:
                    if (tgt.get("status_code") or 0) >= 400:
                        canon_bad_target.append(f"{url} -> {canon} ({tgt.get('status_code')})")
                    elif tgt.get("redirect_count", 0) > 0:
                        canon_bad_target.append(f"{url} -> {canon} (redirects)")
                # url signal conflict: page is 200 & indexable but points canonical elsewhere
                if _norm(canon) != _norm(url) and cf.get("indexable") is not False:
                    urlsig_conflict.append(f"{url} (canonical -> {canon})")

        rc = cf.get("redirect_chain") or []
        if len(rc) >= 2:
            redir_chains.append(url)
        if cf.get("redirect_count", 0) > 0 and code and code >= 400:
            redir_bad_final.append(url)

    n = len(pages)
    # ---- emit findings ----
    findings.append(_finding("TECH.HTTP.STATUS_HEALTH",
        FAIL if bad_status else PASS, "HIGH" if bad_status else "NONE",
        f"{len(bad_status)} of {n} crawled pages returned a 4xx/5xx status." if bad_status else f"All {n} crawled pages returned a healthy 2xx status.",
        "Broken destinations waste crawl budget and lose link value.",
        "Fix or remove the broken URLs and update links pointing to them.",
        affected=bad_status[:50], effect="Strengthens crawl discovery and preserves internal authority."))

    findings.append(_finding("TECH.HTTP.HTTPS_CONSISTENCY",
        FAIL if non_https else PASS, "HIGH" if non_https else "NONE",
        f"{len(non_https)} pages are not served over HTTPS." if non_https else "All crawled pages are served over HTTPS.",
        "Mixed HTTP/HTTPS weakens trust and can split indexing signals.",
        "Serve all pages over HTTPS and redirect HTTP to HTTPS.",
        affected=non_https[:50], effect="Clarifies preferred URL signals."))

    findings.append(_finding("INDEX.INDEXABILITY",
        PASS if not noindex_pages else WARNING, "NONE" if not noindex_pages else "HIGH",
        "Important pages are indexable." if not noindex_pages else f"{len(noindex_pages)} shallow/important pages are set to noindex.",
        "Noindex on important pages removes them from search results.",
        "Confirm noindex is intentional; remove it from pages that should rank.",
        affected=noindex_pages[:50], effect="Reduces conflicting indexing signals."))

    if missing_canon:
        findings.append(_finding("CANON.MISSING", WARNING, "MEDIUM",
            f"{len(missing_canon)} indexable pages have no canonical tag.",
            "Without a canonical, duplicate variants can split indexing signals.",
            "Add a self-referencing canonical to each indexable page.",
            affected=missing_canon[:50], effect="Consolidates authority to the preferred URL."))
    else:
        findings.append(_finding("CANON.MISSING", PASS, "NONE",
            "Indexable pages declare a canonical URL.", "", "", effect=""))

    findings.append(_finding("CANON.TARGET_STATUS",
        FAIL if canon_bad_target else PASS, "HIGH" if canon_bad_target else "NONE",
        f"{len(canon_bad_target)} canonicals point to a redirecting or error URL." if canon_bad_target else "Canonical targets resolve to reachable pages.",
        "Canonicals to redirects/errors send conflicting preferred-URL signals.",
        "Point canonicals directly at the final reachable 2xx URL.",
        affected=canon_bad_target[:50], effect="Improves indexation clarity and authority consolidation."))

    findings.append(_finding("CANON.HOST_SCHEME",
        WARNING if canon_host else PASS, "MEDIUM" if canon_host else "NONE",
        f"{len(canon_host)} canonicals use a different host or HTTP." if canon_host else "Canonicals use the preferred host and HTTPS.",
        "Host/scheme mismatches in canonicals fragment indexing signals.",
        "Use absolute HTTPS canonicals on the preferred host.",
        affected=canon_host[:50], effect="Clarifies preferred URL signals."))

    findings.append(_finding("REDIR.CHAIN",
        WARNING if redir_chains else PASS, "MEDIUM" if redir_chains else "NONE",
        f"{len(redir_chains)} crawled URLs resolve through a multi-hop redirect chain." if redir_chains else "No multi-hop redirect chains detected.",
        "Redirect chains slow crawling and dilute link value.",
        "Update internal links/sitemap/canonicals to point at the final URL.",
        affected=redir_chains[:50], effect="Improves internal authority distribution."))

    findings.append(_finding("REDIR.FINAL_STATUS",
        FAIL if redir_bad_final else PASS, "HIGH" if redir_bad_final else "NONE",
        f"{len(redir_bad_final)} redirects end at a 4xx/5xx." if redir_bad_final else "Redirects resolve to reachable pages.",
        "Redirects ending in errors lose users and crawl value.",
        "Repoint the redirect to a relevant, reachable 2xx URL.",
        affected=redir_bad_final[:50], effect="Strengthens crawl discovery."))

    findings.append(_finding("URLSIG.CONSISTENCY",
        WARNING if urlsig_conflict else PASS, "HIGH" if urlsig_conflict else "NONE",
        f"{len(urlsig_conflict)} indexable pages declare a canonical to a different URL." if urlsig_conflict else "URL signals (status, canonical, indexability) are consistent.",
        "Search systems receive conflicting preferred-URL signals.",
        "Align internal links, sitemap entries and canonical destinations to the preferred URLs.",
        affected=urlsig_conflict[:50], effect="Reduces conflicting indexing signals."))

    # hreflang applicability (site-level)
    any_hreflang = any((p.get("metadata", {}).get("hreflang")) for p in pages)
    findings.append(_finding("HREFLANG.PRESENT",
        PASS if any_hreflang else NOT_APPLICABLE, "NONE",
        "Hreflang annotations detected." if any_hreflang else "No hreflang detected; site appears single-locale.",
        "Hreflang is only relevant for multi-language/region sites.",
        "" if any_hreflang else "No action needed unless you target multiple locales.",
        effect=""))

    return findings


def run_file_validators(robots_txt=None, sitemap_xml=None, llms_txt=None, site_host=None):
    """Validators for the 3 crawlable files. Pass fetched content or None (ANALYSIS_PENDING)."""
    out = []
    # robots.txt
    if robots_txt is None:
        out.append(_finding("ROBOTS.VALIDITY", ANALYSIS_PENDING, "NONE",
            "robots.txt has not been fetched in this run.", "", "Run a fresh audit to validate robots.txt."))
    else:
        text = robots_txt.get("text", "") if isinstance(robots_txt, dict) else str(robots_txt)
        status = robots_txt.get("status", 200) if isinstance(robots_txt, dict) else 200
        disallows = [l for l in text.splitlines() if l.strip().lower().startswith("disallow:")]
        blocks_all = any(l.split(":", 1)[1].strip() == "/" for l in disallows if ":" in l)
        has_sitemap = "sitemap:" in text.lower()
        if status >= 400 or not text.strip():
            out.append(_finding("ROBOTS.VALIDITY", WARNING, "MEDIUM",
                "robots.txt is missing or unreachable.", "Search engines assume open crawling; a valid robots.txt gives you control.",
                "Publish a valid robots.txt at the site root with a Sitemap directive."))
        elif blocks_all:
            out.append(_finding("ROBOTS.VALIDITY", FAIL, "CRITICAL",
                "robots.txt disallows the entire site (Disallow: /).", "This blocks crawling of your whole website.",
                "Remove the site-wide Disallow so important pages can be crawled.",
                effect="Restores crawl discovery."))
        else:
            out.append(_finding("ROBOTS.VALIDITY", PASS if has_sitemap else WARNING,
                "NONE" if has_sitemap else "LOW",
                "robots.txt is reachable and valid." + ("" if has_sitemap else " No Sitemap directive found."),
                "A Sitemap directive helps search engines discover your sitemap.",
                "" if has_sitemap else "Add a 'Sitemap:' directive pointing to your XML sitemap."))
    # sitemap
    if sitemap_xml is None:
        out.append(_finding("SITEMAP.VALIDITY", ANALYSIS_PENDING, "NONE",
            "The XML sitemap has not been fetched in this run.", "", "Run a fresh audit to validate the sitemap."))
    else:
        status = sitemap_xml.get("status", 200) if isinstance(sitemap_xml, dict) else 200
        text = sitemap_xml.get("text", "") if isinstance(sitemap_xml, dict) else str(sitemap_xml)
        valid = ("<urlset" in text or "<sitemapindex" in text) and status < 400
        out.append(_finding("SITEMAP.VALIDITY", PASS if valid else WARNING,
            "NONE" if valid else "MEDIUM",
            "A valid XML sitemap was found." if valid else "No valid XML sitemap was found.",
            "A valid sitemap helps search engines discover your indexable URLs.",
            "" if valid else "Publish a valid XML sitemap and reference it in robots.txt.",
            effect="" if valid else "Strengthens crawl discovery."))
    # llms.txt (opportunity only, never lowers SEO score)
    if llms_txt is None:
        out.append(_finding("LLMS.READINESS", ANALYSIS_PENDING, "NONE",
            "llms.txt has not been checked in this run.", "", "Run a fresh audit to check for llms.txt."))
    else:
        status = llms_txt.get("status", 404) if isinstance(llms_txt, dict) else 404
        text = llms_txt.get("text", "") if isinstance(llms_txt, dict) else str(llms_txt)
        if status >= 400 or not text.strip():
            out.append(_finding("LLMS.READINESS", OPPORTUNITY, "LOW",
                "No llms.txt file was detected.", "An llms.txt can help AI systems understand and represent your site (emerging, optional).",
                "Consider publishing an llms.txt describing your organization and key resources.",
                effect="Improves the ability of AI systems to interpret your content."))
        else:
            out.append(_finding("LLMS.READINESS", PASS, "NONE",
                "An llms.txt file was detected.", "", "", effect=""))
    return out
