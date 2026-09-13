"""OmniSearchIQ V2 — Crawler & Evidence Engine (Step 1A).

Isolated from V1: new versioned collections (osq_v2_*), engine metadata on
every audit, and a strict FACT vs INTERPRETATION separation. The crawler and
extractor here only establish reliable facts. No scoring, no recommendations,
no LLM/AI — that arrives in a later, separately-approved step.
"""

AUDIT_ENGINE_VERSION = "2.0"
CRAWLER_VERSION = "2.0.0"
EXTRACTOR_VERSION = "2.0.0"

# V2 collections (kept separate from all V1 osq_ collections).
COL_URLS = "osq_v2_urls"          # every discovered URL: classification + eligibility + crawl status
COL_PAGES = "osq_v2_pages"        # PageKnowledge — primary evidence object per HTML page
COL_LINKS = "osq_v2_links"        # internal link graph edges (cross-page)
COL_SNAPSHOTS = "osq_v2_snapshots"  # raw HTML snapshots
COL_SITE = "osq_v2_site"          # site-level aggregated knowledge

# V2 audit lifecycle statuses.
QUEUED = "QUEUED"
CRAWLING = "CRAWLING"
EXTRACTING = "EXTRACTING"
READY_FOR_AI = "READY_FOR_AI"
ANALYZING = "ANALYZING"       # reserved for a later step (AI)
SCORING = "SCORING"           # reserved for a later step
COMPLETED = "COMPLETED"
PARTIAL = "PARTIAL"
FAILED = "FAILED"
