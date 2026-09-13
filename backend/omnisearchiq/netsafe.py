"""SSRF-safe network utilities for the OmniSearchIQ crawler.

Design goals (portable, no Emergent-specific deps):
- Block loopback / private / link-local / cloud-metadata / reserved IPs.
- Only http/https (file://, ftp:// and other schemes rejected).
- Manual redirect handling with per-hop SSRF validation + redirect limit.
- Timeouts, response-size cap, retries with backoff.
- Transparent crawler User-Agent (configurable via env). We DO NOT spoof a
  browser or attempt to bypass WAF / Cloudflare / CAPTCHA / bot protection.
"""
import asyncio
import ipaddress
import logging
import os
import socket
from urllib.parse import urlparse

import httpx

logger = logging.getLogger("omnisearchiq.crawler")

# ---- env-configurable knobs (portable) ----
USER_AGENT = os.environ.get(
    "CRAWLER_USER_AGENT",
    "OmniSearchIQBot/1.0 (+https://growmatix.in/crawler)",
)
READ_TIMEOUT = float(os.environ.get("CRAWLER_REQUEST_TIMEOUT", "15"))
CONNECT_TIMEOUT = min(8.0, READ_TIMEOUT)
CRAWLER_DELAY_MS = int(os.environ.get("CRAWLER_DELAY_MS", "400"))
MAX_REDIRECTS = int(os.environ.get("CRAWLER_MAX_REDIRECTS", "5"))

MAX_RESPONSE_BYTES = int(os.environ.get("CRAWLER_MAX_RESPONSE_BYTES", str(3 * 1024 * 1024)))
RETRIES = int(os.environ.get("CRAWLER_RETRIES", "2"))

# Normal, honest headers. We advertise only what httpx can decode.
DEFAULT_HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.8",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
}

_ALLOWED_SCHEMES = {"http", "https"}


class SSRFError(Exception):
    pass


class FetchError(Exception):
    pass


def _ip_is_blocked(ip_str: str) -> bool:
    try:
        ip = ipaddress.ip_address(ip_str)
    except ValueError:
        return True
    return (
        ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast
        or ip.is_reserved or ip.is_unspecified
        or str(ip) == "169.254.169.254"  # cloud metadata (explicit)
    )


def assert_url_safe(url: str) -> str:
    """Validate scheme/host and ensure it does not resolve to a blocked IP."""
    parsed = urlparse(url)
    if parsed.scheme not in _ALLOWED_SCHEMES:
        raise SSRFError(f"blocked scheme: {parsed.scheme or 'none'}")
    host = parsed.hostname
    if not host:
        raise SSRFError("missing host")
    low = host.lower()
    if low in ("localhost", "metadata", "metadata.google.internal"):
        raise SSRFError(f"blocked host: {host}")
    try:
        infos = socket.getaddrinfo(
            host, parsed.port or (443 if parsed.scheme == "https" else 80),
            proto=socket.IPPROTO_TCP,
        )
    except socket.gaierror as e:
        raise SSRFError(f"dns resolution failed: {e}")
    for info in infos:
        ip = info[4][0]
        if _ip_is_blocked(ip):
            raise SSRFError(f"blocked ip {ip} for host {host}")
    return url


def classify_body(body: bytes, headers: dict) -> str:
    """Short, sanitized classification of a response body (no secrets logged)."""
    server = (headers.get("server", "") or "").lower()
    is_cf = "cloudflare" in server or any(k.lower().startswith("cf-") for k in headers)
    t = (body or b"")[:4000].decode("utf-8", "ignore").lower()
    if "just a moment" in t or "cf-chl" in t or "challenge-platform" in t:
        return "Cloudflare challenge"
    if "captcha" in t or "recaptcha" in t:
        return "CAPTCHA / bot challenge"
    if "access denied" in t:
        return "Access Denied"
    if "forbidden" in t:
        return "Forbidden"
    if "<html" in t or "<!doctype" in t:
        return "Application response (HTML)" + (" [CDN:CF]" if is_cf else "")
    return "Application response"


def is_waf(headers: dict) -> bool:
    server = (headers.get("server", "") or "").lower()
    return "cloudflare" in server or any(k.lower().startswith("cf-") for k in headers)


async def _read_capped(resp) -> bytes:
    total, chunks = 0, []
    async for chunk in resp.aiter_bytes():
        total += len(chunk)
        if total > MAX_RESPONSE_BYTES:
            break
        chunks.append(chunk)
    return b"".join(chunks)


async def safe_get(client: httpx.AsyncClient, url: str):
    """GET with manual redirect + per-hop SSRF checks + backend diagnostics.

    Returns dict: final_url, status_code, headers, content, content_type,
    redirect_chain, waf(bool), body_class(str).
    """
    redirect_chain = []
    current = url
    for _ in range(MAX_REDIRECTS + 1):
        assert_url_safe(current)  # revalidate EVERY hop against SSRF rules
        resp = None
        for attempt in range(RETRIES + 1):
            try:
                req = client.build_request("GET", current)
                resp = await client.send(req, stream=True, follow_redirects=False)
                break
            except (httpx.TransportError, httpx.TimeoutException) as e:
                if attempt < RETRIES:
                    await asyncio.sleep(0.5 * (attempt + 1))
                else:
                    logger.info("[crawl] GET %s -> transport-error: %s", current, e)
                    raise FetchError(str(e))
        status = resp.status_code
        if status in (301, 302, 303, 307, 308):
            loc = resp.headers.get("location")
            await resp.aclose()
            if not loc:
                break
            nxt = str(httpx.URL(current).join(loc))
            redirect_chain.append((status, nxt))
            current = nxt
            continue
        content = await _read_capped(resp)
        ctype = resp.headers.get("content-type", "")
        headers = dict(resp.headers)
        await resp.aclose()
        waf = is_waf(headers)
        body_class = classify_body(content, headers)
        # Backend-only diagnostics (no cookies/secrets/tokens).
        logger.info(
            "[crawl] GET requested=%s final=%s status=%s redirects=%d server=%s ctype=%s ua=%s waf=%s class=%s",
            url, current, status, len(redirect_chain),
            headers.get("server", "?"), (ctype or "?").split(";")[0],
            USER_AGENT, waf, body_class,
        )
        return {
            "final_url": current,
            "status_code": status,
            "headers": headers,
            "content": content,
            "content_type": ctype,
            "redirect_chain": redirect_chain,
            "waf": waf,
            "body_class": body_class,
        }
    raise FetchError(f"too many redirects (>{MAX_REDIRECTS})")


def make_client() -> httpx.AsyncClient:
    timeout = httpx.Timeout(READ_TIMEOUT, connect=CONNECT_TIMEOUT)
    limits = httpx.Limits(max_connections=10, max_keepalive_connections=5)
    return httpx.AsyncClient(
        timeout=timeout, limits=limits, follow_redirects=False,
        headers=DEFAULT_HEADERS,
    )
