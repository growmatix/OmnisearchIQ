"""Lightweight, owner-scoped notification center. Zero intelligence calls.

Deterministic templates only. Notification creation must NEVER break the
underlying customer workflow (all completion hooks wrap notify() in try/except).
"""
import logging
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from .config import get_db
from .security import get_current_user
from .models import now_iso, new_id

log = logging.getLogger("osq.notifications")
router = APIRouter(prefix="/api/osq")
COL = "osq_notifications"
_RECENT_LIMIT = 20


def _clean(d):
    return {k: v for k, v in d.items() if k != "_id"}


async def notify(db, owner_id, *, ntype, category, title, message,
                 action_label=None, action_url=None, related_website_id=None,
                 related_resource_type=None, related_resource_id=None, dedup_key=None):
    """Create ONE owner-scoped notification. Idempotent when dedup_key is given.
    Returns the notification id or None. Never raises to the caller."""
    try:
        if not owner_id:
            return None
        if dedup_key:
            existing = await db[COL].find_one({"owner_id": owner_id, "dedup_key": dedup_key})
            if existing:
                return existing["id"]
        doc = {
            "id": new_id(), "owner_id": owner_id, "type": ntype, "category": category,
            "title": title, "message": message, "status": "UNREAD",
            "action_label": action_label, "action_url": action_url,
            "related_website_id": related_website_id,
            "related_resource_type": related_resource_type,
            "related_resource_id": related_resource_id,
            "dedup_key": dedup_key, "created_at": now_iso(), "read_at": None,
        }
        await db[COL].insert_one(doc)
        return doc["id"]
    except Exception as e:  # noqa: BLE001 — notifications are secondary; never break the workflow
        log.warning("notify failed for owner=%s dedup=%s: %s", owner_id, dedup_key, e)
        return None


@router.get("/notifications")
async def list_notifications(filter: str = "all", limit: int = _RECENT_LIMIT, user=Depends(get_current_user)):
    db = get_db()
    q = {"owner_id": user["id"]}
    if filter == "unread":
        q["status"] = "UNREAD"
    limit = max(1, min(limit, 50))
    docs = await db[COL].find(q).sort("created_at", -1).to_list(limit)
    return [_clean(d) for d in docs]


@router.get("/notifications/unread-count")
async def unread_count(user=Depends(get_current_user)):
    db = get_db()
    n = await db[COL].count_documents({"owner_id": user["id"], "status": "UNREAD"})
    return {"unread": n}


class NotifPatch(BaseModel):
    status: str  # READ | UNREAD


@router.patch("/notifications/{nid}")
async def patch_notification(nid: str, body: NotifPatch, user=Depends(get_current_user)):
    db = get_db()
    status = body.status.upper()
    if status not in ("READ", "UNREAD"):
        raise HTTPException(status_code=400, detail="Invalid status.")
    doc = await db[COL].find_one({"id": nid, "owner_id": user["id"]})
    if not doc:
        raise HTTPException(status_code=404, detail="Notification not found.")
    await db[COL].update_one({"id": nid, "owner_id": user["id"]},
                             {"$set": {"status": status, "read_at": now_iso() if status == "READ" else None}})
    return {"id": nid, "status": status}


@router.post("/notifications/mark-all-read")
async def mark_all_read(user=Depends(get_current_user)):
    db = get_db()
    res = await db[COL].update_many({"owner_id": user["id"], "status": "UNREAD"},
                                    {"$set": {"status": "READ", "read_at": now_iso()}})
    return {"updated": res.modified_count}
