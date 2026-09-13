"""HTML → factual evidence extraction (V2).

Every function here records WHAT is on the page. It never judges whether the
content is good. Main-content isolation and boilerplate detection are
first-class so that later AI never mistakes navigation/footer chrome for unique
page content.
"""
import hashlib
import json
import re
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from .urls import (classify_url, normalize_url, registrable_host,
                   INTERNAL_HTML, EXTERNAL)

_WS = re.compile(r"\s+")
_CHROME = re.compile(
    r"(^|\s|-|_)(nav|navbar|menu|footer|header|topbar|cookie|consent|sidebar|"
    r"breadcrumb|site-header|site-footer|social|subscribe|newsletter|"
    r"skip-link|offcanvas|megamenu|utility-bar|announcement)(\s|-|_|$)", re.I)
_BOILER_TAGS = ("nav", "header", "footer", "aside")
_HIDDEN = re.compile(
    r"(^|\s|-|_)(pum|popmake|popup|modal|overlay|lightbox|offcanvas|off-canvas|drawer|"
    r"dialog|tooltip|sr-only|screen-reader|screen-reader-text|visually-hidden|"
    r"slick-cloned)(\s|-|_|$)", re.I)
_QSTART = re.compile(r"^(what|how|why|who|when|where|which|can|does|do|is|are|should|will)\b", re.I)


def _norm(t):
    return _WS.sub(" ", (t or "")).strip()


def _md5(s):
    return hashlib.md5((s or "").encode("utf-8", "ignore")).hexdigest()


def _soup(html):
    return BeautifulSoup(html or "", "lxml")


def _region_of(node):
    """Walk ancestors to label the structural region a node lives in."""
    cur = node
    hops = 0
    while cur is not None and hops < 25:
        name = getattr(cur, "name", None)
        if name in _BOILER_TAGS:
            return "navigation" if name == "nav" else name
        attrs = getattr(cur, "attrs", {}) or {}
        cls = " ".join(attrs.get("class", []) if isinstance(attrs.get("class"), list) else [str(attrs.get("class") or "")])
        idv = str(attrs.get("id") or "")
        role = str(attrs.get("role") or "")
        if role in ("dialog", "menu", "banner", "contentinfo", "navigation"):
            return "chrome" if role in ("dialog", "menu", "banner") else "navigation"
        if role == "main" or name in ("main", "article"):
            return "main"
        if name not in ("html", "body") and (
                _CHROME.search(cls) or _CHROME.search(idv)
                or _HIDDEN.search(cls) or _HIDDEN.search(idv)):
            return "chrome"
        cur = cur.parent
        hops += 1
    return "body"


def _meta(soup, name=None, prop=None):
    if name:
        t = soup.find("meta", attrs={"name": name})
    else:
        t = soup.find("meta", attrs={"property": prop})
    return _norm(t.get("content")) if t and t.get("content") else None


def parse_document(html, final_url, site_host):
    """Extract DOM-level facts. Returns a dict; does not decide eligibility."""
    warnings = []
    soup = _soup(html)
    for t in soup(["script", "style", "noscript", "template", "svg"]):
        if t.name == "script" and (t.get("type") or "").lower() == "application/ld+json":
            continue
        t.decompose()

    html_tag = soup.find("html")
    html_lang = html_tag.get("lang") if html_tag and html_tag.get("lang") else None

    title = _norm(soup.title.get_text()) if soup.title else None
    meta_description = _meta(soup, name="description")
    meta_robots = _meta(soup, name="robots")

    # Headings — hierarchy preserved in document order, each tagged by region.
    headings = {f"h{i}": [] for i in range(1, 7)}
    hierarchy = []
    for h in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"]):
        txt = _norm(h.get_text(" "))
        if not txt:
            continue
        headings[h.name].append(txt)
        hierarchy.append({"level": int(h.name[1]), "text": txt[:300], "region": _region_of(h)})
    for k in headings:
        headings[k] = headings[k][:60]

    # Canonical / hreflang / robots link.
    canonical = None
    lc = soup.find("link", rel=lambda v: v and "canonical" in v)
    if lc and lc.get("href"):
        canonical = urljoin(final_url, lc["href"])
    hreflang = []
    for lk in soup.find_all("link", rel=lambda v: v and "alternate" in v):
        if lk.get("hreflang"):
            hreflang.append({"lang": lk.get("hreflang"), "href": urljoin(final_url, lk.get("href", ""))})

    # Images (+ alt + nearby caption).
    images = []
    for img in soup.find_all("img"):
        src = img.get("src") or img.get("data-src") or img.get("data-lazy-src")
        if not src:
            continue
        cap = None
        fig = img.find_parent("figure")
        if fig:
            fc = fig.find("figcaption")
            if fc:
                cap = _norm(fc.get_text(" "))[:200]
        images.append({"src": urljoin(final_url, src), "alt": _norm(img.get("alt")) or "",
                       "caption": cap})
    images = images[:300]

    # Structured data (JSON-LD parsed) + microdata presence.
    schema = []
    for s in soup.find_all("script", attrs={"type": "application/ld+json"}):
        raw = s.string or s.get_text() or ""
        raw = raw.strip()
        if not raw:
            continue
        try:
            data = json.loads(raw)
            for obj in (data if isinstance(data, list) else data.get("@graph", [data]) if isinstance(data, dict) else []):
                if isinstance(obj, dict):
                    schema.append({
                        "type": obj.get("@type"),
                        "id": obj.get("@id"),
                        "properties": {k: v for k, v in obj.items() if not k.startswith("@")},
                        "valid": True,
                    })
        except Exception:
            schema.append({"type": None, "properties": {}, "valid": False,
                           "raw_excerpt": raw[:500]})
            warnings.append("Invalid JSON-LD block could not be parsed")
    microdata = bool(soup.find(attrs={"itemscope": True}))

    # Links with region + context + nofollow + position.
    internal_links, external_links = [], []
    pos = 0
    for a in soup.find_all("a", href=True):
        raw = a["href"].strip()
        abs_url = urljoin(final_url, raw)
        cls = classify_url(raw, abs_url, site_host)
        anchor = _norm(a.get_text(" "))[:200]
        rel = " ".join(a.get("rel", []) if isinstance(a.get("rel"), list) else [str(a.get("rel") or "")])
        nofollow = "nofollow" in rel.lower()
        region = _region_of(a)
        pos += 1
        if cls == INTERNAL_HTML:
            parent_txt = _norm(a.find_parent(["p", "li", "td", "figcaption"]).get_text(" ")) if a.find_parent(["p", "li", "td", "figcaption"]) else ""
            context = parent_txt[:280] if parent_txt and parent_txt != anchor else None
            contextual = region not in ("navigation", "header", "footer", "chrome")
            internal_links.append({
                "url": abs_url, "normalized": normalize_url(abs_url), "anchor": anchor,
                "context": context, "region": region,
                "in_main_content": contextual,
                "nofollow": nofollow, "position": pos,
            })
        elif cls == EXTERNAL:
            external_links.append({"url": abs_url, "anchor": anchor, "nofollow": nofollow,
                                   "host": registrable_host(abs_url), "region": region})

    # dedup internal links by normalized target (keep first / most contextual)
    seen, dedup_int = set(), []
    for l in internal_links:
        if l["normalized"] in seen:
            continue
        seen.add(l["normalized"])
        dedup_int.append(l)
    eseen, dedup_ext = set(), []
    for e in external_links:
        n = normalize_url(e["url"])
        if n in eseen:
            continue
        eseen.add(n)
        dedup_ext.append(e)

    # Author / dates (from meta + schema).
    author = _meta(soup, name="author")
    published = _meta(soup, prop="article:published_time") or _meta(soup, name="date")
    modified = _meta(soup, prop="article:modified_time")
    for sc in schema:
        props = sc.get("properties", {})
        if not author and props.get("author"):
            au = props["author"]
            author = au.get("name") if isinstance(au, dict) else (au[0].get("name") if isinstance(au, list) and au and isinstance(au[0], dict) else (au if isinstance(au, str) else author))
        if not published and props.get("datePublished"):
            published = props["datePublished"]
        if not modified and props.get("dateModified"):
            modified = props["dateModified"]

    # Breadcrumbs.
    breadcrumbs = []
    bc = soup.find(attrs={"class": re.compile(r"breadcrumb", re.I)}) or soup.find(attrs={"aria-label": re.compile(r"breadcrumb", re.I)})
    if bc:
        breadcrumbs = [_norm(a.get_text(" ")) for a in bc.find_all("a") if _norm(a.get_text(" "))][:12]

    full_text = _norm(soup.get_text(" "))
    indexable = not (meta_robots and "noindex" in meta_robots.lower())

    if not title:
        warnings.append("Missing <title>")
    if not headings["h1"]:
        warnings.append("No H1 found")
    elif len(headings["h1"]) > 1:
        warnings.append(f"Multiple H1s ({len(headings['h1'])})")

    return {
        "title": title, "title_length": len(title) if title else 0,
        "meta_description": meta_description,
        "meta_description_length": len(meta_description) if meta_description else 0,
        "meta_robots": meta_robots, "canonical": canonical, "html_lang": html_lang,
        "hreflang": hreflang, "headings": headings, "heading_hierarchy": hierarchy,
        "images": images, "image_count": len(images),
        "images_missing_alt": sum(1 for i in images if not i["alt"]),
        "schema": schema, "has_microdata": microdata,
        "internal_links": dedup_int, "external_links": dedup_ext,
        "author": author, "published_date": published, "modified_date": modified,
        "breadcrumbs": breadcrumbs, "full_text": full_text, "indexable": indexable,
        "warnings": warnings,
    }


def isolate_main_content(html, site_boiler=None, ngram=6):
    """Return (main_text, boilerplate_text, main_node, boiler_blocks, method).

    Robust against page-builder markup (Elementor/Webflow/Framer) where builder
    classes like `elementor-widget`/`ehf-header` appear on content wrappers and
    even on <body>. Guards ensure we never decompose the element that actually
    holds the page's content.
    """
    soup = _soup(html)
    for t in soup(["script", "style", "noscript", "svg", "template", "dialog"]):
        t.decompose()
    body = soup.body or soup
    # (0) drop hidden / modal / popup / overlay subtrees — never page content.
    for el in list(soup.find_all(attrs={"class": _HIDDEN})) + list(soup.find_all(attrs={"id": _HIDDEN})):
        try:
            if not el.decomposed and el.name not in ("html", "body"):
                el.decompose()
        except Exception:
            pass
    for el in list(soup.find_all(attrs={"aria-hidden": "true"})) + \
            list(soup.find_all(attrs={"hidden": True})) + \
            list(soup.find_all(attrs={"role": re.compile(r"^(dialog|menu|banner)$", re.I)})):
        try:
            if not el.decomposed and el.name not in ("html", "body"):
                el.decompose()
        except Exception:
            pass
    body_words = max(1, len(_norm(body.get_text(" ")).split()))
    boiler_blocks = []

    # (a) semantic boilerplate tags — skip any that wrap most of the page.
    for sel in _BOILER_TAGS + ("form",):
        for el in soup.find_all(sel):
            try:
                if el.decomposed:
                    continue
                txt = _norm(el.get_text(" "))
            except Exception:
                continue
            if len(txt.split()) > 0.6 * body_words:
                continue
            if txt:
                boiler_blocks.append({"reason": f"<{sel}>", "text": txt[:400]})
            el.decompose()

    # (b) chrome class/id — only small, non-structural elements (never html/body/main).
    for attr in ("class", "id"):
        for el in list(soup.find_all(attrs={attr: _CHROME})):
            try:
                if el.decomposed or el.name in ("html", "body", "main", "article", "section"):
                    continue
                txt = _norm(el.get_text(" "))
            except Exception:
                continue
            if len(txt.split()) > 0.4 * body_words:
                continue
            if txt:
                boiler_blocks.append({"reason": f"{attr} chrome", "text": txt[:400]})
            el.decompose()

    # (c) pick the content node (H1-anchored, density-scored).
    main = soup.find("main") or soup.find("article") or soup.find(attrs={"role": "main"})
    main_words = len(_norm(main.get_text(" ")).split()) if main else 0
    method = "semantic <main>/<article>"
    if main is None or main_words < 50:
        h1el = _main_h1(soup)
        best, best_score = None, 0
        h1_best, h1_best_score = None, 0
        for el in soup.find_all(["section", "div"]):
            tw = len(_norm(el.get_text(" ")).split())
            if tw < 50:
                continue
            link_words = sum(len(_norm(a.get_text(" ")).split()) for a in el.find_all("a"))
            score = tw - 2 * link_words
            if score > best_score:
                best_score, best = score, el
            if h1el is not None and _contains(el, h1el) and tw >= 40 and score > h1_best_score:
                h1_best_score, h1_best = score, el
        # Prefer the H1-anchored container: it holds the real content on thin/
        # footer/CTA-heavy pages where raw density would grab a template block.
        if h1el is not None and h1_best is not None and (best is None or not _contains(best, h1el)):
            main, method = h1_best, "H1-anchored content block"
        elif best is not None and best_score >= 40:
            main, method = best, "density-selected block"
        elif h1_best is not None:
            main, method = h1_best, "H1-anchored content block"
        else:
            main, method = body, "body (boilerplate-stripped)"

    main_text = _norm(main.get_text(" ")) if main else ""
    if site_boiler:
        main_text = _strip_ngrams(main_text, site_boiler, ngram)
    boiler_text = " ".join(b["text"] for b in boiler_blocks)
    return main_text, boiler_text, main, boiler_blocks, method


def _main_h1(soup):
    """First H1 that is not in navigation/header/footer/chrome (the real page H1)."""
    for h in soup.find_all("h1"):
        if _region_of(h) not in ("navigation", "header", "footer", "chrome"):
            return h
    return soup.find("h1")


def _contains(container, node):
    try:
        return node in container.descendants
    except Exception:
        return False


def headings_from_node(node):
    """Region-clean heading hierarchy taken from the isolated main-content node."""
    if node is None:
        return {"h1": [], "h2": [], "h3": [], "hierarchy": []}
    out = {"h1": [], "h2": [], "h3": [], "hierarchy": []}
    for h in node.find_all(["h1", "h2", "h3", "h4", "h5", "h6"]):
        txt = _norm(h.get_text(" "))
        if not txt:
            continue
        if h.name in ("h1", "h2", "h3"):
            out[h.name].append(txt[:300])
        out["hierarchy"].append({"level": int(h.name[1]), "text": txt[:300]})
    return out


def _strip_ngrams(text, boiler, n=6):
    toks = text.split()
    if len(toks) < n:
        return text
    covered = [False] * len(toks)
    for i in range(len(toks) - n + 1):
        if tuple(toks[i:i + n]) in boiler:
            for j in range(i, i + n):
                covered[j] = True
    return " ".join(t for t, c in zip(toks, covered) if not c)


def _classify_block(heading, text):
    """Best-effort content-block type. 'Other' when uncertain — never forced."""
    h = (heading or "").lower()
    t = (text or "").lower()
    if "faq" in h or "frequently asked" in h:
        return "FAQ"
    if any(w in h for w in ("price", "pricing", "plans", "cost", "packages")):
        return "Pricing"
    if any(w in h for w in ("vs ", " vs", "versus", "comparison", "compare", "difference")):
        return "Comparison"
    if any(w in h for w in ("how it works", "process", "steps", "step-by-step")):
        return "Process"
    if any(w in h for w in ("benefit", "why choose", "advantages")):
        return "Benefits"
    if any(w in h for w in ("feature", "what you get", "what's included")):
        return "Feature"
    if any(w in h for w in ("testimonial", "reviews", "what our", "clients say")):
        return "Testimonial"
    if any(w in h for w in ("case study", "success story", "results")):
        return "Case Study"
    if any(w in h for w in ("about", "who we are", "our story")):
        return "About"
    if any(w in h for w in ("contact", "get in touch", "reach us")):
        return "Contact"
    if h.startswith(("what is", "what are", "definition of")):
        return "Definition"
    if _QSTART.match(h):
        return "Question"
    return "Other"


def segment_blocks(main_node):
    """Segment main content into heading-delimited blocks (facts only).

    Works on nested page-builder markup by walking content elements in document
    order (headings + paragraphs/lists/quotes) rather than DOM siblings.
    """
    if main_node is None:
        return []
    nodes = [e for e in main_node.find_all(
        ["h1", "h2", "h3", "h4", "h5", "h6", "p", "blockquote", "figcaption", "li"])
        if e.name != "li" or not e.find("li")]
    blocks = []
    cur = {"heading": None, "level": None, "html_type": "section", "texts": []}
    pos = 0

    def _flush():
        nonlocal cur, pos
        body = _norm(" ".join(t for t in cur["texts"] if t))
        if cur["heading"] or body:
            if not cur["heading"] and len(body.split()) < 4:
                cur = {"heading": None, "level": None, "html_type": "section", "texts": []}
                return
            blocks.append({
                "block_id": pos, "heading": (cur["heading"] or "")[:200] or None,
                "level": cur["level"],
                "block_type_candidate": _classify_block(cur["heading"], body),
                "html_type": cur["html_type"], "text": body[:2000],
                "word_count": len(body.split()), "position": pos,
            })
            pos += 1
        cur = {"heading": None, "level": None, "html_type": "section", "texts": []}

    for el in nodes:
        txt = _norm(el.get_text(" "))
        if not txt:
            continue
        if el.name in ("h1", "h2", "h3"):
            _flush()
            cur["heading"] = txt
            cur["level"] = int(el.name[1])
            cur["html_type"] = el.name
        else:
            cur["texts"].append(txt)
    _flush()
    return blocks[:200]


def content_hashes(html, main_text, doc):
    """Change-detection fingerprints for future re-audits."""
    heads = "|".join(doc["headings"]["h1"] + doc["headings"]["h2"] + doc["headings"]["h3"])
    links = "|".join(sorted(l["normalized"] for l in doc["internal_links"]))
    sd = json.dumps([s.get("type") for s in doc["schema"]], sort_keys=True)
    return {
        "full_html": _md5(html),
        "main_content": _md5(main_text.lower()),
        "title": _md5((doc.get("title") or "").lower()),
        "meta": _md5((doc.get("meta_description") or "").lower()),
        "headings": _md5(heads.lower()),
        "structured_data": _md5(sd),
        "internal_links": _md5(links),
    }
