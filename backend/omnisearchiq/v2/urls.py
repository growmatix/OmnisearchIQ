"""Deterministic URL normalization, classification and crawl eligibility (V2).

Establishes facts about every discovered URL and keeps FACT (what the URL is)
separate from crawl DECISIONS (whether we may fetch/analyze it). Never silently
drops URLs — each is classified and given an explicit eligibility reason.
"""
import re
from urllib.parse import urlparse, urljoin, urlunparse, parse_qsl, urlencode

# Common analytics / ad tracking params stripped for canonicalization.
_TRACKING = re.compile(
    r"^(utm_[a-z]+|fbclid|gclid|gbraid|wbraid|dclid|msclkid|yclid|igshid|mc_[a-z]+|"
    r"_ga|_gl|ref|ref_|referrer|fp_[a-z]+|si|spm|vero_[a-z]+|oly_[a-z_]+|s_kwcid|"
    r"campaignid|adgroupid|hsa_[a-z]+|trk|mkt_tok)$",
    re.I,
)

_IMAGE_EXT = (".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".ico", ".bmp",
              ".tiff", ".avif", ".heic")
_PDF_EXT = (".pdf",)
_DOC_EXT = (".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".csv", ".rtf",
            ".odt", ".ods", ".odp")
_MEDIA_EXT = (".mp4", ".mp3", ".avi", ".mov", ".wmv", ".flv", ".mkv", ".wav",
              ".ogg", ".webm", ".m4a", ".aac")
_ASSET_EXT = (".css", ".js", ".mjs", ".json", ".map", ".woff", ".woff2", ".ttf",
              ".eot", ".otf")
_ARCHIVE_EXT = (".zip", ".rar", ".gz", ".tar", ".7z", ".dmg", ".exe", ".apk",
                ".bin", ".iso")
_FEED_EXT = (".xml", ".rss", ".atom")

# Classification constants.
INTERNAL_HTML = "INTERNAL_HTML"
EXTERNAL = "EXTERNAL"
IMAGE = "IMAGE"
PDF = "PDF"
DOCUMENT = "DOCUMENT"
MEDIA = "MEDIA"
ASSET = "ASSET"
FEED = "FEED"
ARCHIVE = "ARCHIVE"
EMAIL = "EMAIL"
TELEPHONE = "TELEPHONE"
ANCHOR = "ANCHOR"
UNSUPPORTED = "UNSUPPORTED"


def registrable_host(url):
    h = (urlparse(url).hostname or "").lower()
    return h[4:] if h.startswith("www.") else h


def normalize_url(url, base=None):
    """Canonical representation used for dedup. Deterministic and idempotent.

    - resolves relative against base
    - lowercases scheme + host, drops leading www.
    - removes default ports, fragments and tracking params
    - sorts remaining query params
    - collapses a single trailing slash (keeps root '/')
    """
    if base:
        url = urljoin(base, url)
    p = urlparse(url.strip())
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


def _ext(url):
    return urlparse(url).path.lower()


def classify_url(raw_href, abs_url, site_host):
    """Classify a raw link (before normalization decisions).

    `raw_href` is the untouched href from the page; `abs_url` is resolved.
    Returns one of the classification constants.
    """
    h = (raw_href or "").strip()
    if h.startswith("mailto:"):
        return EMAIL
    if h.startswith("tel:"):
        return TELEPHONE
    if h.startswith("#") or h == "":
        return ANCHOR
    p = urlparse(abs_url)
    if p.scheme in ("javascript", "data", "blob", "file", "ftp", "ws", "wss"):
        return UNSUPPORTED
    if p.scheme not in ("http", "https"):
        return UNSUPPORTED
    path = (p.path or "").lower()
    if path.endswith(_IMAGE_EXT):
        return IMAGE
    if path.endswith(_PDF_EXT):
        return PDF
    if path.endswith(_DOC_EXT):
        return DOCUMENT
    if path.endswith(_MEDIA_EXT):
        return MEDIA
    if path.endswith(_ASSET_EXT):
        return ASSET
    if path.endswith(_ARCHIVE_EXT):
        return ARCHIVE
    if path.endswith(_FEED_EXT):
        return FEED
    if registrable_host(abs_url) != site_host:
        return EXTERNAL
    return INTERNAL_HTML


def eligibility(classification, normalized_url, site_host, depth, max_depth,
                already_seen, robots_ok=True):
    """Decide crawl/analysis eligibility. Returns dict of facts + reason.

    Kept separate from classification so the UI can distinguish *what* a URL is
    from *why* it was or wasn't crawled.
    """
    eligible_for_crawl = False
    eligible_for_analysis = False
    reason = None
    if already_seen:
        reason = "duplicate normalized URL"
    elif classification == EXTERNAL:
        reason = "external domain"
    elif classification in (IMAGE, PDF, DOCUMENT, MEDIA, ASSET, ARCHIVE, FEED):
        reason = f"non-HTML asset ({classification.lower()})"
    elif classification in (EMAIL, TELEPHONE, ANCHOR):
        reason = f"not a crawlable page ({classification.lower()})"
    elif classification == UNSUPPORTED:
        reason = "unsupported protocol"
    elif registrable_host(normalized_url) != site_host:
        reason = "external domain"
    elif not robots_ok:
        reason = "robots.txt blocked"
    elif depth > max_depth:
        reason = "crawl depth limit"
    else:
        eligible_for_crawl = True
        eligible_for_analysis = True
    return {
        "eligible_for_crawl": eligible_for_crawl,
        "eligible_for_analysis": eligible_for_analysis,
        "eligibility_reason": reason,
    }
