"""Background worker for OmniSearchIQ crawl jobs.

Built as a separable component: it can run in-process (default, started from the
FastAPI app) OR as a standalone external process later (`python -m
omnisearchiq.worker`) — controlled by env `OSQ_WORKER_MODE`.

Jobs live in `osq_jobs`. Phases: queued -> preparing -> discovering -> crawling
-> processing -> completed | failed.
"""
import asyncio
import logging
import os
from datetime import datetime, timezone

from .config import get_db
from .crawler import run_crawl
from .analysis import analyze_audit
from .intelligence import analyze_intelligence
from .v2.pipeline import run_v2_audit
from .notifications import notify as _notify

WORKER_MODE = os.environ.get("OSQ_WORKER_MODE", "inproc")
POLL_INTERVAL = float(os.environ.get("OSQ_WORKER_POLL_SECONDS", "3"))

_started = False


def _now():
    return datetime.now(timezone.utc).isoformat()


async def _set_job(db, job_id, **fields):
    fields["updated_at"] = _now()
    await db.osq_jobs.update_one({"id": job_id}, {"$set": fields})


async def _notify_audit_done(db, job):
    """One deterministic completion notification per audit. Idempotent."""
    try:
        owner_id = job.get("owner_id")
        if not owner_id:
            return
        w = await db.osq_websites.find_one({"id": job.get("website_id")})
        domain = (w or {}).get("url") or (w or {}).get("business_name") or "your website"
        domain = str(domain).replace("https://", "").replace("http://", "").rstrip("/")
        await _notify(db, owner_id, ntype="ANALYSIS_COMPLETED", category="ANALYSIS",
                      title="Website Analysis Complete",
                      message=f"Your latest analysis for {domain} is ready to review.",
                      action_label="View Audit", action_url="/app/audit",
                      related_website_id=job.get("website_id"), related_resource_type="audit",
                      related_resource_id=job.get("audit_id"), dedup_key=f"audit_done:{job.get('audit_id')}")
    except Exception:  # noqa: BLE001 — never break the worker
        pass


async def _finalize_v2_audit(db, job, run_ai=True):
    """Completion pipeline: contextual analysis (bounded, best-effort) -> checkpoints ->
    category intelligence -> canonical 2.1 score -> snapshot -> mirror. 0 recrawl.

    Contextual failure is non-fatal (audit still completes with lower confidence).
    """
    audit_id = job["audit_id"]
    job_id = job["id"]
    if run_ai:
        await _set_job(db, job_id, status="analyzing", phase="Understanding Content & Search Context", progress=68)
        try:
            from .v2 import ai as _v2ai
            pages = await db.osq_v2_pages.find(
                {"audit_id": audit_id}, {"page_identity.normalized_url": 1}).sort(
                "architecture.depth", 1).to_list(8)
            urls = [p["page_identity"]["normalized_url"] for p in pages]
            if urls:
                await _v2ai.run_batch(db, audit_id, urls=urls, force=False)
        except Exception as e:  # noqa: BLE001 — partial intelligence failure is non-fatal
            logging.getLogger("omnisearchiq.worker").warning("v2 finalize contextual step skipped: %s", e)
    await _set_job(db, job_id, status="scoring", phase="Calculating Search Presence", progress=92)
    from .v2 import scoring_v21 as _sc
    await _sc.run_scoring(audit_id)  # checkpoints + category intelligence + snapshot + site.scores mirror
    await db.osq_audits.update_one(
        {"id": audit_id},
        {"$set": {"status": "COMPLETED", "scoring_version": _sc.SCORING_VERSION,
                  "analysis_status": "complete", "finished_at": _now()}})



async def _process_job(db, job):
    job_id = job["id"]
    pct = {"n": 0}

    # ---- V2 engine (crawler + evidence only, finishes at READY_FOR_AI) ----
    if str(job.get("engine_version")) == "2.0":
        async def v2_phase(phase):
            pmap = {"CRAWLING": 20, "EXTRACTING": 85, "READY_FOR_AI": 100}
            await _set_job(db, job_id, status=phase, phase=phase, progress=pmap.get(phase, pct["n"]))

        async def v2_progress(crawled, discovered):
            limit = max(1, job.get("page_limit", 25))
            pct["n"] = min(80, 20 + int(60 * crawled / limit))
            await _set_job(db, job_id, progress=pct["n"], pages_crawled=crawled, pages_discovered=discovered)

        try:
            await _set_job(db, job_id, started_at=_now())
            await run_v2_audit(job, v2_phase, v2_progress)
            await _finalize_v2_audit(db, job, run_ai=True)
            await _set_job(db, job_id, status="completed", phase="Finalizing Audit",
                           progress=100, finished_at=_now(), error=None)
            await _notify_audit_done(db, job)
        except Exception as e:
            await _set_job(db, job_id, status="failed", phase="failed", error=str(e)[:500], finished_at=_now())
            await db.osq_audits.update_one({"id": job["audit_id"]},
                                           {"$set": {"status": "FAILED", "finished_at": _now(),
                                                     "safe_failure_message": "We couldn't complete this audit. Your previous results are unchanged."}})
        return

    async def on_phase(phase):
        status_map = {
            "preparing": 5, "discovering": 12, "crawling": 20,
            "processing": 92, "completed": 100,
        }
        await _set_job(db, job_id, status=phase, phase=phase, progress=status_map.get(phase, pct["n"]))
        if phase in ("preparing",):
            await db.osq_audits.update_one({"id": job["audit_id"]}, {"$set": {"status": "running", "started_at": _now()}})

    async def on_progress(crawled, discovered):
        limit = max(1, job.get("page_limit", 25))
        pct["n"] = min(90, 20 + int(70 * crawled / limit))
        await _set_job(db, job_id, progress=pct["n"], pages_crawled=crawled, pages_discovered=discovered)

    try:
        await _set_job(db, job_id, started_at=_now())
        await run_crawl(job, on_phase, on_progress)
        # Phase 3: run deterministic analysis when the crawl actually produced pages
        audit = await db.osq_audits.find_one({"id": job["audit_id"]})
        if audit and audit.get("status") == "complete":
            await _set_job(db, job_id, status="analyzing", phase="analyzing", progress=95)
            try:
                await analyze_audit(job["audit_id"])
                await analyze_intelligence(job["audit_id"])
            except Exception as e:
                import logging
                logging.getLogger("omnisearchiq.worker").error("analysis failed: %s", e)
        await _set_job(db, job_id, status="completed", phase="completed", progress=100, finished_at=_now(), error=None)
        await _notify_audit_done(db, job)
    except Exception as e:
        await _set_job(db, job_id, status="failed", phase="failed", error=str(e)[:500], finished_at=_now())
        await db.osq_audits.update_one({"id": job["audit_id"]}, {"$set": {"status": "failed", "finished_at": _now()}})


async def _requeue_stale(db):
    """On startup, recover jobs left mid-flight by a restart."""
    active = ["preparing", "discovering", "crawling", "processing", "running",
              "CRAWLING", "EXTRACTING"]
    await db.osq_jobs.update_many({"status": {"$in": active}},
                                  {"$set": {"status": "queued", "phase": "queued", "progress": 0}})


async def run_forever():
    db = get_db()
    await _requeue_stale(db)
    while True:
        try:
            job = await db.osq_jobs.find_one({"status": "queued"}, sort=[("created_at", 1)])
            if job:
                job.pop("_id", None)
                await _set_job(db, job["id"], status="preparing", phase="preparing", progress=2)
                await _process_job(db, job)
            else:
                await asyncio.sleep(POLL_INTERVAL)
        except Exception:
            await asyncio.sleep(POLL_INTERVAL)


def start_inproc_worker():
    """Start the worker as an asyncio task inside the web app (dev default)."""
    global _started
    if _started or WORKER_MODE == "external":
        return
    _started = True
    asyncio.create_task(run_forever())


if __name__ == "__main__":
    asyncio.run(run_forever())
