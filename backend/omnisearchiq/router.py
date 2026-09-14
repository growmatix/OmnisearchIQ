"""OmniSearchIQ Phase 1 API routes (auth, onboarding/websites, admin).

All routes are mounted under /api/osq. Paid/feature access is enforced
server-side. No crawling or score generation happens in Phase 1.
"""
from fastapi import APIRouter, HTTPException, Depends, Request
from typing import List
import asyncio
import logging
import time
from datetime import datetime, timezone, timedelta

from .config import (get_db, ADMIN_EMAILS, get_platform_config, APP_BASE_URL,
                     RESET_TOKEN_EXPIRE_MINUTES, IS_PRODUCTION, EMAIL_TEST_MODE,
                     EMAIL_TEST_RECIPIENT)
from .security import (
    hash_password, verify_password, create_token,
    get_current_user, require_admin,
    generate_reset_token, hash_reset_token,
)
from .models import (
    SignupRequest, LoginRequest, AuthResponse, PublicUser,
    ForgotPasswordRequest, ResetPasswordRequest,
    WebsiteCreate, Website, WebsiteSettings, WebsiteUpdate,
    PlatformConfigUpdate, UserAdminUpdate, new_id, now_iso, Audit,
)
from .email import send_password_reset_email
from .notifications import notify as _notify

router = APIRouter(prefix="/api/osq", tags=["omnisearchiq"])


def _public_user(u: dict) -> dict:
    return {
        "id": u["id"], "name": u.get("name", ""), "email": u["email"],
        "role": u.get("role", "user"), "access_tier": u.get("access_tier", "free"),
        "created_at": u.get("created_at", now_iso()),
        "company": u.get("company", ""), "job_role": u.get("job_role", ""),
    }


# ---------------- Health ----------------
@router.get("/health")
async def health():
    cfg = await get_platform_config()
    return {"status": "ok", "module": "omnisearchiq", "maintenance_mode": cfg.get("maintenance_mode", False)}


# ---------------- Auth ----------------
@router.post("/auth/signup", response_model=AuthResponse)
async def signup(body: SignupRequest):
    db = get_db()
    email = body.email.lower().strip()
    if not body.name.strip() or not body.password:
        raise HTTPException(status_code=400, detail="Name, email and password are required.")
    if len(body.password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters.")
    if await db.osq_users.find_one({"email": email}):
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    is_admin = email in ADMIN_EMAILS
    user = {
        "id": new_id(),
        "name": body.name.strip(),
        "email": email,
        "password": hash_password(body.password),
        "role": "admin" if is_admin else "user",
        "access_tier": "full" if is_admin else "free",
        "created_at": now_iso(),
    }
    await db.osq_users.insert_one(user)
    token = create_token(user["id"], user["email"])
    return {"token": token, "user": _public_user(user)}


@router.post("/auth/login", response_model=AuthResponse)
async def login(body: LoginRequest):
    db = get_db()
    email = body.email.lower().strip()
    user = await db.osq_users.find_one({"email": email})
    if not user or not verify_password(body.password, user.get("password", "")):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    token = create_token(user["id"], user["email"])
    return {"token": token, "user": _public_user(user)}


# ---------------- Password reset (no account enumeration) ----------------
COL_RESET = "osq_password_reset_tokens"
_RESET_MSG = "If an account exists for this email address, we've sent password reset instructions."
_RESET_INVALID = "This password reset link is invalid or has expired."

# In-memory sliding-window rate limiting (single-process dev). Throttles actual
# dispatch while the customer response stays generic — no enumeration.
_RESET_RL: dict = {}
_RL_EMAIL_MAX, _RL_EMAIL_WINDOW = 3, 900       # 3 per 15 min per email
_RL_IP_MAX, _RL_IP_WINDOW = 12, 3600           # 12 per hour per IP


def _rl_ok(key: str, max_n: int, window: int) -> bool:
    now = time.time()
    hits = [t for t in _RESET_RL.get(key, []) if now - t < window]
    if len(hits) >= max_n:
        _RESET_RL[key] = hits
        return False
    hits.append(now)
    _RESET_RL[key] = hits
    return True


def _reset_allowed(email: str, ip: str) -> bool:
    # evaluate both so each window is recorded; allow only if both pass
    e_ok = _rl_ok(f"email:{email}", _RL_EMAIL_MAX, _RL_EMAIL_WINDOW)
    ip_ok = _rl_ok(f"ip:{ip}", _RL_IP_MAX, _RL_IP_WINDOW)
    return e_ok and ip_ok


@router.post("/auth/forgot-password")
async def forgot_password(body: ForgotPasswordRequest, request: Request):
    """Always returns the same generic response (no account enumeration)."""
    db = get_db()
    email = body.email.lower().strip()
    ip = request.client.host if request.client else "unknown"
    if _reset_allowed(email, ip):
        user = await db.osq_users.find_one({"email": email})
        if user and APP_BASE_URL:
            # supersede any prior active tokens for this user
            await db[COL_RESET].update_many(
                {"user_id": user["id"], "used": False},
                {"$set": {"used": True, "superseded": True}})
            raw, token_hash = generate_reset_token()
            expires = datetime.now(timezone.utc) + timedelta(minutes=RESET_TOKEN_EXPIRE_MINUTES)
            await db[COL_RESET].insert_one({
                "id": new_id(), "user_id": user["id"], "token_hash": token_hash,
                "created_at": now_iso(), "expires_at": expires.isoformat(),
                "used": False, "used_at": None,
            })
            # Token is ALWAYS bound to the requested account. In non-production
            # with test mode on, delivery is REDIRECTED to a dev inbox (Resend
            # test mode only reaches the account owner) — the token still resets
            # only the requested account, never the delivery inbox.
            if EMAIL_TEST_MODE and not IS_PRODUCTION and EMAIL_TEST_RECIPIENT:
                recipient, delivery_mode = EMAIL_TEST_RECIPIENT, "development_redirect"
                logging.getLogger("osq.email").info(
                    "DEV: reset email for account %s redirected to test inbox %s",
                    email, EMAIL_TEST_RECIPIENT)
            else:
                recipient, delivery_mode = email, "direct"
            reset_url = f"{APP_BASE_URL}/reset-password?token={raw}"
            result = await send_password_reset_email(recipient, reset_url, RESET_TOKEN_EXPIRE_MINUTES)
            # admin/debug only — never surfaced to customers, never stores the token
            await db["osq_email_deliveries"].insert_one({
                "id": new_id(), "kind": "password_reset",
                "requested_account_email": email,
                "delivery_recipient": recipient,
                "delivery_mode": delivery_mode,
                "provider_delivery_status": result.get("status"),
                "provider_message_id": result.get("message_id"),
                "delivery_error": result.get("error"),
                "environment": "production" if IS_PRODUCTION else "development",
                "requested_at": now_iso(),
            })
    return {"message": _RESET_MSG}


async def _valid_reset_doc(db, token: str):
    if not token:
        return None
    doc = await db[COL_RESET].find_one({"token_hash": hash_reset_token(token)})
    if not doc or doc.get("used"):
        return None
    try:
        if datetime.fromisoformat(doc["expires_at"]) < datetime.now(timezone.utc):
            return None
    except Exception:
        return None
    return doc


@router.get("/auth/reset-password/validate")
async def validate_reset_token(token: str = ""):
    db = get_db()
    doc = await _valid_reset_doc(db, token)
    return {"valid": bool(doc)}


@router.post("/auth/reset-password")
async def reset_password(body: ResetPasswordRequest):
    db = get_db()
    if not body.password or len(body.password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters.")
    doc = await _valid_reset_doc(db, body.token)
    if not doc:
        raise HTTPException(status_code=400, detail=_RESET_INVALID)
    user = await db.osq_users.find_one({"id": doc["user_id"]})
    if not user:
        raise HTTPException(status_code=400, detail=_RESET_INVALID)
    await db.osq_users.update_one({"id": user["id"]},
                                  {"$set": {"password": hash_password(body.password)}})
    await db[COL_RESET].update_one({"id": doc["id"]},
                                   {"$set": {"used": True, "used_at": now_iso()}})
    # invalidate any other active tokens for this user
    await db[COL_RESET].update_many({"user_id": user["id"], "used": False},
                                    {"$set": {"used": True, "superseded": True}})
    return {"status": "success", "message": "Password reset successfully."}


@router.get("/auth/me", response_model=PublicUser)
async def me(user=Depends(get_current_user)):
    return _public_user(user)


from pydantic import BaseModel as _AuthBase
from typing import Optional as _AOpt


class ProfileUpdate(_AuthBase):
    name: _AOpt[str] = None
    company: _AOpt[str] = None
    job_role: _AOpt[str] = None


@router.patch("/auth/me", response_model=PublicUser)
async def update_profile(body: ProfileUpdate, user=Depends(get_current_user)):
    db = get_db()
    updates = {}
    if body.name is not None:
        n = body.name.strip()
        if not n:
            raise HTTPException(status_code=400, detail="Name cannot be empty.")
        updates["name"] = n[:120]
    if body.company is not None:
        updates["company"] = body.company.strip()[:160]
    if body.job_role is not None:
        updates["job_role"] = body.job_role.strip()[:120]
    # Email is intentionally read-only (no secure email-change verification yet).
    if updates:
        updates["updated_at"] = now_iso()
        await db.osq_users.update_one({"id": user["id"]}, {"$set": updates})
    fresh = await db.osq_users.find_one({"id": user["id"]})
    return _public_user(fresh)


class ChangePasswordRequest(_AuthBase):
    current_password: str
    new_password: str


@router.post("/auth/change-password")
async def change_password(body: ChangePasswordRequest, user=Depends(get_current_user)):
    db = get_db()
    if len(body.new_password or "") < 6:
        raise HTTPException(status_code=400, detail="New password must be at least 6 characters.")
    fresh = await db.osq_users.find_one({"id": user["id"]})
    if not fresh or not verify_password(body.current_password, fresh.get("password", "")):
        raise HTTPException(status_code=400, detail="Your current password is incorrect.")
    if verify_password(body.new_password, fresh.get("password", "")):
        raise HTTPException(status_code=400, detail="New password must be different from the current one.")
    await db.osq_users.update_one({"id": user["id"]},
                                  {"$set": {"password": hash_password(body.new_password), "updated_at": now_iso()}})
    return {"status": "ok", "message": "Your password has been updated."}


# ---------------- Onboarding / Websites ----------------
@router.post("/websites", response_model=Website)
async def create_website(body: WebsiteCreate, user=Depends(get_current_user)):
    db = get_db()
    cfg = await get_platform_config()
    tier = user.get("access_tier", "free")
    max_sites = cfg["max_websites_full"] if tier == "full" else cfg["max_websites_free"]

    existing = await db.osq_websites.count_documents({"owner_id": user["id"]})
    if existing >= max_sites:
        raise HTTPException(
            status_code=403,
            detail=f"Your plan allows {max_sites} website(s). Upgrade to add more.",
        )
    if not body.url.strip() or not body.business_name.strip():
        raise HTTPException(status_code=400, detail="Website URL and Business Name are required.")

    website = Website(
        owner_id=user["id"],
        is_primary=(existing == 0),
        **{k: v for k, v in body.dict().items() if k not in ("target_topics", "competitors")},
    )
    await db.osq_websites.insert_one(website.dict())

    crawl_limit = cfg["full_crawl_pages"] if tier == "full" else cfg["free_crawl_pages"]
    settings = WebsiteSettings(
        website_id=website.id,
        owner_id=user["id"],
        crawl_page_limit=crawl_limit,
        recrawl_interval_days=cfg["recrawl_interval_days"],
        competitor_limit=cfg["competitor_limit"],
        competitor_crawl_pages=cfg["competitor_crawl_pages"],
        target_topics=body.target_topics,
        competitors=body.competitors,
    )
    await db.osq_website_settings.insert_one(settings.dict())
    return website


@router.get("/websites", response_model=List[Website])
async def list_websites(user=Depends(get_current_user)):
    db = get_db()
    docs = await db.osq_websites.find({"owner_id": user["id"]}).sort("created_at", 1).to_list(50)
    return [Website(**{k: v for k, v in d.items() if k != "_id"}) for d in docs]


async def _owned_website(website_id: str, user: dict):
    db = get_db()
    doc = await db.osq_websites.find_one({"id": website_id})
    if not doc:
        raise HTTPException(status_code=404, detail="Website not found.")
    if doc["owner_id"] != user["id"] and user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="You do not have access to this website.")
    return doc


@router.get("/websites/{website_id}")
async def get_website(website_id: str, user=Depends(get_current_user)):
    db = get_db()
    doc = await _owned_website(website_id, user)
    doc.pop("_id", None)
    settings = await db.osq_website_settings.find_one({"website_id": website_id})
    if settings:
        settings.pop("_id", None)
    return {"website": doc, "settings": settings}


@router.put("/websites/{website_id}", response_model=Website)
async def update_website(website_id: str, body: WebsiteUpdate, user=Depends(get_current_user)):
    db = get_db()
    await _owned_website(website_id, user)
    updates = {k: v for k, v in body.dict().items() if v is not None and k not in ("target_topics", "competitors")}
    updates["updated_at"] = now_iso()
    if updates:
        await db.osq_websites.update_one({"id": website_id}, {"$set": updates})
    set_updates = {}
    if body.target_topics is not None:
        set_updates["target_topics"] = body.target_topics
    if body.competitors is not None:
        set_updates["competitors"] = body.competitors
    if set_updates:
        set_updates["updated_at"] = now_iso()
        await db.osq_website_settings.update_one({"website_id": website_id}, {"$set": set_updates})
    doc = await db.osq_websites.find_one({"id": website_id})
    doc.pop("_id", None)
    return Website(**doc)


# ---------------- Admin ----------------
@router.get("/admin/config")
async def admin_get_config(admin=Depends(require_admin)):
    return await get_platform_config()


@router.put("/admin/config")
async def admin_update_config(body: PlatformConfigUpdate, admin=Depends(require_admin)):
    db = get_db()
    await get_platform_config()  # ensure seeded
    updates = {k: v for k, v in body.dict().items() if v is not None}
    if updates:
        await db.osq_config.update_one({"key": "platform"}, {"$set": updates})
    return await get_platform_config()


@router.get("/admin/users")
async def admin_list_users(admin=Depends(require_admin)):
    db = get_db()
    docs = await db.osq_users.find().sort("created_at", -1).to_list(500)
    return [_public_user({**d}) for d in docs]


@router.put("/admin/users/{user_id}")
async def admin_update_user(user_id: str, body: UserAdminUpdate, admin=Depends(require_admin)):
    db = get_db()
    target = await db.osq_users.find_one({"id": user_id})
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")
    updates = {k: v for k, v in body.dict().items() if v is not None}
    if updates:
        await db.osq_users.update_one({"id": user_id}, {"$set": updates})
    target = await db.osq_users.find_one({"id": user_id})
    return _public_user(target)


@router.get("/admin/websites")
async def admin_list_websites(admin=Depends(require_admin)):
    db = get_db()
    docs = await db.osq_websites.find().sort("created_at", -1).to_list(500)
    return [{k: v for k, v in d.items() if k != "_id"} for d in docs]


@router.get("/admin/jobs")
async def admin_list_jobs(admin=Depends(require_admin)):
    db = get_db()
    docs = await db.osq_jobs.find().sort("created_at", -1).to_list(200)
    return [{k: v for k, v in d.items() if k != "_id"} for d in docs]


@router.get("/admin/email-deliveries")
async def admin_email_deliveries(admin=Depends(require_admin), limit: int = 100):
    """ADMIN/DEBUG only — real delivery outcomes for transactional emails.
    Never exposed to customer UI. Contains no reset tokens."""
    db = get_db()
    docs = await db.osq_email_deliveries.find().sort("requested_at", -1).to_list(limit)
    return [{k: v for k, v in d.items() if k != "_id"} for d in docs]


# ---------------- Phase 2: Crawler / Jobs / Audits / Pages ----------------
_ACTIVE_JOB_STATES = ["queued", "preparing", "discovering", "crawling", "processing", "running", "CRAWLING", "EXTRACTING"]


def _clean(d: dict) -> dict:
    return {k: v for k, v in d.items() if k != "_id"}


@router.post("/websites/{website_id}/crawl")
async def start_crawl(website_id: str, page_limit: int = None, user=Depends(get_current_user)):
    db = get_db()
    cfg = await get_platform_config()
    if cfg.get("maintenance_mode"):
        raise HTTPException(status_code=503, detail="OmniSearchIQ is in maintenance mode. Please try again shortly.")
    website = await _owned_website(website_id, user)

    # prevent duplicate concurrent crawls for the same website
    active = await db.osq_jobs.find_one({"website_id": website_id, "status": {"$in": _ACTIVE_JOB_STATES}})
    if active:
        raise HTTPException(status_code=409, detail="A crawl is already running for this website.")

    # --- Three distinct limits (see Phase 2.5). Effective = min(technical, entitlement) ---
    is_admin = user.get("role") == "admin"
    tier = user.get("access_tier", "free")
    tech_max = int(cfg.get("technical_crawl_max", 500))
    if cfg.get("enforce_tier_entitlement", False):
        entitlement = int(cfg["full_crawl_pages"] if (tier == "full" or is_admin) else cfg["free_crawl_pages"])
    else:
        # Phase 2/2.5 development: entitlement not yet enforced (Phase 6). Use technical max.
        entitlement = tech_max
    effective = min(tech_max, entitlement)
    # optional explicit override (clamped to technical max; anyone during dev, admin always)
    if page_limit:
        effective = min(int(page_limit), tech_max)
    effective = max(1, effective)

    seq = await db.osq_audits.count_documents({"website_id": website_id}) + 1
    audit = Audit(website_id=website_id, owner_id=website["owner_id"], sequence=seq,
                  status="pending", page_limit=effective)
    audit_doc = audit.dict()
    audit_doc["page_limit"] = effective
    audit_doc["started_wall"] = now_iso()
    await db.osq_audits.insert_one(audit_doc)

    job = {
        "id": new_id(),
        "website_id": website_id,
        "owner_id": website["owner_id"],
        "audit_id": audit.id,
        "type": "crawl",
        "status": "queued",
        "phase": "queued",
        "progress": 0,
        "page_limit": effective,
        "pages_crawled": 0,
        "pages_discovered": 0,
        "error": None,
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    await db.osq_jobs.insert_one(job)
    return _clean(job)


@router.get("/jobs/{job_id}")
async def get_job(job_id: str, user=Depends(get_current_user)):
    db = get_db()
    job = await db.osq_jobs.find_one({"id": job_id})
    if not job:
        raise HTTPException(status_code=404, detail="Job not found.")
    if job["owner_id"] != user["id"] and user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="No access to this job.")
    return _clean(job)


@router.get("/websites/{website_id}/jobs")
async def list_website_jobs(website_id: str, user=Depends(get_current_user)):
    db = get_db()
    await _owned_website(website_id, user)
    docs = await db.osq_jobs.find({"website_id": website_id}).sort("created_at", -1).to_list(50)
    return [_clean(d) for d in docs]


@router.get("/websites/{website_id}/audits")
async def list_website_audits(website_id: str, user=Depends(get_current_user)):
    db = get_db()
    await _owned_website(website_id, user)
    docs = await db.osq_audits.find({"website_id": website_id}).sort("sequence", -1).to_list(100)
    return [_clean(d) for d in docs]


async def _owned_audit(audit_id: str, user: dict):
    db = get_db()
    audit = await db.osq_audits.find_one({"id": audit_id})
    if not audit:
        raise HTTPException(status_code=404, detail="Audit not found.")
    if audit["owner_id"] != user["id"] and user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="No access to this audit.")
    return audit


@router.get("/audits/{audit_id}")
async def get_audit(audit_id: str, user=Depends(get_current_user)):
    audit = await _owned_audit(audit_id, user)
    return _clean(audit)


@router.get("/audits/{audit_id}/pages")
async def list_audit_pages(audit_id: str, user=Depends(get_current_user), limit: int = 1000, view: str = "analyzed"):
    db = get_db()
    await _owned_audit(audit_id, user)
    # view: analyzed | issues | healthy | redirects | errors | excluded | failed | all
    q = {"audit_id": audit_id}
    if view == "analyzed":
        q.update({"crawled": True, "status_code": {"$gte": 200, "$lt": 400}})
    elif view == "redirects":
        q.update({"redirected": True})
    elif view == "errors":
        q.update({"crawled": True, "status_code": {"$gte": 400}})
    elif view == "excluded":
        q.update({"excluded": True})
    elif view == "failed":
        q.update({"failed": True})
    docs = await db.osq_audit_pages.find(q).sort("depth", 1).to_list(limit)
    # return lean rows for the verification table (exclude any heavy fields)
    fields = ["id", "url", "final_url", "depth", "status_code", "error", "redirected",
              "content_type", "title", "meta_description", "canonical", "html_lang",
              "h1_count", "word_count", "image_count", "images_missing_alt",
              "internal_link_count", "external_link_count", "has_structured_data",
              "hreflang_count", "fetched_at", "indexable", "crawled", "excluded",
              "failed", "exclusion_reason"]
    return [{f: d.get(f) for f in fields} for d in docs]


@router.get("/pages/{page_id}")
async def get_page_detail(page_id: str, user=Depends(get_current_user)):
    db = get_db()
    page = await db.osq_audit_pages.find_one({"id": page_id})
    if not page:
        raise HTTPException(status_code=404, detail="Page not found.")
    if page["owner_id"] != user["id"] and user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="No access to this page.")
    snap = await db.osq_page_snapshots.find_one({"page_id": page_id})
    if snap:
        snap.pop("_id", None)
        snap.pop("html", None)  # keep response lean; HTML stored but not returned by default
    return {"page": _clean(page), "snapshot": snap}



# ---------------- Phase 5: Strategy Intelligence ----------------
from .strategy import (generate_seo_strategy as _gen_seo,
                       generate_content_strategy as _gen_content, todays_focus as _focus)


@router.post("/audits/{audit_id}/seo-strategy")
async def gen_seo_strategy(audit_id: str, user=Depends(get_current_user)):
    await _owned_audit(audit_id, user)
    s = await _gen_seo(audit_id)
    if not s:
        raise HTTPException(status_code=409, detail="Run and analyze an audit first.")
    return s


@router.get("/audits/{audit_id}/seo-strategy")
async def get_seo_strategy(audit_id: str, user=Depends(get_current_user)):
    audit = await _owned_audit(audit_id, user)
    return audit.get("seo_strategy") or {"available": False, "message": "Generate your SEO strategy first."}


@router.post("/audits/{audit_id}/content-strategy")
async def gen_content_strategy(audit_id: str, user=Depends(get_current_user)):
    await _owned_audit(audit_id, user)
    s = await _gen_content(audit_id)
    if not s:
        raise HTTPException(status_code=409, detail="Run and analyze an audit first.")
    return s


@router.get("/audits/{audit_id}/content-strategy")
async def get_content_strategy(audit_id: str, user=Depends(get_current_user)):
    audit = await _owned_audit(audit_id, user)
    return audit.get("content_strategy") or {"available": False, "message": "Generate your content strategy first."}


@router.get("/audits/{audit_id}/todays-focus")
async def get_todays_focus(audit_id: str, user=Depends(get_current_user)):
    db = get_db()
    await _owned_audit(audit_id, user)
    issues = [i for i in await db.osq_issues.find({"audit_id": audit_id}).to_list(20000)
              if i.get("status") not in ("fixed", "ignored")]
    return {"todays_focus": _focus(issues)}


@router.post("/audits/{audit_id}/reanalyze")
async def reanalyze_audit(audit_id: str, user=Depends(get_current_user)):
    """Re-run Phase 3-5 analysis on an already-crawled audit (no recrawl)."""
    db = get_db()
    audit = await _owned_audit(audit_id, user)
    pages = await db.osq_audit_pages.count_documents({"audit_id": audit_id, "crawled": True})
    if pages == 0:
        raise HTTPException(status_code=409, detail="This audit has no stored crawled pages to analyze.")
    from .analysis import analyze_audit as _aa
    from .intelligence import analyze_intelligence as _ai
    await _aa(audit_id)
    await _ai(audit_id)
    fresh = await db.osq_audits.find_one({"id": audit_id})
    return {"status": "reanalyzed", "audit_id": audit_id,
            "analysis": (fresh or {}).get("analysis"),
            "intelligence_available": bool((fresh or {}).get("intelligence"))}



# ---------------- Phase 4: Intelligence output + Target Topic override ----------------
from pydantic import BaseModel as _TTBase


class TargetTopicRequest(_TTBase):
    target_topic: str = ""


@router.get("/audits/{audit_id}/intelligence")
async def get_audit_intelligence(audit_id: str, user=Depends(get_current_user)):
    audit = await _owned_audit(audit_id, user)
    intel = audit.get("intelligence")
    if not intel:
        return {"available": False, "message": "Intelligence not computed for this audit yet."}
    return {"available": True, **intel}


@router.put("/websites/{website_id}/target-topic")
async def set_target_topic(website_id: str, req: TargetTopicRequest, user=Depends(get_current_user)):
    db = get_db()
    await _owned_website(website_id, user)
    await db.osq_websites.update_one({"id": website_id},
                                     {"$set": {"target_topic_override": req.target_topic.strip(),
                                               "updated_at": now_iso()}})
    return {"status": "ok", "target_topic": req.target_topic.strip()}



# ---------------- Phase 3: Issues / Scores / Ignore handling ----------------
from pydantic import BaseModel as _BaseModel


class IgnoreRequest(_BaseModel):
    rule_id: str = None
    scope: str = "issue"      # issue | url | directory | rule
    url: str = None
    directory: str = None
    issue_id: str = None


@router.get("/audits/{audit_id}/issues")
async def list_audit_issues(audit_id: str, user=Depends(get_current_user),
                            category: str = None, severity: str = None, status: str = None):
    db = get_db()
    await _owned_audit(audit_id, user)
    q = {"audit_id": audit_id}
    if category:
        q["category"] = category
    if severity:
        q["severity"] = severity
    if status:
        q["status"] = status
    docs = await db.osq_issues.find(q).to_list(10000)
    return [_clean(d) for d in docs]


@router.get("/audits/{audit_id}/scores")
async def get_audit_scores(audit_id: str, user=Depends(get_current_user)):
    audit = await _owned_audit(audit_id, user)
    return audit.get("analysis") or {"analyzed": False,
                                      "message": "Analysis not available for this audit."}


# ---------------- Grouped Issues (authoritative) ----------------
@router.get("/audits/{audit_id}/score-summary")
async def get_score_summary(audit_id: str, user=Depends(get_current_user)):
    db = get_db()
    audit = await _owned_audit(audit_id, user)
    website = await db.osq_websites.find_one({"id": audit["website_id"]})
    analysis = audit.get("analysis") or {}
    # canonical sync: if a V2 score record exists for this audit, it is the single source of truth
    site = await db[_v2score.COL_SITE].find_one({"audit_id": audit_id})
    canonical = (site or {}).get("scores") or {}
    if canonical.get("search_presence_score") is not None:
        if user.get("role") != "admin":
            canonical = _v2score21.strip_internal(canonical)
        analysis = {**analysis, **canonical}
    return {
        "available": bool(analysis) and analysis.get("search_presence_score") is not None,
        "website": {"url": (website or {}).get("url"),
                    "business_name": (website or {}).get("business_name")},
        "audit": {"id": audit_id, "sequence": audit.get("sequence"),
                  "status": audit.get("status"),
                  "finished_at": audit.get("finished_at") or analysis.get("analyzed_at")},
        **analysis,
    }


@router.get("/audits/{audit_id}/issue-groups")
async def list_issue_groups(audit_id: str, user=Depends(get_current_user),
                            tab: str = None, category: str = None,
                            severity: str = None, status: str = None,
                            include_resolved: bool = False,
                            with_occurrences: bool = False):
    db = get_db()
    await _owned_audit(audit_id, user)
    q = {"audit_id": audit_id}
    if tab:
        q["tab"] = tab
    if category:
        q["category"] = category
    if severity:
        q["severity"] = severity
    if status:
        q["status"] = status
    elif not include_resolved:
        q["status"] = {"$nin": ["fixed", "ignored"]}
    proj = {"_id": 0, "fix_steps": 0}
    if not with_occurrences:
        proj.update({"occurrences": 0, "clusters": 0})
    docs = await db.osq_issue_groups.find(q, proj).to_list(2000)
    order = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3, "Opportunity": 4}
    docs.sort(key=lambda g: (order.get(g.get("severity"), 5), -g.get("affected_page_count", 0)))
    return docs


@router.get("/issue-groups/{group_id}")
async def get_issue_group(group_id: str, user=Depends(get_current_user)):
    db = get_db()
    g = await db.osq_issue_groups.find_one({"id": group_id})
    if not g:
        raise HTTPException(status_code=404, detail="Issue group not found.")
    if g["owner_id"] != user["id"] and user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="No access.")
    return _clean(g)


@router.post("/issue-groups/{group_id}/ignore")
async def ignore_issue_group(group_id: str, user=Depends(get_current_user)):
    db = get_db()
    g = await db.osq_issue_groups.find_one({"id": group_id})
    if not g:
        raise HTTPException(status_code=404, detail="Issue group not found.")
    if g["owner_id"] != user["id"] and user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="No access.")
    urls = [o["url"] for o in (g.get("occurrences") or [])]
    await db.osq_issues.update_many(
        {"audit_id": g["audit_id"], "rule_id": g["rule_id"], "url": {"$in": urls},
         "status": {"$nin": ["ignored", "fixed"]}},
        {"$set": {"status": "ignored"}})
    await db.osq_ignores.insert_one({
        "id": new_id(), "website_id": g["website_id"], "owner_id": g["owner_id"],
        "scope": "group", "rule_id": g["rule_id"], "url": None,
        "group_id": group_id, "created_at": now_iso()})
    await _recompute_after_change(g["audit_id"])
    return {"status": "ignored", "group_id": group_id}


@router.get("/audits/{audit_id}/issues-summary")
async def get_issues_summary(audit_id: str, user=Depends(get_current_user)):
    db = get_db()
    await _owned_audit(audit_id, user)
    groups = await db.osq_issue_groups.find(
        {"audit_id": audit_id}, {"_id": 0, "occurrences": 0, "clusters": 0, "fix_steps": 0}
    ).to_list(2000)
    active = [g for g in groups if g.get("status") not in ("fixed", "ignored")]

    def _sev(gs, s):
        return sum(1 for g in gs if g.get("severity") == s)

    by_tab = {}
    for g in active:
        t = g.get("tab", "Issues")
        b = by_tab.setdefault(t, {"tab": t, "groups": 0, "pages_attention": 0,
                                  "high_priority": 0, "opportunities": 0})
        b["groups"] += 1
        b["pages_attention"] += g.get("affected_page_count", 0)
        if g.get("severity") in ("Critical", "High"):
            b["high_priority"] += 1
        if g.get("severity") == "Opportunity":
            b["opportunities"] += 1

    by_category = {}
    for g in active:
        c = g.get("category")
        by_category.setdefault(c, 0)
        by_category[c] += 1

    return {
        "total_groups": len(active),
        "total_occurrences": sum(g.get("occurrence_count", 0) for g in active),
        "affected_pages": sum(g.get("affected_page_count", 0) for g in active),
        "by_severity": {
            "critical": _sev(active, "Critical"), "high": _sev(active, "High"),
            "medium": _sev(active, "Medium"), "low": _sev(active, "Low"),
            "opportunity": _sev(active, "Opportunity"),
        },
        "by_status": {
            "open": sum(1 for g in groups if g.get("status") == "open"),
            "recurring": sum(1 for g in groups if g.get("status") == "recurring"),
            "fixed": sum(1 for g in groups if g.get("status") == "fixed"),
            "ignored": sum(1 for g in groups if g.get("status") == "ignored"),
        },
        "by_tab": list(by_tab.values()),
        "by_category": by_category,
        "top_issues": sorted(
            [{"id": g["id"], "name": g["name"], "tab": g["tab"], "category": g["category"],
              "severity": g["severity"], "impact": g.get("impact"),
              "difficulty": g.get("difficulty"), "recommendation_type": g.get("recommendation_type"),
              "affected_page_count": g.get("affected_page_count", 0),
              "occurrence_count": g.get("occurrence_count", 0)}
             for g in active],
            key=lambda x: ({"Critical": 0, "High": 1, "Medium": 2, "Low": 3, "Opportunity": 4}
                           .get(x["severity"], 5), -x["affected_page_count"]))[:8],
    }


@router.post("/issues/{issue_id}/ignore")
async def ignore_issue(issue_id: str, user=Depends(get_current_user)):
    db = get_db()
    issue = await db.osq_issues.find_one({"id": issue_id})
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found.")
    if issue["owner_id"] != user["id"] and user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="No access.")
    await db.osq_issues.update_one({"id": issue_id}, {"$set": {"status": "ignored"}})
    await db.osq_ignores.insert_one({
        "id": new_id(), "website_id": issue["website_id"], "owner_id": user["id"],
        "scope": "issue", "rule_id": issue["rule_id"], "url": issue["url"],
        "issue_id": issue_id, "created_at": now_iso()})
    await _recompute_after_change(issue["audit_id"])
    return {"status": "ignored", "issue_id": issue_id}


async def _recompute_after_change(audit_id: str):
    """Recompute scores + rebuild issue groups after a status change (ignore).
    Does NOT recrawl or re-run rule detection."""
    db = get_db()
    from .scoring import compute_scores
    from .grouping import build_issue_groups
    audit = await db.osq_audits.find_one({"id": audit_id})
    if not audit:
        return
    prev = audit.get("analysis") or {}
    all_issues = await db.osq_issues.find({"audit_id": audit_id}).to_list(50000)
    eligible = prev.get("eligible_pages") or 1
    targeted = prev.get("targeted_pages") or eligible
    summary = compute_scores(all_issues, eligible, targeted)
    summary.update({k: prev.get(k) for k in ("rules_version", "analyzed_at",
                                             "audit_version", "phase4") if prev.get(k)})
    await db.osq_audits.update_one({"id": audit_id}, {"$set": {"analysis": summary}})
    await db.osq_scores.update_one({"audit_id": audit_id}, {"$set": summary}, upsert=True)
    await build_issue_groups(audit_id)


@router.post("/websites/{website_id}/ignore-rule")
async def ignore_rule(website_id: str, req: IgnoreRequest, user=Depends(get_current_user)):
    db = get_db()
    await _owned_website(website_id, user)
    await db.osq_ignores.insert_one({
        "id": new_id(), "website_id": website_id, "owner_id": user["id"],
        "scope": req.scope, "rule_id": req.rule_id, "url": req.url,
        "directory": req.directory, "created_at": now_iso()})
    return {"status": "ok", "scope": req.scope, "rule_id": req.rule_id}


@router.get("/websites/{website_id}/ignores")
async def list_ignores(website_id: str, user=Depends(get_current_user)):
    db = get_db()
    await _owned_website(website_id, user)
    docs = await db.osq_ignores.find({"website_id": website_id}).to_list(1000)
    return [_clean(d) for d in docs]


@router.delete("/ignores/{ignore_id}")
async def restore_ignored(ignore_id: str, user=Depends(get_current_user)):
    db = get_db()
    ig = await db.osq_ignores.find_one({"id": ignore_id})
    if not ig:
        raise HTTPException(status_code=404, detail="Ignore rule not found.")
    if ig["owner_id"] != user["id"] and user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="No access.")
    await db.osq_ignores.delete_one({"id": ignore_id})
    return {"status": "restored", "ignore_id": ignore_id}



# ==================================================================
# OmniSearchIQ V2 — Crawler & Evidence Engine (Step 1A)
# Isolated from V1: new versioned collections, engine metadata, no scoring.
# ==================================================================
from .v2 import (AUDIT_ENGINE_VERSION, CRAWLER_VERSION, EXTRACTOR_VERSION,
                 COL_URLS, COL_PAGES, COL_LINKS, COL_SITE)


@router.post("/v2/websites/{website_id}/crawl")
async def start_v2_crawl(website_id: str, page_limit: int = None, audit_type: str = None,
                         user=Depends(get_current_user)):
    """Queue a V2 evidence-engine crawl. Never runs V1 analysis/scoring."""
    db = get_db()
    cfg = await get_platform_config()
    if cfg.get("maintenance_mode"):
        raise HTTPException(status_code=503, detail="OmniSearchIQ is in maintenance mode. Please try again shortly.")
    website = await _owned_website(website_id, user)
    active = await db.osq_jobs.find_one({"website_id": website_id, "status": {"$in": _ACTIVE_JOB_STATES}})
    if active:
        # Duplicate-audit protection: return the existing active audit instead of a new job.
        return {**_clean(active), "already_running": True}

    tech_max = int(cfg.get("technical_crawl_max", 500))
    effective = min(int(page_limit), tech_max) if page_limit else tech_max
    effective = max(1, effective)

    seq = await db.osq_audits.count_documents({"website_id": website_id}) + 1
    atype = (audit_type or ("INITIAL" if seq == 1 else "MANUAL")).upper()
    if atype not in ("INITIAL", "MANUAL", "SCHEDULED"):
        atype = "MANUAL"
    audit_id = new_id()
    audit_doc = {
        "id": audit_id, "website_id": website_id, "owner_id": website["owner_id"],
        "sequence": seq, "status": "QUEUED", "immutable": True, "audit_type": atype,
        "audit_engine_version": AUDIT_ENGINE_VERSION, "crawler_version": CRAWLER_VERSION,
        "extractor_version": EXTRACTOR_VERSION, "ai_analysis_version": None,
        "scoring_version": None, "page_limit": effective,
        "crawl_status": "pending", "extraction_status": "pending", "analysis_status": "pending",
        "pages_crawled": 0, "pages_analyzed": 0, "pages_discovered": 0,
        "current_stage": "Preparing Audit", "progress_percentage": 0,
        "created_at": now_iso(), "started_wall": now_iso(),
    }
    await db.osq_audits.insert_one(audit_doc)

    job = {
        "id": new_id(), "website_id": website_id, "owner_id": website["owner_id"],
        "audit_id": audit_id, "type": "crawl", "engine_version": AUDIT_ENGINE_VERSION,
        "status": "queued", "phase": "queued", "progress": 0, "page_limit": effective,
        "audit_type": atype, "pages_crawled": 0, "pages_discovered": 0, "error": None,
        "created_at": now_iso(), "updated_at": now_iso(),
    }
    await db.osq_jobs.insert_one(job)
    # advance the weekly schedule window (config-ready; a production trigger calls run-due)
    nxt = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
    await db.osq_websites.update_one({"id": website_id},
                                     {"$set": {"last_audit_at": now_iso(), "next_scheduled_audit": nxt}})
    return _clean(job)


# ---- Phase 4: customer audit status, weekly schedule + entitlement (config-ready) ----
_STAGE_LABEL = {
    "queued": "Preparing Audit", "preparing": "Preparing Audit", "discovering": "Discovering Pages",
    "CRAWLING": "Crawling Website", "crawling": "Crawling Website", "EXTRACTING": "Validating Technical Signals",
    "processing": "Validating Technical Signals", "analyzing": "Understanding Content & Search Context",
    "scoring": "Calculating Search Presence", "completed": "Completed", "failed": "Audit could not be completed",
}
_AUDITS_PER_WEEK = {"automatic": 1, "manual": 1}


@router.get("/v2/websites/{website_id}/audit-status")
async def website_audit_status(website_id: str, user=Depends(get_current_user)):
    """Customer-facing audit lifecycle status: active progress or latest completed snapshot."""
    db = get_db()
    w = await _owned_website(website_id, user)
    job = await db.osq_jobs.find_one({"website_id": website_id, "status": {"$in": _ACTIVE_JOB_STATES}},
                                     sort=[("created_at", -1)])
    if job:
        stage = _STAGE_LABEL.get(job.get("phase")) or _STAGE_LABEL.get(job.get("status")) or "Working"
        return {"website_id": website_id, "state": "RUNNING", "progress_percent": job.get("progress", 0),
                "stage": stage, "message": stage, "pages_discovered": job.get("pages_discovered", 0),
                "pages_completed": job.get("pages_crawled", 0), "audit_id": job.get("audit_id"),
                "audit_type": job.get("audit_type")}
    failed = await db.osq_jobs.find_one({"website_id": website_id, "status": "failed"},
                                        sort=[("created_at", -1)])
    latest = await db.osq_audits.find_one({"website_id": website_id, "status": "COMPLETED"},
                                          sort=[("created_at", -1)])
    return {"website_id": website_id, "state": "IDLE",
            "last_failed": bool(failed) and not latest,
            "safe_failure_message": (failed or {}).get("error") and "We couldn't complete the last audit. Your previous results are unchanged." or None,
            "latest_completed_audit_id": (latest or {}).get("id"),
            "last_analyzed": (latest or {}).get("finished_at"),
            "next_scheduled_audit": w.get("next_scheduled_audit"),
            "schedule_status": w.get("schedule_status", "NOT_CONFIGURED")}


@router.get("/v2/websites/{website_id}/audit-schedule")
async def get_audit_schedule(website_id: str, user=Depends(get_current_user)):
    w = await _owned_website(website_id, user)
    return {"website_id": website_id,
            "schedule_status": w.get("schedule_status", "NOT_CONFIGURED"),
            "automatic_audits_per_week": w.get("automatic_audits_per_week", _AUDITS_PER_WEEK["automatic"]),
            "manual_audits_per_week": w.get("manual_audits_per_week", _AUDITS_PER_WEEK["manual"]),
            "manual_entitlement": "CONFIGURATION_READY",
            "last_audit_at": w.get("last_audit_at"), "next_scheduled_audit": w.get("next_scheduled_audit")}


@router.put("/v2/websites/{website_id}/audit-schedule")
async def set_audit_schedule(website_id: str, body: dict, user=Depends(get_current_user)):
    db = get_db()
    await _owned_website(website_id, user)
    status = (body.get("schedule_status") or "ACTIVE").upper()
    if status not in ("ACTIVE", "PAUSED", "NOT_CONFIGURED"):
        status = "ACTIVE"
    upd = {"schedule_status": status}
    if status == "ACTIVE" and not (await db.osq_websites.find_one({"id": website_id})).get("next_scheduled_audit"):
        upd["next_scheduled_audit"] = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
    await db.osq_websites.update_one({"id": website_id}, {"$set": upd})
    return await get_audit_schedule(website_id, user)


@router.post("/v2/scheduler/run-due")
async def run_due_scheduled_audits(user=Depends(require_admin)):
    """Idempotent due-audit trigger. A production scheduler (cron/uptime ping) calls this.

    Creates at most one SCHEDULED crawl per active website whose window has elapsed and
    which has no active job. Week-window dedup prevents duplicates on repeated invocation.
    """
    db = get_db()
    now = datetime.now(timezone.utc)
    week_tag = now.strftime("%G-W%V")
    triggered, skipped = [], 0
    cursor = db.osq_websites.find({"schedule_status": "ACTIVE"})
    async for w in cursor:
        wid = w["id"]
        nxt = w.get("next_scheduled_audit")
        if nxt and nxt > now.isoformat():
            skipped += 1
            continue
        if w.get("last_scheduled_week") == week_tag:
            skipped += 1
            continue
        active = await db.osq_jobs.find_one({"website_id": wid, "status": {"$in": _ACTIVE_JOB_STATES}})
        if active:
            skipped += 1
            continue
        await db.osq_websites.update_one({"id": wid}, {"$set": {"last_scheduled_week": week_tag}})
        triggered.append(wid)
    return {"triggered_count": len(triggered), "skipped": skipped, "week": week_tag,
            "note": "PRODUCTION SCHEDULER TRIGGER REQUIRED: call this endpoint every ~24h.",
            "website_ids": triggered[:50]}



@router.get("/v2/audits/{audit_id}")
async def get_v2_audit(audit_id: str, user=Depends(get_current_user)):
    audit = await _owned_audit(audit_id, user)
    if str(audit.get("audit_engine_version")) != AUDIT_ENGINE_VERSION:
        raise HTTPException(status_code=409, detail="Not a V2 audit.")
    return _clean(audit)


@router.get("/v2/audits/{audit_id}/crawl-details")
async def get_v2_crawl_details(audit_id: str, user=Depends(get_current_user)):
    db = get_db()
    audit = await _owned_audit(audit_id, user)
    site = await db[COL_SITE].find_one({"audit_id": audit_id})
    return {
        "audit_id": audit_id, "status": audit.get("status"),
        "current_stage": audit.get("current_stage"),
        "engine_version": audit.get("audit_engine_version"),
        "crawler_version": audit.get("crawler_version"),
        "extractor_version": audit.get("extractor_version"),
        "metrics": audit.get("metrics") or {},
        "started_at": audit.get("started_at"), "completed_at": audit.get("completed_at"),
        "site": _clean(site) if site else None,
    }


@router.get("/v2/audits/{audit_id}/urls")
async def list_v2_urls(audit_id: str, user=Depends(get_current_user),
                       view: str = "all", limit: int = 1000):
    db = get_db()
    await _owned_audit(audit_id, user)
    q = {"audit_id": audit_id}
    if view == "crawled":
        q["crawl_status"] = "crawled"
    elif view == "redirected":
        q["crawl_status"] = "redirected"
    elif view == "failed":
        q["crawl_status"] = "failed"
    elif view == "excluded":
        q["eligible_for_crawl"] = False
    elif view == "external":
        q["classification"] = "EXTERNAL"
    elif view == "blocked":
        q["eligibility_reason"] = "robots.txt blocked"
    docs = await db[COL_URLS].find(q).sort("depth", 1).to_list(limit)
    return [_clean(d) for d in docs]


@router.get("/v2/audits/{audit_id}/pages")
async def list_v2_pages(audit_id: str, user=Depends(get_current_user), limit: int = 1000):
    """Factual page rows only (NO SEO/AEO/GEO scores — analysis pending)."""
    db = get_db()
    await _owned_audit(audit_id, user)
    docs = await db[COL_PAGES].find({"audit_id": audit_id}).sort(
        "architecture.depth", 1).to_list(limit)
    rows = []
    for d in docs:
        md, cf, arch, mc = d["metadata"], d["crawl_facts"], d["architecture"], d["main_content"]
        rows.append({
            "id": d["id"], "url": d["page_identity"]["normalized_url"],
            "final_url": d["page_identity"]["final_url"],
            "status_code": cf.get("status_code"), "indexable": cf.get("indexable"),
            "canonical": md.get("canonical"), "title": md.get("title"),
            "h1": (d["headings"]["h1"][0] if d["headings"]["h1"] else None),
            "word_count": mc.get("word_count"), "depth": arch.get("depth"),
            "incoming_internal_links": arch.get("incoming_internal_links"),
            "outgoing_internal_links": arch.get("outgoing_internal_links"),
            "is_potential_orphan": arch.get("is_potential_orphan"),
            "response_size": cf.get("response_size"),
            "content_blocks": len(d.get("content_blocks") or []),
            "extraction_confidence": d["extraction"].get("confidence"),
            "analysis_status": "Analysis Pending",
        })
    return rows


@router.get("/v2/pages/{page_id}/knowledge")
async def get_v2_page_knowledge(page_id: str, user=Depends(get_current_user)):
    """Full PageKnowledge evidence object (admin/debug Evidence Inspector)."""
    db = get_db()
    pk = await db[COL_PAGES].find_one({"id": page_id})
    if not pk:
        raise HTTPException(status_code=404, detail="Page not found.")
    if pk["owner_id"] != user["id"] and user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="No access to this page.")
    is_admin = user.get("role") == "admin"
    if not is_admin and isinstance(pk.get("ai_analysis"), dict):
        pk["ai_analysis"] = {k: v for k, v in pk["ai_analysis"].items() if k != "_meta"}
    return _clean(pk)


@router.get("/v2/pages/{page_id}/snapshot")
async def get_v2_page_snapshot(page_id: str, user=Depends(get_current_user)):
    db = get_db()
    pk = await db[COL_PAGES].find_one({"id": page_id}, {"owner_id": 1})
    if not pk:
        raise HTTPException(status_code=404, detail="Page not found.")
    if pk["owner_id"] != user["id"] and user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="No access.")
    snap = await db.osq_page_snapshots.find_one({"page_id": page_id})
    if not snap:
        raise HTTPException(status_code=404, detail="Snapshot not found.")
    return {"html": snap.get("html", ""), "url": snap.get("url"),
            "final_url": snap.get("final_url"), "captured_at": snap.get("captured_at")}


# ---- Step 1B: AI Audit Intelligence (Together AI over PageKnowledge) ----
from .v2 import ai as _v2ai


async def _owned_page(page_id, user):
    db = get_db()
    pk = await db[COL_PAGES].find_one({"id": page_id})
    if not pk:
        raise HTTPException(status_code=404, detail="Page not found.")
    if pk["owner_id"] != user["id"] and user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="No access to this page.")
    return pk


def _sanitize_analysis(analysis, is_admin):
    """Strip provider/model/token/cost internals for non-admin users."""
    if is_admin or not isinstance(analysis, dict):
        return analysis
    return {k: v for k, v in analysis.items() if k != "_meta"}


_FRIENDLY = {
    "AI_RETRY_LATER": "Analysis is temporarily delayed. We'll retry automatically shortly.",
    "AI_INVALID_OUTPUT": "We're reprocessing this analysis. Please try again shortly.",
    "AI_FAILED": "Analysis could not be completed yet. Please try again later.",
}


def _friendly_ai_error(err_str, is_admin):
    if is_admin:
        return err_str  # admins get the raw internal detail
    for code, msg in _FRIENDLY.items():
        if code in err_str:
            return msg
    return "Analysis could not be completed yet. Please try again later."


@router.post("/v2/pages/{page_id}/ai-analyze")
async def ai_analyze_page(page_id: str, force: bool = False, user=Depends(get_current_user)):
    db = get_db()
    pk = await _owned_page(page_id, user)
    is_admin = user.get("role") == "admin"
    try:
        result, reused = await _v2ai.analyze_with_reuse(db, pk, force=force)
    except _v2ai.AIError as e:
        raise HTTPException(status_code=503, detail=_friendly_ai_error(str(e), is_admin))
    return {"page_id": page_id, "analysis_version": _v2ai.AI_ANALYSIS_VERSION,
            "reused": reused, "analysis": _sanitize_analysis(result, is_admin)}


@router.get("/v2/pages/{page_id}/ai-analysis")
async def get_ai_analysis(page_id: str, user=Depends(get_current_user)):
    pk = await _owned_page(page_id, user)
    if not pk.get("ai_analysis"):
        raise HTTPException(status_code=404, detail="No analysis available yet for this page.")
    is_admin = user.get("role") == "admin"
    return {"page_id": page_id, "analysis_version": pk.get("ai_analysis_version"),
            "ai_status": pk.get("ai_status"), "ai_analyzed_at": pk.get("ai_analyzed_at"),
            "analysis": _sanitize_analysis(pk["ai_analysis"], is_admin)}


@router.post("/v2/audits/{audit_id}/ai-analyze")
async def ai_analyze_audit(audit_id: str, limit: int = 10, force: bool = False,
                           user=Depends(get_current_user)):
    """Queue a resumable, per-page background analysis (hash-reuse + capped concurrency)."""
    db = get_db()
    await _owned_audit(audit_id, user)
    pages = await db[COL_PAGES].find({"audit_id": audit_id}, {"page_identity.normalized_url": 1}).sort(
        "architecture.depth", 1).to_list(limit)
    urls = [p["page_identity"]["normalized_url"] for p in pages]
    await db[COL_PAGES].update_many(
        {"audit_id": audit_id, "page_identity.normalized_url": {"$in": urls}, "ai_status": {"$exists": False}},
        {"$set": {"ai_status": "AI_PENDING"}})

    async def _bg():
        try:
            await _v2ai.run_batch(db, audit_id, urls=urls, force=force)
        except Exception as e:  # noqa: BLE001
            logging.getLogger("osq.v2.ai").error("batch failed: %s", e)

    asyncio.create_task(_bg())
    return {"audit_id": audit_id, "queued_pages": len(urls), "status": "analyzing",
            "message": "Deep analysis is running in the background."}


@router.get("/v2/audits/{audit_id}/ai-summary")
async def ai_summary(audit_id: str, user=Depends(get_current_user)):
    db = get_db()
    await _owned_audit(audit_id, user)
    docs = await db[COL_PAGES].find(
        {"audit_id": audit_id, "ai_analysis": {"$exists": True}, "ai_status": "AI_COMPLETED"},
        {"page_identity.normalized_url": 1, "ai_analysis": 1, "ai_analyzed_at": 1}).to_list(1000)
    total = await db[COL_PAGES].count_documents({"audit_id": audit_id})
    failed = await db[COL_PAGES].count_documents({"audit_id": audit_id, "ai_status": {"$in": ["AI_FAILED", "AI_INVALID_OUTPUT"]}})

    def _dist(dim):
        c = {"strong": 0, "moderate": 0, "weak": 0}
        for d in docs:
            r = ((d["ai_analysis"].get(dim) or {}).get("rating"))
            if r in c:
                c[r] += 1
        return c
    return {
        "audit_id": audit_id, "analyzed_pages": len(docs), "total_pages": total,
        "failed_pages": failed,
        "analysis_coverage": round(len(docs) / max(1, total), 4),
        "coverage_label": f"{len(docs)} of {total} pages analyzed",
        "ratings": {"seo": _dist("seo_assessment"), "aeo": _dist("aeo_assessment"),
                    "geo": _dist("geo_assessment"), "content_quality": _dist("content_assessment")},
        "pages": [{"url": d["page_identity"]["normalized_url"],
                   "page_type": d["ai_analysis"].get("page_type"),
                   "seo": d["ai_analysis"].get("seo_assessment", {}).get("rating"),
                   "aeo": d["ai_analysis"].get("aeo_assessment", {}).get("rating"),
                   "geo": d["ai_analysis"].get("geo_assessment", {}).get("rating"),
                   "high_issues": sum(1 for i in d["ai_analysis"].get("findings", []) if i.get("severity") == "high")}
                  for d in docs],
    }


@router.get("/v2/audits/{audit_id}/ai-cost")
async def ai_cost(audit_id: str, user=Depends(require_admin)):
    """ADMIN-ONLY cost & provider observability."""
    db = get_db()
    docs = await db.osq_v2_ai.find({"audit_id": audit_id}).to_list(2000)
    agg = {"requests": len(docs), "input_tokens": 0, "output_tokens": 0,
           "total_cost_usd": 0.0, "fallback_requests": 0, "total_retries": 0,
           "latency_ms_sum": 0, "models": {}}
    for d in docs:
        m = d.get("meta") or {}
        agg["input_tokens"] += m.get("prompt_tokens", 0)
        agg["output_tokens"] += m.get("completion_tokens", 0)
        agg["total_cost_usd"] += m.get("estimated_cost_usd", 0) or 0
        agg["fallback_requests"] += 1 if m.get("fallback_used") else 0
        agg["total_retries"] += m.get("retry_count", 0)
        agg["latency_ms_sum"] += m.get("latency_ms", 0)
        mu = m.get("model_used", "unknown")
        agg["models"][mu] = agg["models"].get(mu, 0) + 1
    n = max(1, len(docs))
    agg["avg_cost_per_page_usd"] = round(agg["total_cost_usd"] / n, 6)
    agg["avg_latency_ms"] = int(agg["latency_ms_sum"] / n)
    agg["total_cost_usd"] = round(agg["total_cost_usd"], 6)
    return agg


# ---- Step 1C: Cross-page / cluster / site intelligence ----
from .v2 import site as _v2site


@router.post("/v2/audits/{audit_id}/site-intelligence")
async def build_site_intelligence(audit_id: str, force: bool = False, user=Depends(get_current_user)):
    await _owned_audit(audit_id, user)

    async def _bg():
        try:
            await _v2site.run_site_intelligence(audit_id, force=force)
        except Exception as e:  # noqa: BLE001
            logging.getLogger("osq.v2.site").error("site intel failed: %s", e)

    asyncio.create_task(_bg())
    return {"audit_id": audit_id, "status": "analyzing",
            "message": "Site intelligence is being generated in the background."}


@router.get("/v2/audits/{audit_id}/site-intelligence")
async def get_site_intelligence(audit_id: str, user=Depends(get_current_user)):
    db = get_db()
    await _owned_audit(audit_id, user)
    doc = await db[_v2site.COL_SITE].find_one({"audit_id": audit_id})
    si = (doc or {}).get("site_intelligence")
    if not si:
        raise HTTPException(status_code=404, detail="Site intelligence not generated yet.")
    is_admin = user.get("role") == "admin"
    out = {k: v for k, v in si.items() if not k.startswith("_")}
    if is_admin:
        out["_meta_admin"] = (doc or {}).get("site_intel_meta")
    return out


# ---- Step 1D: Scoring + Prioritization (ZERO AI calls) ----
from .v2 import scoring as _v2score
from .v2 import scoring_v21 as _v2score21
# ---- Step 3A: Competitor Research (foundation) ----
from .v2 import competitor as _v2comp
from pydantic import BaseModel as _CSBase
from typing import Optional as _Opt, List as _List, Dict as _Dict, Any as _Any


class CompetitorResearchCreate(_CSBase):
    name: str
    website_id: _Opt[str] = None
    website_url: _Opt[str] = None
    competitors: _List[str] = []


@router.get("/v2/competitor-research")
async def list_competitor_research(user=Depends(get_current_user)):
    db = get_db()
    docs = await db[_v2comp.COL_RESEARCH].find({"owner_id": user["id"]}).sort("updated_at", -1).to_list(100)
    return [{"id": d["id"], "name": d["name"], "website_domain": d.get("website_domain"),
             "competitors": d.get("competitors", []), "status": d.get("status", "NOT_STARTED"),
             "updated_at": d.get("updated_at")} for d in docs]


@router.post("/v2/competitor-research")
async def create_competitor_research(body: CompetitorResearchCreate, user=Depends(get_current_user)):
    db = get_db()
    w, st = await _cs_resolve_website(db, user, body.website_id, body.website_url)
    if not w:
        raise HTTPException(status_code=404, detail="WEBSITE_NOT_FOUND")
    if not st["has_intelligence"]:
        raise HTTPException(status_code=409, detail="WEBSITE_ANALYSIS_REQUIRED")
    primary_domain = st["domain"]
    accepted, rejected, seen = [], [], set()
    for raw in (body.competitors or [])[:3]:
        ok, val = _v2comp.validate_competitor(raw, primary_domain, seen)
        if ok:
            seen.add(val)
            accepted.append(val)
        else:
            rejected.append({"input": raw, "reason": val})
    if not accepted:
        raise HTTPException(status_code=400, detail={"error": "NO_VALID_COMPETITORS", "rejected": rejected})
    doc = {"id": new_id(), "owner_id": user["id"], "name": body.name.strip() or "Competitor research",
           "website_id": w["id"], "website_domain": primary_domain, "audit_id": st["audit_id"],
           "source_version": _v2comp.EVIDENCE_VERSION, "competitors": accepted,
           "rejected_competitors": rejected, "status": "NOT_STARTED",
           "competitor_profiles": [], "coverage": {}, "created_at": now_iso(), "updated_at": now_iso()}
    await db[_v2comp.COL_RESEARCH].insert_one(doc)
    return {k: v for k, v in doc.items() if k != "_id"}


async def _owned_research(rid, user):
    db = get_db()
    d = await db[_v2comp.COL_RESEARCH].find_one({"id": rid})
    if not d:
        raise HTTPException(status_code=404, detail="Research not found.")
    if d["owner_id"] != user["id"] and user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="No access to this research.")
    return d


@router.get("/v2/competitor-research/{rid}")
async def get_competitor_research(rid: str, user=Depends(get_current_user)):
    d = await _owned_research(rid, user)
    out = _clean(d)
    if user.get("role") != "admin":
        out.pop("_ai_meta", None)
    return out


@router.post("/v2/competitor-research/{rid}/analyze")
async def analyze_competitor_research(rid: str, user=Depends(get_current_user)):
    """Kick off the comparison synthesis in the BACKGROUND (it exceeds the 60s
    ingress timeout). Poll GET /status until ANALYSIS_COMPLETE / ANALYSIS_FAILED."""
    db = get_db()
    d = await _owned_research(rid, user)
    if not d.get("competitor_profiles"):
        raise HTTPException(status_code=409, detail="COMPETITORS_NOT_CRAWLED")
    await db[_v2comp.COL_RESEARCH].update_one({"id": rid},
        {"$set": {"status": "ANALYZING", "error": None, "updated_at": now_iso()}})

    async def _bg():
        from .v2 import competitor_compare as _v2cmp
        try:
            fresh = await db[_v2comp.COL_RESEARCH].find_one({"id": rid})
            await _v2cmp.analyze(fresh)
        except Exception as e:  # noqa: BLE001
            logging.getLogger("osq.v2.competitor").error("analyze failed: %s", e)
            await db[_v2comp.COL_RESEARCH].update_one({"id": rid},
                {"$set": {"status": "ANALYSIS_FAILED", "error": str(e)[:300], "updated_at": now_iso()}})

    asyncio.create_task(_bg())
    return {"id": rid, "status": "ANALYZING", "message": "Building your comparison in the background."}


@router.get("/v2/competitor-research/{rid}/export.pdf")
async def export_competitor_research_pdf(rid: str, user=Depends(get_current_user)):
    from fastapi.responses import Response
    from .v2 import competitor_pdf as _v2pdf
    d = await _owned_research(rid, user)
    if not d.get("comparison"):
        raise HTTPException(status_code=409, detail="This research has not been analyzed yet.")
    pdf_bytes = _v2pdf.build_pdf(d)
    safe = "".join(ch if ch.isalnum() or ch in "-_" else "-" for ch in (d.get("name") or "competitor-brief"))[:60]
    return Response(content=pdf_bytes, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{safe}.pdf"'})



async def _run_competitor_crawl(rid, max_pages):
    db = get_db()
    d = await db[_v2comp.COL_RESEARCH].find_one({"id": rid})
    if not d:
        return
    await db[_v2comp.COL_RESEARCH].update_one({"id": rid}, {"$set": {"status": "CRAWLING_COMPETITORS", "updated_at": now_iso()}})
    coverage, profiles = {}, []
    try:
        for dom in d.get("competitors", []):
            stats = await _v2comp.crawl_competitor(db, rid, dom, max_pages)
            coverage[dom] = stats
            pages = await db[_v2comp.COL_COMP_PAGES].find({"research_id": rid, "domain": dom}).to_list(500)
            profiles.append(_v2comp.build_profile(dom, pages))
            await db[_v2comp.COL_RESEARCH].update_one({"id": rid}, {"$set": {"coverage": coverage, "competitor_profiles": profiles, "updated_at": now_iso()}})
        # Evidence + profiles ready; comparison intelligence is the next slice.
        await db[_v2comp.COL_RESEARCH].update_one({"id": rid}, {"$set": {"status": "PROFILES_READY", "updated_at": now_iso()}})
        await _notify(db, d.get("owner_id"), ntype="ANALYSIS_COMPLETED", category="ANALYSIS",
                      title="Competitor Research Ready",
                      message=f"Your competitor research for {d.get('website_domain') or 'your website'} is ready.",
                      action_label="View Competitor Research", action_url="/app/competitors",
                      related_website_id=d.get("website_id"), related_resource_type="competitor_research",
                      related_resource_id=rid, dedup_key=f"comp_done:{rid}")
    except Exception as e:  # noqa: BLE001
        await db[_v2comp.COL_RESEARCH].update_one({"id": rid}, {"$set": {"status": "ANALYSIS_FAILED", "error": str(e)[:300], "updated_at": now_iso()}})


@router.post("/v2/competitor-research/{rid}/crawl")
async def crawl_competitor_research(rid: str, max_pages: int = 100, user=Depends(get_current_user)):
    await _owned_research(rid, user)
    max_pages = max(10, min(max_pages, _v2comp.DEFAULT_MAX_PAGES))
    asyncio.create_task(_run_competitor_crawl(rid, max_pages))
    return {"id": rid, "status": "CRAWLING_COMPETITORS", "max_pages": max_pages}


@router.get("/v2/competitor-research/{rid}/status")
async def competitor_research_status(rid: str, user=Depends(get_current_user)):
    d = await _owned_research(rid, user)
    return {"id": rid, "status": d.get("status"), "coverage": d.get("coverage", {}),
            "competitor_profiles": d.get("competitor_profiles", []), "error": d.get("error")}


@router.delete("/v2/competitor-research/{rid}")
async def delete_competitor_research(rid: str, user=Depends(get_current_user)):
    db = get_db()
    await _owned_research(rid, user)
    await db[_v2comp.COL_RESEARCH].delete_one({"id": rid})
    await db[_v2comp.COL_COMP_PAGES].delete_many({"research_id": rid})
    return {"status": "deleted", "id": rid}


# ---- Step 2A: Content Strategy Intelligence ----
from .v2 import content_strategy as _v2cs


class ContentStrategyCreate(_CSBase):
    name: str
    mode: str = "existing"           # existing | new | new_with_site
    scope: str = "Entire Website"
    business_context: _Dict[str, _Any] = {}
    keywords_raw: _List[str] = []
    website_id: _Opt[str] = None
    website_url: _Opt[str] = None
    audit_id: _Opt[str] = None


class ResolveWebsiteReq(_CSBase):
    website_id: _Opt[str] = None
    url: _Opt[str] = None


def _cs_domain(url):
    from urllib.parse import urlparse
    u = (url or "").strip()
    if u and not u.startswith("http"):
        u = "https://" + u
    net = urlparse(u).netloc.lower()
    return net[4:] if net.startswith("www.") else net


async def _cs_audit_state(db, website_id):
    """Customer-facing analysis state for a website (no audit IDs exposed)."""
    a = await db.osq_audits.find_one({"website_id": website_id, "audit_engine_version": "2.0"},
                                     sort=[("sequence", -1)])
    if not a:
        return {"state": "NEVER_AUDITED", "audit_id": None, "has_intelligence": False, "last_analyzed": None}
    site = await db[_v2cs.COL_SITE].find_one({"audit_id": a["id"]}) or {}
    has_intel = bool(site.get("site_intelligence") and site.get("scores"))
    status = (a.get("status") or "").upper()
    if has_intel:
        state = "ANALYSIS_COMPLETE"
    elif status in ("FAILED", "ERROR"):
        state = "ANALYSIS_FAILED"
    elif status in ("CRAWL_PENDING", "PENDING", "QUEUED", "CREATED"):
        state = "CRAWL_PENDING"
    else:
        state = "ANALYSIS_IN_PROGRESS"
    return {"state": state, "audit_id": a["id"], "has_intelligence": has_intel,
            "last_analyzed": a.get("completed_at") or a.get("last_updated_at") or a.get("created_at")}


async def _cs_resolve_website(db, user, website_id=None, url=None):
    """Resolve to a website OWNED BY THE USER (ownership enforced server-side).
    Never creates a website record, never triggers a crawl."""
    w = None
    if website_id:
        w = await db.osq_websites.find_one({"id": website_id, "owner_id": user["id"]})
    elif url:
        dom = _cs_domain(url)
        if dom:
            for cand in await db.osq_websites.find({"owner_id": user["id"]}).to_list(300):
                if _cs_domain(cand.get("url")) == dom:
                    w = cand
                    break
    if not w:
        return None, {"state": "NEVER_AUDITED", "has_intelligence": False,
                      "domain": _cs_domain(url) if url else None, "audit_id": None, "last_analyzed": None}
    st = await _cs_audit_state(db, w["id"])
    st["domain"] = _cs_domain(w.get("url"))
    st["url"] = w.get("url")
    return w, st


@router.get("/v2/content-strategy/websites")
async def cs_list_websites(user=Depends(get_current_user)):
    db = get_db()
    ws = await db.osq_websites.find({"owner_id": user["id"]}).sort("updated_at", -1).to_list(300)
    out = []
    for w in ws:
        st = await _cs_audit_state(db, w["id"])
        out.append({"website_id": w["id"], "url": w.get("url"), "domain": _cs_domain(w.get("url")),
                    "business_name": w.get("business_name"), "state": st["state"],
                    "has_intelligence": st["has_intelligence"], "last_analyzed": st["last_analyzed"]})
    out.sort(key=lambda x: (0 if x["has_intelligence"] else 1, x["domain"] or ""))
    return out


@router.post("/v2/content-strategy/resolve-website")
async def cs_resolve_website(body: ResolveWebsiteReq, user=Depends(get_current_user)):
    db = get_db()
    w, st = await _cs_resolve_website(db, user, body.website_id, body.url)
    return {"found": bool(w), "website_id": (w or {}).get("id"), "domain": st.get("domain"),
            "url": st.get("url"), "state": st["state"], "has_intelligence": st["has_intelligence"],
            "last_analyzed": st.get("last_analyzed")}


@router.get("/v2/content-strategies")
async def list_content_strategies(user=Depends(get_current_user)):
    db = get_db()
    docs = await db[_v2cs.COL_STRAT].find({"owner_id": user["id"]}).sort("updated_at", -1).to_list(100)
    return [{"id": d["id"], "name": d["name"], "mode": d["mode"], "scope": d.get("scope"),
             "website_domain": d.get("website_domain"), "status": d.get("status", "draft"),
             "updated_at": d.get("updated_at"), "generated": bool(d.get("strategy"))} for d in docs]


@router.post("/v2/content-strategies")
async def create_content_strategy(body: ContentStrategyCreate, user=Depends(get_current_user)):
    db = get_db()
    website_id = website_domain = audit_id = None
    mode = body.mode
    if body.mode == "existing":
        w, st = await _cs_resolve_website(db, user, body.website_id, body.website_url)
        if not w:
            raise HTTPException(status_code=404, detail="WEBSITE_NOT_FOUND")
        if not st["has_intelligence"]:
            raise HTTPException(status_code=409, detail="WEBSITE_ANALYSIS_REQUIRED")
        website_id, website_domain, audit_id = w["id"], st["domain"], st["audit_id"]
    else:
        # Mode B — website is OPTIONAL; only attach if it has usable intelligence
        if body.website_id or body.website_url:
            w, st = await _cs_resolve_website(db, user, body.website_id, body.website_url)
            if w and st["has_intelligence"]:
                website_id, website_domain, audit_id = w["id"], st["domain"], st["audit_id"]
                mode = "new_with_site"
            else:
                mode = "new"
        else:
            mode = "new"
    doc = {"id": new_id(), "owner_id": user["id"], "name": body.name.strip() or "Untitled strategy",
           "mode": mode, "scope": body.scope, "business_context": body.business_context,
           "keywords_raw": body.keywords_raw, "website_id": website_id, "website_domain": website_domain,
           "audit_id": audit_id, "source_version": _v2cs.CS_VERSION, "status": "draft",
           "strategy": None, "context_hash": None, "created_at": now_iso(), "updated_at": now_iso()}
    await db[_v2cs.COL_STRAT].insert_one(doc)
    return {k: v for k, v in doc.items() if k != "_id"}


async def _owned_strategy(sid, user):
    db = get_db()
    d = await db[_v2cs.COL_STRAT].find_one({"id": sid})
    if not d:
        raise HTTPException(status_code=404, detail="Strategy not found.")
    if d["owner_id"] != user["id"] and user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="No access to this strategy.")
    return d


@router.get("/v2/content-strategies/{sid}")
async def get_content_strategy_v2(sid: str, user=Depends(get_current_user)):
    d = await _owned_strategy(sid, user)
    out = _clean(d)
    if user.get("role") != "admin":
        out.pop("_ai_meta", None)
    return out


@router.put("/v2/content-strategies/{sid}")
async def update_content_strategy(sid: str, body: ContentStrategyCreate, user=Depends(get_current_user)):
    db = get_db()
    await _owned_strategy(sid, user)
    upd = {"name": body.name.strip(), "mode": body.mode, "scope": body.scope,
           "business_context": body.business_context, "keywords_raw": body.keywords_raw,
           "updated_at": now_iso()}
    if body.audit_id:
        upd["audit_id"] = body.audit_id
    await db[_v2cs.COL_STRAT].update_one({"id": sid}, {"$set": upd})
    return _clean(await db[_v2cs.COL_STRAT].find_one({"id": sid}))


@router.post("/v2/content-strategies/{sid}/generate")
async def generate_content_strategy_v2(sid: str, force: bool = False, user=Depends(get_current_user)):
    d = await _owned_strategy(sid, user)
    try:
        strategy, reused, calls = await _v2cs.generate(d, force=force)
    except _v2ai.AIError as e:
        raise HTTPException(status_code=503, detail=_friendly_ai_error(str(e), user.get("role") == "admin"))
    if not reused:
        label = d.get("website_domain") or d.get("name") or "your website"
        await _notify(get_db(), user["id"], ntype="ANALYSIS_COMPLETED", category="ANALYSIS",
                      title="Content Strategy Ready", message=f"Your content strategy for {label} is ready.",
                      action_label="View Content Strategy", action_url="/app/content-strategy",
                      related_resource_type="content_strategy", related_resource_id=sid,
                      dedup_key=f"cs_done:{sid}")
    return {"id": sid, "reused": reused, "ai_calls": calls, "strategy": strategy}


@router.delete("/v2/content-strategies/{sid}")
async def delete_content_strategy(sid: str, user=Depends(get_current_user)):
    db = get_db()
    await _owned_strategy(sid, user)
    await db[_v2cs.COL_STRAT].delete_one({"id": sid})
    return {"status": "deleted", "id": sid}


@router.post("/v2/audits/{audit_id}/scores")
async def build_scores(audit_id: str, user=Depends(get_current_user)):
    await _owned_audit(audit_id, user)
    return await _v2score21.run_scoring(audit_id)


@router.get("/v2/audits/{audit_id}/scores")
async def get_scores(audit_id: str, user=Depends(get_current_user)):
    db = get_db()
    await _owned_audit(audit_id, user)
    doc = await db[_v2score.COL_SITE].find_one({"audit_id": audit_id})
    sc = (doc or {}).get("scores")
    if not sc:
        raise HTTPException(status_code=404, detail="Scores not calculated yet.")
    if user.get("role") != "admin":
        sc = _v2score21.strip_internal(sc)
    return sc


@router.get("/v2/websites/{website_id}/score")
async def get_website_canonical_score(website_id: str, user=Depends(get_current_user)):
    """Canonical Search Presence score for a website's latest completed audit.

    Single source of truth read by Dashboard / Website Management / SEO Strategy context.
    """
    db = get_db()
    await _owned_website(website_id, user)
    rec = await _v2score21.get_canonical_for_website(db, website_id)
    if not rec:
        return {"website_id": website_id, "available": False, "search_presence_score": None}
    if user.get("role") != "admin":
        rec = _v2score21.strip_internal(rec)
    return {"website_id": website_id, "available": rec.get("search_presence_score") is not None,
            "audit_id": rec.get("audit_id"), "scoring_version": rec.get("scoring_version"),
            "search_presence_score": rec.get("search_presence_score"),
            "search_presence_band": rec.get("search_presence_band"),
            "score_label": rec.get("score_label"), "score_status": rec.get("score_status"),
            "analysis_confidence": rec.get("analysis_confidence"),
            "site_coverage": rec.get("site_coverage"), "check_coverage": rec.get("check_coverage"),
            "contextual_depth": rec.get("contextual_depth"),
            "categories": rec.get("categories", []), "why_this_score": rec.get("why_this_score"),
            "meaningful_pages": rec.get("meaningful_pages"), "total_pages": rec.get("total_pages"),
            "last_analyzed": rec.get("completed_at")}


@router.get("/v2/audits/{audit_id}/page-scores")
async def get_page_scores(audit_id: str, user=Depends(get_current_user), limit: int = 1000):
    """Deterministic per-page V2 scores (coverage-aware). ZERO AI calls."""
    db = get_db()
    await _owned_audit(audit_id, user)
    pages = await db[_v2score.COL_PAGES].find({"audit_id": audit_id}).sort(
        "architecture.depth", 1).to_list(limit)
    out = []
    for pk in pages:
        try:
            out.append(_v2score.page_score(pk))
        except Exception:  # noqa: BLE001 — skip malformed page docs, never 500 the tab
            continue
    return out



# ===================== Step 4A — SEO Strategy (Connected Intelligence) =====================
from .v2 import seo_strategy as _v2seo


class SeoStrategyCreate(_CSBase):
    name: str
    mode: str = "existing"                    # existing (Phase 1); other modes land in later phases
    scope: str = "Existing Website"
    website_id: _Opt[str] = None
    website_url: _Opt[str] = None
    business_context: _Dict[str, _Any] = {}


async def _owned_seo_strategy(sid, user):
    db = get_db()
    d = await db[_v2seo.COL].find_one({"id": sid})
    if not d:
        raise HTTPException(status_code=404, detail="Strategy not found.")
    if d["owner_id"] != user["id"] and user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="No access to this strategy.")
    d.pop("_id", None)
    return d


@router.get("/v2/seo-strategies")
async def seo_list_strategies(user=Depends(get_current_user)):
    db = get_db()
    docs = await db[_v2seo.COL].find({"owner_id": user["id"]}).sort("updated_at", -1).to_list(100)
    return [{"id": d["id"], "name": d["name"], "mode": d.get("mode"), "scope": d.get("scope"),
             "creation_source": d.get("creation_source"),
             "website_domain": d.get("website_domain"), "status": d.get("status", "draft"),
             "updated_at": d.get("updated_at"), "generated": bool(d.get("strategy"))} for d in docs]


@router.get("/v2/seo-strategy/sources")
async def seo_strategy_sources(website_id: str = None, url: str = None, user=Depends(get_current_user)):
    """Preview which persisted analyses are available for a website (no reruns)."""
    db = get_db()
    w, st = await _cs_resolve_website(db, user, website_id, url)
    if not w or not st.get("has_intelligence"):
        return {"found": bool(w), "domain": st.get("domain"), "state": st["state"],
                "has_intelligence": st.get("has_intelligence", False), "sources": None}
    sources = await _v2seo.resolve_sources(st["audit_id"], w["id"])
    return {"found": True, "website_id": w["id"], "domain": st["domain"], "url": st.get("url"),
            "state": st["state"], "has_intelligence": True,
            "sources": _v2seo.source_availability(sources, None)}


@router.post("/v2/seo-strategies")
async def seo_create_strategy(body: SeoStrategyCreate, user=Depends(get_current_user)):
    db = get_db()
    if body.mode not in ("existing", "new_website", "new_product"):
        raise HTTPException(status_code=400, detail="This strategy mode is not available yet.")
    website_id = website_domain = audit_id = None
    if body.mode == "existing":
        w, st = await _cs_resolve_website(db, user, body.website_id, body.website_url)
        if not w:
            raise HTTPException(status_code=404, detail="WEBSITE_NOT_FOUND")
        if not st["has_intelligence"]:
            raise HTTPException(status_code=409, detail="WEBSITE_ANALYSIS_REQUIRED")
        website_id, website_domain, audit_id = w["id"], st["domain"], st["audit_id"]
    elif body.mode == "new_product" and (body.website_id or body.website_url):
        # optional connect to an already-analyzed website (reuse persisted intelligence, no rerun)
        w, st = await _cs_resolve_website(db, user, body.website_id, body.website_url)
        if w and st.get("has_intelligence"):
            website_id, website_domain, audit_id = w["id"], st["domain"], st["audit_id"]
    scope = {"existing": "Existing Website", "new_website": "New / Upcoming Website",
             "new_product": "New Product / Service"}[body.mode]
    doc = {"id": new_id(), "owner_id": user["id"], "name": (body.name or "").strip() or "SEO Strategy",
           "mode": body.mode, "scope": scope, "website_id": website_id,
           "website_domain": website_domain, "audit_id": audit_id, "business_context": body.business_context,
           "status": "draft", "strategy": None, "context_hash": None,
           "seo_version": _v2seo.SEO_VERSION, "created_at": now_iso(), "updated_at": now_iso()}
    await db[_v2seo.COL].insert_one(doc)
    return {k: v for k, v in doc.items() if k != "_id"}


# ---- Step 4: One-Step SEO Strategy (URL -> bounded crawl -> scoring -> page intel -> strategy) ----
class SeoOneStepCreate(_CSBase):
    name: str = ""
    url: str


ONE_STEP_PAGE_LIMIT = 25
ONE_STEP_DEEP_CAP = 9


async def _resolve_or_create_website(db, user, url):
    """Reuse an owned website matching the URL's domain, else create a minimal one.
    Never triggers a crawl here (the one-step background job does that)."""
    from . import netsafe
    norm = url if url.startswith("http") else "https://" + url
    netsafe.assert_url_safe(norm)                      # SSRF-safe fail-fast
    w, _st = await _cs_resolve_website(db, user, None, url)
    if w:
        return w
    cfg = await get_platform_config()
    tier = user.get("access_tier", "free")
    max_sites = cfg["max_websites_full"] if (tier == "full" or user.get("role") == "admin") else cfg["max_websites_free"]
    existing = await db.osq_websites.count_documents({"owner_id": user["id"]})
    if existing >= max_sites:
        raise HTTPException(status_code=403, detail=f"Your plan allows {max_sites} website(s). Upgrade to add more.")
    domain = _cs_domain(norm)
    website = Website(owner_id=user["id"], url=norm,
                      business_name=(domain or "My website").split(".")[0].title(),
                      is_primary=(existing == 0))
    await db.osq_websites.insert_one(website.dict())
    crawl_limit = cfg["full_crawl_pages"] if tier == "full" else cfg["free_crawl_pages"]
    await db.osq_website_settings.insert_one(WebsiteSettings(
        website_id=website.id, owner_id=user["id"], crawl_page_limit=crawl_limit,
        recrawl_interval_days=cfg["recrawl_interval_days"], competitor_limit=cfg["competitor_limit"],
        competitor_crawl_pages=cfg["competitor_crawl_pages"]).dict())
    return website.dict()


async def _notify_seo_done(db, sid):
    """Deterministic completion notification for a SEO-strategy-collection doc. Idempotent per sid."""
    doc = await db[_v2seo.COL].find_one({"id": sid})
    if not doc or not doc.get("strategy"):
        return
    cs = doc.get("creation_source") or ""
    if doc.get("mode") == "single_page":
        title = "Single Page Strategy Ready"
    elif cs == "one_step":
        title = "One-Step SEO Strategy Ready"
    else:
        title = "SEO Strategy Ready"
    label = doc.get("website_domain") or doc.get("name") or "your page"
    await _notify(db, doc["owner_id"], ntype="ANALYSIS_COMPLETED", category="ANALYSIS",
                  title=title, message=f"Your SEO strategy for {label} is ready.",
                  action_label="View Strategy", action_url=f"/app/seo-strategy?open={sid}",
                  related_website_id=doc.get("website_id"), related_resource_type="seo_strategy",
                  related_resource_id=sid, dedup_key=f"seo_done:{sid}")


async def _run_one_step(sid):
    """ONE background job: bounded V2 crawl -> scoring -> tiered page intelligence -> strategy.
    Wires the one_step progress milestones 3/10/25/40/55/68/82/92/97/100."""
    db = get_db()
    from .v2 import page_intelligence as _pi, seo_strategy as _seo
    from .v2 import scoring_v21 as _score21
    from .v2.pipeline import run_v2_audit

    async def prog(pct, msg):
        await db[_v2seo.COL].update_one({"id": sid},
            {"$set": {"progress_percent": pct, "progress_message": msg, "updated_at": now_iso()}})

    try:
        doc = await db[_v2seo.COL].find_one({"id": sid})
        website_id, owner_id = doc["website_id"], doc["owner_id"]

        seq = await db.osq_audits.count_documents({"website_id": website_id}) + 1
        audit_id = new_id()
        await db.osq_audits.insert_one({
            "id": audit_id, "website_id": website_id, "owner_id": owner_id, "sequence": seq,
            "status": "QUEUED", "immutable": True, "creation_source": "one_step",
            "audit_engine_version": AUDIT_ENGINE_VERSION, "crawler_version": CRAWLER_VERSION,
            "extractor_version": EXTRACTOR_VERSION, "page_limit": ONE_STEP_PAGE_LIMIT,
            "created_at": now_iso(), "started_wall": now_iso()})
        await db[_v2seo.COL].update_one({"id": sid}, {"$set": {"audit_id": audit_id, "updated_at": now_iso()}})

        job = {"id": new_id(), "website_id": website_id, "owner_id": owner_id, "audit_id": audit_id,
               "type": "crawl", "engine_version": AUDIT_ENGINE_VERSION, "page_limit": ONE_STEP_PAGE_LIMIT}

        async def _noop_phase(_phase):
            return None

        async def _crawl_progress(crawled, discovered):
            # keep the bar alive during the crawl (10 -> 24)
            pct = min(24, 10 + int(14 * crawled / ONE_STEP_PAGE_LIMIT))
            await prog(pct, "Crawling website")

        await prog(10, "Crawling website")
        await run_v2_audit(job, _noop_phase, _crawl_progress)

        await prog(25, "Understanding website")
        await _score21.run_scoring(audit_id)
        await prog(40, "Analyzing search readiness")

        await prog(55, "Evaluating content")
        try:
            await _pi.run(audit_id, website_id, owner_id, deep_cap=ONE_STEP_DEEP_CAP, batch=3)
        except Exception as pe:  # noqa: BLE001 - best-effort deep intel; strategy still uses deterministic scores
            logging.getLogger("osq.v2.seo").warning("one-step page intel skipped: %s", pe)
        await prog(68, "Evaluating AEO & GEO")

        await prog(82, "Building strategy")
        fresh = await db[_v2seo.COL].find_one({"id": sid})
        await _seo.generate(fresh, force=True)   # sets status=generated + progress 100
        await prog(100, "Strategy complete")
        await _notify_seo_done(db, sid)
    except Exception as e:  # noqa: BLE001
        logging.getLogger("osq.v2.seo").error("one-step strategy failed: %s", e)
        await db[_v2seo.COL].update_one({"id": sid},
            {"$set": {"status": "FAILED", "error": str(e)[:300], "updated_at": now_iso()}})


@router.post("/v2/seo-strategies/one-step")
async def seo_one_step(body: SeoOneStepCreate, user=Depends(get_current_user)):
    db = get_db()
    cfg = await get_platform_config()
    if cfg.get("maintenance_mode"):
        raise HTTPException(status_code=503, detail="OmniSearchIQ is in maintenance mode. Please try again shortly.")
    url = (body.url or "").strip()
    if not url:
        raise HTTPException(status_code=400, detail="Please enter a website URL.")
    try:
        website = await _resolve_or_create_website(db, user, url)
    except HTTPException:
        raise
    except Exception:  # noqa: BLE001
        raise HTTPException(status_code=400, detail="This website URL could not be reached safely. Please check it and try again.")
    domain = _cs_domain(website["url"])
    doc = {"id": new_id(), "owner_id": user["id"],
           "name": (body.name or "").strip() or f"{domain} SEO Strategy",
           "mode": "existing", "creation_source": "one_step", "scope": "Existing Website",
           "website_id": website["id"], "website_domain": domain, "audit_id": None,
           "business_context": {}, "status": "GENERATING", "strategy": None, "context_hash": None,
           "seo_version": _v2seo.SEO_VERSION, "progress_percent": 3,
           "progress_message": "Preparing your strategy",
           "created_at": now_iso(), "updated_at": now_iso()}
    await db[_v2seo.COL].insert_one(doc)
    asyncio.create_task(_run_one_step(doc["id"]))
    return {"id": doc["id"], "status": "GENERATING", "creation_source": "one_step",
            "website_domain": domain, "message": "Analyzing your website and building your SEO strategy."}


# ---- Step 5: Single Page SEO Strategy ----
from .v2 import single_page as _v2sp


class SinglePageCreate(_CSBase):
    name: str = ""
    single_page_mode: str = "existing"          # existing | planned
    url: _Opt[str] = None
    business_context: _Dict[str, _Any] = {}


async def _run_single_page(sid):
    db = get_db()

    async def _bg():
        try:
            fresh = await db[_v2seo.COL].find_one({"id": sid})
            await _v2sp.generate(fresh, force=True)
            await _notify_seo_done(db, sid)
        except Exception as e:  # noqa: BLE001
            logging.getLogger("osq.v2.seo").error("single-page strategy failed: %s", e)
            await db[_v2seo.COL].update_one({"id": sid},
                {"$set": {"status": "FAILED", "error": str(e)[:300], "updated_at": now_iso()}})

    asyncio.create_task(_bg())


@router.post("/v2/seo-strategies/single-page")
async def seo_single_page(body: SinglePageCreate, user=Depends(get_current_user)):
    db = get_db()
    cfg = await get_platform_config()
    if cfg.get("maintenance_mode"):
        raise HTTPException(status_code=503, detail="OmniSearchIQ is in maintenance mode. Please try again shortly.")
    mode = body.single_page_mode if body.single_page_mode in ("existing", "planned") else "existing"
    page_url = (body.url or "").strip()
    website_domain = None
    if mode == "existing":
        if not page_url:
            raise HTTPException(status_code=400, detail="Please enter the page URL.")
        try:
            norm = page_url if page_url.startswith("http") else "https://" + page_url
            from . import netsafe as _ns
            _ns.assert_url_safe(norm)
        except HTTPException:
            raise
        except Exception:  # noqa: BLE001
            raise HTTPException(status_code=400, detail="This page URL could not be reached safely. Please check it and try again.")
        website_domain = _cs_domain(page_url)
    default_name = (website_domain and f"{website_domain} page strategy") or \
        (body.business_context or {}).get("page_name") or "Single Page Strategy"
    doc = {"id": new_id(), "owner_id": user["id"], "name": (body.name or "").strip() or default_name,
           "mode": "single_page", "single_page_mode": mode, "creation_source": "single_page",
           "scope": "Single Page", "page_url": page_url or None, "website_domain": website_domain,
           "website_id": None, "audit_id": None, "business_context": body.business_context,
           "status": "GENERATING", "strategy": None, "context_hash": None,
           "seo_version": _v2sp.SP_VERSION, "progress_percent": 3,
           "progress_message": "Preparing page strategy",
           "created_at": now_iso(), "updated_at": now_iso()}
    await db[_v2seo.COL].insert_one(doc)
    await _run_single_page(doc["id"])
    return {"id": doc["id"], "status": "GENERATING", "creation_source": "single_page",
            "single_page_mode": mode, "message": "Building your single page strategy."}


async def _run_seo_generation(sid, force):
    db = get_db()
    await db[_v2seo.COL].update_one({"id": sid}, {"$set": {"status": "GENERATING", "error": None,
        "progress_percent": 3, "progress_message": "Preparing your strategy", "updated_at": now_iso()}})

    async def _bg():
        try:
            fresh = await db[_v2seo.COL].find_one({"id": sid})
            await _v2seo.generate(fresh, force=force)
            await _notify_seo_done(db, sid)
        except Exception as e:  # noqa: BLE001
            logging.getLogger("osq.v2.seo").error("seo strategy generation failed: %s", e)
            await db[_v2seo.COL].update_one({"id": sid},
                {"$set": {"status": "FAILED", "error": str(e)[:300], "updated_at": now_iso()}})

    asyncio.create_task(_bg())


@router.post("/v2/seo-strategies/{sid}/generate")
async def seo_generate_strategy(sid: str, force: bool = False, user=Depends(get_current_user)):
    await _owned_seo_strategy(sid, user)
    await _run_seo_generation(sid, force)
    return {"id": sid, "status": "GENERATING", "message": "Building your SEO strategy in the background."}


@router.get("/v2/seo-strategies/{sid}/status")
async def seo_strategy_status(sid: str, user=Depends(get_current_user)):
    d = await _owned_seo_strategy(sid, user)
    return {"id": sid, "status": d.get("status", "draft"), "generated": bool(d.get("strategy")),
            "progress_percent": d.get("progress_percent", 0),
            "progress_message": d.get("progress_message"), "error": d.get("error")}


@router.get("/v2/seo-strategies/{sid}")
async def seo_get_strategy(sid: str, user=Depends(get_current_user)):
    d = await _owned_seo_strategy(sid, user)
    out = _clean(d)
    if user.get("role") != "admin":
        out.pop("_ai_meta", None)
    return out


@router.delete("/v2/seo-strategies/{sid}")
async def seo_delete_strategy(sid: str, user=Depends(get_current_user)):
    db = get_db()
    await _owned_seo_strategy(sid, user)
    await db[_v2seo.COL].delete_one({"id": sid})
    return {"status": "deleted", "id": sid}


@router.get("/v2/seo-strategies/{sid}/export.{fmt}")
async def seo_export_strategy(sid: str, fmt: str, user=Depends(get_current_user)):
    from fastapi.responses import Response
    from .v2 import seo_strategy_export as _exp
    d = await _owned_seo_strategy(sid, user)
    if not d.get("strategy"):
        raise HTTPException(status_code=409, detail="Generate the strategy first.")
    safe = "".join(ch if ch.isalnum() or ch in "-_" else "-" for ch in (d.get("name") or "seo-strategy"))[:60]
    if fmt == "pdf":
        return Response(content=_exp.build_pdf(d), media_type="application/pdf",
                        headers={"Content-Disposition": f'attachment; filename="{safe}.pdf"'})
    if fmt == "csv":
        return Response(content=_exp.build_csv(d), media_type="text/csv",
                        headers={"Content-Disposition": f'attachment; filename="{safe}.csv"'})
    if fmt == "xlsx":
        return Response(content=_exp.build_xlsx(d),
                        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        headers={"Content-Disposition": f'attachment; filename="{safe}.xlsx"'})
    raise HTTPException(status_code=400, detail="Unsupported export format.")


# ---- Phase 1.2: Per-Page Deep Search Intelligence ----
from .v2 import page_intelligence as _v2pi


@router.post("/v2/seo-strategies/{sid}/page-intel/run")
async def seo_run_page_intel(sid: str, force: bool = False, user=Depends(get_current_user)):
    d = await _owned_seo_strategy(sid, user)
    db = get_db()
    await db[_v2seo.COL].update_one({"id": sid}, {"$set": {"page_intel_status": "RUNNING", "updated_at": now_iso()}})

    async def _bg():
        try:
            stats = await _v2pi.run(d["audit_id"], d["website_id"], user["id"], force=force)
            await db[_v2seo.COL].update_one({"id": sid},
                {"$set": {"page_intel_status": "DONE", "page_intel_stats": stats, "updated_at": now_iso()}})
        except Exception as e:  # noqa: BLE001
            logging.getLogger("osq.v2.pageintel").error("page intel failed: %s", e)
            await db[_v2seo.COL].update_one({"id": sid},
                {"$set": {"page_intel_status": "FAILED", "error": str(e)[:300], "updated_at": now_iso()}})

    asyncio.create_task(_bg())
    return {"id": sid, "status": "RUNNING", "message": "Analyzing your pages in the background."}


@router.get("/v2/page-intel")
async def seo_page_intel_list(audit_id: str, user=Depends(get_current_user)):
    from .v2.seo_strategy import _scrub
    db = get_db()
    docs = await db[_v2pi.COL].find({"audit_id": audit_id, "owner_id": user["id"]}).to_list(1000)
    out = []
    for d in docs:
        d.pop("_id", None)
        d.pop("source_hash", None)
        out.append(_scrub(d))
    return {"audit_id": audit_id, "pages": out, "summary": await _v2pi.aggregate(audit_id)}


# ===================== Progress & Reports (persisted read layers, 0 AI, 0 recrawl) =====================
_PROGRESS_CATEGORIES = list(_v2score.CATEGORY_WEIGHTS.keys())


def _delta_status(change):
    if change is None:
        return "no_change"
    if change > 0:
        return "improved"
    if change < 0:
        return "declined"
    return "no_change"


async def _v2_scored_audits(db, website_id):
    """Return persisted V2 audits (oldest->newest) that have computed scores. 0 AI."""
    audits = await db.osq_audits.find({"website_id": website_id}).sort("created_at", 1).to_list(200)
    out = []
    for a in audits:
        site = await db[_v2score.COL_SITE].find_one({"audit_id": a["id"]})
        scores = (site or {}).get("scores")
        if scores and scores.get("search_presence_score") is not None:
            out.append((a, scores))
    return out


@router.get("/progress")
async def get_progress(website_id: str, user=Depends(get_current_user)):
    """Search-presence progress from persisted audit scores. Never fabricates history."""
    db = get_db()
    w = await _owned_website(website_id, user)
    scored = await _v2_scored_audits(db, website_id)

    history = [{
        "audit_id": a["id"], "date": a.get("created_at"),
        "score": s.get("search_presence_score"), "status": s.get("score_status"),
        "score_label": s.get("score_label"), "coverage": s.get("analysis_coverage"),
        "confidence": s.get("confidence"),
    } for a, s in scored]

    if not scored:
        return {"website_id": website_id, "website_domain": _cs_domain(w.get("url", "")),
                "comparable": False, "has_data": False, "history": [],
                "categories": [], "priorities": [], "what_changed": None,
                "message": "Run a Website Audit to start tracking your search presence."}

    cur_audit, cur = scored[-1]
    prev_audit, prev = (scored[-2] if len(scored) >= 2 else (None, None))
    # only compare snapshots with the same scoring version
    comparable = bool(prev) and prev.get("scoring_version") == cur.get("scoring_version")
    comparison_note = None
    if prev and not comparable:
        comparison_note = ("Scoring methodology changed between these audits; "
                           "numeric change is hidden until two comparable audits exist.")

    cur_cats = {c["category"]: c for c in cur.get("categories", [])}
    prev_cats = {c["category"]: c for c in (prev or {}).get("categories", [])}
    categories = []
    for cat in _PROGRESS_CATEGORIES:
        cc = cur_cats.get(cat, {})
        pc = prev_cats.get(cat) if comparable else None
        cur_v = cc.get("score")
        prev_v = pc.get("score") if pc else None
        change = (cur_v - prev_v) if (comparable and cur_v is not None and prev_v is not None) else None
        categories.append({
            "category": cat, "current": cur_v, "previous": prev_v, "change": change,
            "status": cc.get("score_status"), "trend": _delta_status(change),
            "coverage": cc.get("analysis_coverage"),
        })

    sp_change = (cur["search_presence_score"] - prev["search_presence_score"]) if comparable else None
    what_changed = None
    if comparable:
        improved = [c for c in categories if c["trend"] == "improved"]
        declined = [c for c in categories if c["trend"] == "declined"]
        what_changed = {
            "improved": [{"category": c["category"], "change": c["change"]} for c in improved],
            "declined": [{"category": c["category"], "change": c["change"]} for c in declined],
            "since": prev_audit.get("created_at"),
        }

    return {
        "website_id": website_id, "website_domain": _cs_domain(w.get("url", "")),
        "has_data": True, "comparable": comparable, "comparison_note": comparison_note,
        "summary": {
            "current": cur["search_presence_score"], "previous": (prev or {}).get("search_presence_score") if comparable else None,
            "change": sp_change, "score_status": cur.get("score_status"), "score_label": cur.get("score_label"),
            "analysis_coverage": cur.get("analysis_coverage"), "confidence": cur.get("confidence"),
            "last_analyzed": cur_audit.get("created_at"),
            "pages_analyzed": cur.get("pages_ai_analyzed") or cur.get("meaningful_pages") or cur.get("total_pages"),
            "snapshots": len(scored),
        },
        "history": history,
        "categories": categories,
        "priorities": (cur.get("priorities") or [])[:5],
        "what_changed": what_changed,
    }


@router.get("/reports")
async def list_reports(website_id: str = None, user=Depends(get_current_user)):
    """Unified owner-scoped index of persisted analyses. Read-only. 0 AI."""
    db = get_db()
    oid = user["id"]
    domain_filter = None
    if website_id:
        w = await _owned_website(website_id, user)
        domain_filter = _cs_domain(w.get("url", ""))
    reports = []

    # Website audits (V2, scored) -> View routes to /app/audit
    aq = {"owner_id": oid}
    if website_id:
        aq["website_id"] = website_id
    audits = await db.osq_audits.find(aq).sort("created_at", -1).to_list(200)
    for a in audits:
        site = await db[_v2score.COL_SITE].find_one({"audit_id": a["id"]})
        scores = (site or {}).get("scores") or {}
        wdoc = await db.osq_websites.find_one({"id": a.get("website_id")})
        reports.append({
            "id": a["id"], "type": "Website Audit", "type_key": "audit",
            "name": f"Website Audit #{a.get('sequence', '')}".strip(),
            "website_domain": _cs_domain((wdoc or {}).get("url", "")) if wdoc else None,
            "created_at": a.get("created_at"),
            "status": "Ready" if scores.get("search_presence_score") is not None else (a.get("status") or "Processing"),
            "score": scores.get("search_presence_score"), "score_status": scores.get("score_status"),
            "view_url": "/app/audit", "exports": [],
        })

    # SEO strategies (incl one-step + single-page) -> View routes to /app/seo-strategy?open=
    seo = await db[_v2seo.COL].find({"owner_id": oid}).sort("updated_at", -1).to_list(200)
    for d in seo:
        if domain_filter and d.get("website_domain") != domain_filter:
            continue
        strat = d.get("strategy") or {}
        ov = strat.get("overall") or {}
        cs = d.get("creation_source") or ""
        if d.get("mode") == "single_page":
            tname, tkey = "Single Page Strategy", "single_page"
        elif cs == "one_step":
            tname, tkey = "One-Step SEO Strategy", "one_step"
        elif d.get("mode") == "new_website":
            tname, tkey = "Pre-Launch Website Strategy", "seo"
        elif d.get("mode") == "new_product":
            tname, tkey = "Product / Service SEO Strategy", "seo"
        else:
            tname, tkey = "SEO Strategy", "seo"
        reports.append({
            "id": d["id"], "type": tname, "type_key": tkey, "name": d.get("name"),
            "website_domain": d.get("website_domain"), "created_at": d.get("created_at") or d.get("updated_at"),
            "status": "Ready" if d.get("strategy") else (d.get("status") or "Draft"),
            "score": ov.get("search_presence_score") or ov.get("page_score"),
            "score_status": ov.get("score_status"),
            "view_url": f"/app/seo-strategy?open={d['id']}",
            "exports": (["pdf", "csv", "xlsx"] if d.get("strategy") else []),
        })

    # Content strategies -> View routes to /app/content-strategy
    cst = await db[_v2cs.COL_STRAT].find({"owner_id": oid}).sort("updated_at", -1).to_list(200)
    for d in cst:
        if domain_filter and d.get("website_domain") != domain_filter:
            continue
        reports.append({
            "id": d["id"], "type": "Content Strategy", "type_key": "content", "name": d.get("name"),
            "website_domain": d.get("website_domain"), "created_at": d.get("created_at") or d.get("updated_at"),
            "status": "Ready" if d.get("strategy") else (d.get("status") or "Draft"),
            "score": None, "score_status": None,
            "view_url": "/app/content-strategy", "exports": [],
        })

    # Competitor research -> View routes to /app/competitors; PDF export when profiles ready
    comp = await db[_v2comp.COL_RESEARCH].find({"owner_id": oid}).sort("updated_at", -1).to_list(200)
    for d in comp:
        if domain_filter and d.get("website_domain") != domain_filter:
            continue
        ready = bool(d.get("competitor_profiles"))
        reports.append({
            "id": d["id"], "type": "Competitor Research", "type_key": "competitor",
            "name": d.get("name") or f"Competitor Research — {d.get('website_domain') or ''}".strip(" —"),
            "website_domain": d.get("website_domain"), "created_at": d.get("created_at") or d.get("updated_at"),
            "status": "Ready" if ready else (d.get("status") or "Processing"),
            "score": None, "score_status": None,
            "view_url": "/app/competitors", "exports": (["pdf"] if ready else []),
        })

    reports.sort(key=lambda r: r.get("created_at") or "", reverse=True)
    counts = {}
    for r in reports:
        counts[r["type"]] = counts.get(r["type"], 0) + 1
    return {"total": len(reports), "counts": counts, "reports": reports}


@router.post("/websites/{website_id}/set-primary")
async def set_primary_website(website_id: str, user=Depends(get_current_user)):
    """Mark one owned website as primary (unsets the others). Owner-scoped, non-destructive."""
    db = get_db()
    await _owned_website(website_id, user)
    await db.osq_websites.update_many({"owner_id": user["id"]}, {"$set": {"is_primary": False}})
    await db.osq_websites.update_one({"id": website_id}, {"$set": {"is_primary": True, "updated_at": now_iso()}})
    return {"id": website_id, "is_primary": True}


# ===================== Website Audit V2.1 — Foundation (checkpoint registry + deterministic validators) =====================
from .v2 import foundation as _v2fnd


async def _owned_audit_or_403(db, audit_id, user):
    a = await db.osq_audits.find_one({"id": audit_id})
    if not a:
        raise HTTPException(status_code=404, detail="Audit not found.")
    if a.get("owner_id") != user["id"] and user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Not authorized for this audit.")
    return a


@router.post("/v2/audits/{audit_id}/foundation")
async def run_foundation_checks(audit_id: str, user=Depends(get_current_user)):
    """Run deterministic Foundation validators over STORED audit data. No recrawl, no AI."""
    db = get_db()
    await _owned_audit_or_403(db, audit_id, user)
    pages = await db.osq_v2_pages.find({"audit_id": audit_id}).to_list(500)
    site = await db[_v2score.COL_SITE].find_one({"audit_id": audit_id})
    findings = _v2fnd.run_deterministic(pages, site)
    findings += _v2fnd.run_file_validators()  # stored run: file validators = ANALYSIS_PENDING
    doc = {"audit_id": audit_id, "owner_id": (await db.osq_audits.find_one({"id": audit_id})).get("owner_id"),
           "foundation_version": _v2fnd.FOUNDATION_VERSION, "findings": findings,
           "counts": _foundation_counts(findings), "updated_at": now_iso()}
    await db[_v2fnd.COL_FINDINGS].update_one({"audit_id": audit_id}, {"$set": doc}, upsert=True)
    return {"audit_id": audit_id, "foundation_version": _v2fnd.FOUNDATION_VERSION,
            "counts": doc["counts"], "findings": findings}


def _foundation_counts(findings):
    c = {"total": len(findings), "issue": 0, "needs_attention": 0, "opportunity": 0, "passed": 0, "other": 0}
    for f in findings:
        s = f["status"]
        c["issue"] += s == _v2fnd.FAIL
        c["needs_attention"] += s == _v2fnd.WARNING
        c["opportunity"] += s == _v2fnd.OPPORTUNITY
        c["passed"] += s == _v2fnd.PASS
        c["other"] += s in (_v2fnd.NOT_APPLICABLE, _v2fnd.EXTERNAL_DATA_REQUIRED, _v2fnd.LIMITED_CONTEXT, _v2fnd.ANALYSIS_PENDING)
    return c


@router.get("/v2/audits/{audit_id}/foundation")
async def get_foundation_checks(audit_id: str, user=Depends(get_current_user)):
    db = get_db()
    await _owned_audit_or_403(db, audit_id, user)
    doc = await db[_v2fnd.COL_FINDINGS].find_one({"audit_id": audit_id})
    if not doc:
        return {"audit_id": audit_id, "findings": [], "counts": _foundation_counts([]), "status": "not_run"}
    return {"audit_id": audit_id, "foundation_version": doc.get("foundation_version"),
            "counts": doc.get("counts"), "findings": doc.get("findings", [])}


@router.get("/v2/foundation/registry")
async def get_foundation_registry(user=Depends(get_current_user)):
    """Canonical checkpoint registry (stable IDs). Admin-facing definition source."""
    return {"foundation_version": _v2fnd.FOUNDATION_VERSION, "count": len(_v2fnd.REGISTRY),
            "checkpoints": [{"checkpoint_id": k, **v} for k, v in _v2fnd.REGISTRY.items()]}


# ===================== Website Audit V2.1 — Phase 2A checkpoint runner (stored data) =====================
from .v2 import checkpoints_runner as _v2ck
from .v2.checkpoints_registry import extended_registry as _v2ck_registry


@router.get("/v2/checkpoints/registry")
async def get_checkpoints_registry(user=Depends(get_current_user)):
    """Extended checkpoint registry (Phase 2A definitions). Admin/definition source."""
    reg = _v2ck_registry()
    return {"registry_version": _v2ck.REGISTRY_VERSION, "count": len(reg),
            "checkpoints": [{"checkpoint_id": k, **v} for k, v in reg.items()]}


@router.post("/v2/audits/{audit_id}/checkpoints")
async def run_checkpoints_eval(audit_id: str, use_ai: bool = False, sample: int = 12,
                               user=Depends(get_current_user)):
    """Evaluate the extended checkpoint registry over STORED audit data. No recrawl, no scoring.

    Deterministic + aggregate lanes are always zero-AI. Contextual reuse of stored intelligence is
    zero-AI. `use_ai=true` runs a BOUNDED gateway batch (<=2 calls) for expert checkpoints only.
    """
    db = get_db()
    a = await _owned_audit_or_403(db, audit_id, user)
    pages = await db.osq_v2_pages.find({"audit_id": audit_id}).to_list(500)
    site = await db[_v2score.COL_SITE].find_one({"audit_id": audit_id})
    if not pages:
        raise HTTPException(status_code=409, detail="No stored pages for this audit. Run a crawl first.")
    sample = max(4, min(int(sample or 12), 20))
    results, meta = await _v2ck.run_checkpoints(pages, site, use_ai=bool(use_ai), sample_limit=sample)
    doc = {"audit_id": audit_id, "owner_id": a.get("owner_id"),
           "runner_version": _v2ck.RUNNER_VERSION, "registry_version": _v2ck.REGISTRY_VERSION,
           "results": results, "meta": meta, "updated_at": now_iso()}
    await db[_v2ck.COL_CHECKPOINTS].update_one({"audit_id": audit_id}, {"$set": doc}, upsert=True)
    is_admin = user.get("role") == "admin"
    out_results, out_meta = (results, meta) if is_admin else _v2ck.strip_admin(results, meta)
    return {"audit_id": audit_id, "runner_version": _v2ck.RUNNER_VERSION,
            "registry_version": _v2ck.REGISTRY_VERSION, "meta": out_meta, "results": out_results}


@router.get("/v2/audits/{audit_id}/checkpoints")
async def get_checkpoints_eval(audit_id: str, category: str = None, user=Depends(get_current_user)):
    db = get_db()
    await _owned_audit_or_403(db, audit_id, user)
    doc = await db[_v2ck.COL_CHECKPOINTS].find_one({"audit_id": audit_id})
    if not doc:
        return {"audit_id": audit_id, "results": [], "meta": None, "status": "not_run"}
    results, meta = doc.get("results", []), doc.get("meta")
    is_admin = user.get("role") == "admin"
    if not is_admin:
        results, meta = _v2ck.strip_admin(results, meta or {})
    if category:
        results = [r for r in results if r.get("category") == category]
    return {"audit_id": audit_id, "runner_version": doc.get("runner_version"),
            "registry_version": doc.get("registry_version"), "meta": meta, "results": results}
