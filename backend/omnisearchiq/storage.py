"""Snapshot storage abstraction.

Phase 2 stores HTML snapshots in MongoDB (`osq_page_snapshots`). The interface
is intentionally minimal so a later phase can swap in object storage (S3/GCS)
via env `OSQ_SNAPSHOT_BACKEND` without touching crawler/worker logic.
"""
import os
from .config import get_db

SNAPSHOT_BACKEND = os.environ.get("OSQ_SNAPSHOT_BACKEND", "mongo")
MAX_HTML_CHARS = 1_200_000   # cap stored HTML per page (portable to object store later)
MAX_TEXT_CHARS = 300_000


async def save_snapshot(doc: dict):
    """Persist a page snapshot. Returns the snapshot id.

    `doc` must include id, page_id, audit_id, website_id. HTML/text are capped.
    """
    if "html" in doc and isinstance(doc["html"], str):
        doc["html"] = doc["html"][:MAX_HTML_CHARS]
    if "visible_text" in doc and isinstance(doc["visible_text"], str):
        doc["visible_text"] = doc["visible_text"][:MAX_TEXT_CHARS]
    db = get_db()
    # backend switch kept explicit for future portability
    if SNAPSHOT_BACKEND == "mongo":
        await db.osq_page_snapshots.insert_one(doc)
    else:
        # placeholder for s3/fs backends (later migration phase)
        await db.osq_page_snapshots.insert_one(doc)
    return doc["id"]


async def get_snapshot(page_id: str):
    db = get_db()
    snap = await db.osq_page_snapshots.find_one({"page_id": page_id})
    if snap:
        snap.pop("_id", None)
    return snap
