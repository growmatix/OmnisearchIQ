"""Environment-based configuration + DB access for OmniSearchIQ.

Everything infrastructure-related is read from environment variables so the
module stays portable (no hard-coded hosts/URLs/secrets).
"""
import os
from motor.motor_asyncio import AsyncIOMotorClient

MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
DB_NAME = os.environ.get("DB_NAME", "test_database")

JWT_SECRET = os.environ.get("OSQ_JWT_SECRET", "dev-insecure-change-me")
JWT_ALG = "HS256"
TOKEN_EXPIRE_HOURS = int(os.environ.get("OSQ_TOKEN_EXPIRE_HOURS", "168"))
ADMIN_EMAILS = [
    e.strip().lower()
    for e in os.environ.get("OSQ_ADMIN_EMAILS", "").split(",")
    if e.strip()
]

# ---- Password reset / transactional email (configurable, no hard-coded URLs) ----
APP_BASE_URL = os.environ.get("OSQ_APP_BASE_URL", "").rstrip("/")
RESET_TOKEN_EXPIRE_MINUTES = int(os.environ.get("OSQ_RESET_TOKEN_EXPIRE_MINUTES", "30"))
RESEND_API_KEY = os.environ.get("RESEND_API_KEY", "")
RESEND_FROM = os.environ.get("OSQ_EMAIL_FROM", "OmniSearchIQ <onboarding@resend.dev>")
ENVIRONMENT = os.environ.get("OSQ_ENVIRONMENT", "development").strip().lower()
IS_PRODUCTION = ENVIRONMENT == "production"
EMAIL_TEST_MODE = os.environ.get("OSQ_EMAIL_TEST_MODE", "false").strip().lower() == "true"
EMAIL_TEST_RECIPIENT = os.environ.get("OSQ_EMAIL_TEST_RECIPIENT", "").strip()

_client = None


def get_db():
    """Return the shared Motor database handle (standard MongoDB driver)."""
    global _client
    if _client is None:
        _client = AsyncIOMotorClient(MONGO_URL)
    return _client[DB_NAME]


# Admin-configurable platform defaults. Stored in osq_config (seeded on first read)
# so an Admin can change every limit at runtime without code edits.
DEFAULT_CONFIG = {
    "key": "platform",
    "free_crawl_pages": 25,
    "full_crawl_pages": 500,
    # ---- Phase 2.5: three distinct limit types (all admin-configurable) ----
    "discovery_safety_limit": 5000,   # max URLs the crawler may discover/store
    "technical_crawl_max": 500,       # max pages the infrastructure may process
    "crawl_max_depth": 5,             # max BFS depth
    "enforce_tier_entitlement": False,  # Phase 6 flips this to True (Free=25)
    "recrawl_interval_days": 7,
    "competitor_limit": 3,
    "competitor_crawl_pages": 50,
    "max_websites_free": 1,
    "max_websites_full": 1,
    "maintenance_mode": False,
    "features": {
        "strategy": True,
        "content_strategy": True,
        "competitors": True,
        "exports": True,
        "history": True,
        "weekly_audit": True,
    },
}


async def get_platform_config():
    db = get_db()
    cfg = await db.osq_config.find_one({"key": "platform"})
    if not cfg:
        await db.osq_config.insert_one(dict(DEFAULT_CONFIG))
        return dict(DEFAULT_CONFIG)
    cfg.pop("_id", None)
    # backfill any missing keys (forward-compatible)
    merged = {**DEFAULT_CONFIG, **cfg}
    return merged
