"""Pydantic models / collection schemas for OmniSearchIQ.

Convention (portable): string uuid `id` (never rely on Mongo _id) and ISO-8601
string timestamps. Collections are prefixed `osq_` to avoid clashes with the
existing marketing collections (leads, chat_messages, aeo_submissions).

Phase 1 actively uses: User, Website, WebsiteSettings, PlatformConfig.
The remaining models define the schema for later phases (no data generated yet).
"""
import uuid
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, EmailStr


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_id() -> str:
    return str(uuid.uuid4())


# ---------- Auth / Users (single shared user system) ----------
class SignupRequest(BaseModel):
    name: str
    email: EmailStr
    password: str


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str
    password: str


class PublicUser(BaseModel):
    id: str
    name: str
    email: EmailStr
    role: str = "user"            # user | admin
    access_tier: str = "free"     # free | full
    created_at: str
    company: str = ""
    job_role: str = ""


class AuthResponse(BaseModel):
    token: str
    user: PublicUser


# ---------- Onboarding / Websites ----------
class WebsiteCreate(BaseModel):
    url: str
    business_name: str
    industry: Optional[str] = ""
    business_type: Optional[str] = ""
    country: Optional[str] = ""
    language: Optional[str] = "en"
    main_product_service: Optional[str] = ""
    target_audience: Optional[str] = ""
    primary_goal: Optional[str] = ""
    target_topics: List[str] = []
    competitors: List[str] = []


class Website(BaseModel):
    id: str = Field(default_factory=new_id)
    owner_id: str
    url: str
    business_name: str
    industry: Optional[str] = ""
    business_type: Optional[str] = ""
    country: Optional[str] = ""
    language: Optional[str] = "en"
    main_product_service: Optional[str] = ""
    target_audience: Optional[str] = ""
    primary_goal: Optional[str] = ""
    is_primary: bool = True
    onboarding_complete: bool = True
    created_at: str = Field(default_factory=now_iso)
    updated_at: str = Field(default_factory=now_iso)


class WebsiteSettings(BaseModel):
    id: str = Field(default_factory=new_id)
    website_id: str
    owner_id: str
    crawl_page_limit: int = 25
    recrawl_interval_days: int = 7
    competitor_limit: int = 3
    competitor_crawl_pages: int = 50
    target_topics: List[str] = []
    competitors: List[str] = []
    created_at: str = Field(default_factory=now_iso)
    updated_at: str = Field(default_factory=now_iso)


class WebsiteUpdate(BaseModel):
    business_name: Optional[str] = None
    industry: Optional[str] = None
    business_type: Optional[str] = None
    country: Optional[str] = None
    language: Optional[str] = None
    main_product_service: Optional[str] = None
    target_audience: Optional[str] = None
    primary_goal: Optional[str] = None
    target_topics: Optional[List[str]] = None
    competitors: Optional[List[str]] = None


# ---------- Admin ----------
class PlatformConfigUpdate(BaseModel):
    free_crawl_pages: Optional[int] = None
    full_crawl_pages: Optional[int] = None
    discovery_safety_limit: Optional[int] = None
    technical_crawl_max: Optional[int] = None
    crawl_max_depth: Optional[int] = None
    enforce_tier_entitlement: Optional[bool] = None
    recrawl_interval_days: Optional[int] = None
    competitor_limit: Optional[int] = None
    competitor_crawl_pages: Optional[int] = None
    max_websites_free: Optional[int] = None
    max_websites_full: Optional[int] = None
    maintenance_mode: Optional[bool] = None
    features: Optional[Dict[str, bool]] = None


class UserAdminUpdate(BaseModel):
    role: Optional[str] = None          # user | admin
    access_tier: Optional[str] = None   # free | full


# ---------- Future-phase schema stubs (defined now, unused in Phase 1) ----------
# These document the intended shape of each collection. No data is generated
# until the relevant phase (crawler, rules, scoring, strategy, competitors).
class Audit(BaseModel):
    id: str = Field(default_factory=new_id)
    website_id: str
    owner_id: str
    sequence: int = 1
    status: str = "pending"  # pending|running|complete|failed
    pages_crawled: int = 0
    created_at: str = Field(default_factory=now_iso)
    immutable: bool = True


class AuditPage(BaseModel):
    id: str = Field(default_factory=new_id)
    audit_id: str
    website_id: str
    url: str
    status_code: Optional[int] = None
    depth: int = 0


class PageSnapshot(BaseModel):
    id: str = Field(default_factory=new_id)
    page_id: str
    audit_id: str
    html_ref: Optional[str] = None
    captured_at: str = Field(default_factory=now_iso)


class AuditJob(BaseModel):
    id: str = Field(default_factory=new_id)
    website_id: str
    owner_id: str
    type: str = "crawl"  # crawl|recrawl|competitor
    status: str = "queued"  # queued|running|done|failed
    progress: int = 0
    error: Optional[str] = None
    created_at: str = Field(default_factory=now_iso)


class IssueDefinition(BaseModel):
    id: str = Field(default_factory=new_id)
    rule_id: str
    version: str = "1.0"
    category: str = ""
    severity: str = "medium"
    weight: int = 1


class IssueOccurrence(BaseModel):
    id: str = Field(default_factory=new_id)
    audit_id: str
    rule_id: str
    website_id: str
    status: str = "new"  # new|open|in_progress|fixed|recurring|ignored


class Score(BaseModel):
    id: str = Field(default_factory=new_id)
    audit_id: str
    website_id: str
    category: str = "search_presence"
    value: int = 0


class Topic(BaseModel):
    id: str = Field(default_factory=new_id)
    website_id: str
    name: str = ""


class TopicCluster(BaseModel):
    id: str = Field(default_factory=new_id)
    website_id: str
    name: str = ""
    topic_ids: List[str] = []


class Entity(BaseModel):
    id: str = Field(default_factory=new_id)
    website_id: str
    type: str = "Concept"
    name: str = ""


class InternalLink(BaseModel):
    id: str = Field(default_factory=new_id)
    audit_id: str
    from_url: str = ""
    to_url: str = ""


class TargetTopic(BaseModel):
    id: str = Field(default_factory=new_id)
    website_id: str
    topic: str = ""
    source: str = "user"  # user|detected


class Strategy(BaseModel):
    id: str = Field(default_factory=new_id)
    website_id: str
    audit_id: str
    created_at: str = Field(default_factory=now_iso)


class StrategyTask(BaseModel):
    id: str = Field(default_factory=new_id)
    strategy_id: str
    title: str = ""
    status: str = "todo"


class Competitor(BaseModel):
    id: str = Field(default_factory=new_id)
    website_id: str
    domain: str = ""


class CompetitorSnapshot(BaseModel):
    id: str = Field(default_factory=new_id)
    competitor_id: str
    captured_at: str = Field(default_factory=now_iso)


class Report(BaseModel):
    id: str = Field(default_factory=new_id)
    website_id: str
    audit_id: str
    format: str = "pdf"  # pdf|csv|xlsx
    file_ref: Optional[str] = None
    created_at: str = Field(default_factory=now_iso)
