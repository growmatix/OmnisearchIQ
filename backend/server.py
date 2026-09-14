from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import re
import json
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional
import uuid
from datetime import datetime, timezone

try:
    from emergentintegrations.llm.chat import LlmChat, UserMessage  # dev-only (Emergent); optional in prod
except ImportError:  # production (Railway) uses the Together AI gateway in omnisearchiq/v2/ai.py
    LlmChat = None
    UserMessage = None

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

EMERGENT_LLM_KEY = os.environ.get('EMERGENT_LLM_KEY', '')

app = FastAPI()
api_router = APIRouter(prefix="/api")


@api_router.get("/health")
async def health_check():
    """Lightweight liveness probe for production hosts (Railway/Render)."""
    return {"status": "ok", "service": "growmatix-api"}

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def now_iso():
    return datetime.now(timezone.utc).isoformat()


# ---------------- Models ----------------
class Lead(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    email: str
    company: Optional[str] = ""
    service: Optional[str] = ""
    message: Optional[str] = ""
    created_at: str = Field(default_factory=now_iso)


class LeadCreate(BaseModel):
    name: str
    email: str
    company: Optional[str] = ""
    service: Optional[str] = ""
    message: Optional[str] = ""


class ChatRequest(BaseModel):
    session_id: str
    message: str


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    created_at: str


class AEOGradeRequest(BaseModel):
    brand: str
    website: Optional[str] = ""
    industry: Optional[str] = ""
    email: Optional[str] = ""


class ScoreItem(BaseModel):
    label: str
    score: int


class AEOGradeResult(BaseModel):
    id: str
    brand: str
    overall_score: int
    grade: str
    summary: str
    breakdown: List[ScoreItem]
    recommendations: List[str]
    created_at: str


MATIX_SYSTEM_PROMPT = (
    "You are Matix, the friendly AI assistant for Growmatix — an AI-powered B2B digital "
    "marketing agency based in New Delhi, India. Growmatix services: SEO, AEO/GEO (getting "
    "brands cited by ChatGPT, Perplexity, Gemini & Google AI Overviews), OTT/Connected-TV ads, "
    "Meta (Facebook/Instagram) ads, PPC, content & video, and AI Workflows/automation (an "
    "all-in-one CRM that captures, nurtures and closes leads). Be warm, concise (max ~90 words), "
    "and helpful. Naturally encourage booking a free AI growth audit. Contact: info@growmatix.in, "
    "+91-8448439198. Do not use markdown headings. Never invent pricing you don't know — instead "
    "offer to connect them with the team."
)


# ---------------- Routes ----------------
@api_router.get("/")
async def root():
    return {"message": "Growmatix API running"}


@api_router.post("/leads", response_model=Lead)
async def create_lead(payload: LeadCreate):
    if not payload.name.strip() or not payload.email.strip():
        raise HTTPException(status_code=400, detail="Name and email are required.")
    lead = Lead(**payload.dict())
    await db.leads.insert_one(lead.dict())
    logger.info(f"New lead captured: {lead.email}")
    return lead


@api_router.get("/leads", response_model=List[Lead])
async def list_leads():
    docs = await db.leads.find().sort("created_at", -1).to_list(500)
    return [Lead(**{k: v for k, v in d.items() if k != "_id"}) for d in docs]


@api_router.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    # store user message
    await db.chat_messages.insert_one({
        "id": str(uuid.uuid4()),
        "session_id": req.session_id,
        "role": "user",
        "text": req.message,
        "at": now_iso(),
    })

    reply_text = ""
    try:
        if not EMERGENT_LLM_KEY:
            raise RuntimeError("LLM key not configured")
        chat_client = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=req.session_id,
            system_message=MATIX_SYSTEM_PROMPT,
        ).with_model("openai", "gpt-5.4")
        reply_text = await chat_client.send_message(UserMessage(text=req.message))
    except Exception as e:
        logger.error(f"LLM error: {e}")
        reply_text = (
            "Thanks for reaching out! I'm having a brief hiccup, but our team would love to help. "
            "Email info@growmatix.in or call +91-8448439198 and we'll set up your free AI audit."
        )

    created = now_iso()
    await db.chat_messages.insert_one({
        "id": str(uuid.uuid4()),
        "session_id": req.session_id,
        "role": "bot",
        "text": reply_text,
        "at": created,
    })

    return ChatResponse(session_id=req.session_id, reply=reply_text, created_at=created)


@api_router.get("/chat/{session_id}")
async def get_history(session_id: str):
    docs = await db.chat_messages.find({"session_id": session_id}).sort("at", 1).to_list(200)
    messages = [{"role": d["role"], "text": d["text"], "at": d["at"]} for d in docs]
    return {"session_id": session_id, "messages": messages}


def _grade_letter(score: int) -> str:
    if score >= 85:
        return "A"
    if score >= 70:
        return "B"
    if score >= 55:
        return "C"
    if score >= 40:
        return "D"
    return "F"


def _fallback_grade(brand: str) -> dict:
    seed = sum(ord(c) for c in (brand or "brand").lower())
    base = 45 + (seed % 35)  # 45-79
    breakdown = [
        {"label": "AI Answer Presence", "score": max(20, base - 12)},
        {"label": "Entity & Knowledge Graph", "score": min(95, base + 6)},
        {"label": "Structured Data / Schema", "score": max(15, base - 20)},
        {"label": "Content Depth & Intent Match", "score": min(92, base + 3)},
        {"label": "Brand Mentions & Citations", "score": max(18, base - 8)},
    ]
    return {
        "overall_score": base,
        "summary": (
            f"{brand} has a foundation to build on, but is under-optimized for AI answer engines "
            f"like ChatGPT, Perplexity and Google AI Overviews. Closing the gaps below can "
            f"significantly increase how often your brand is surfaced and cited."
        ),
        "breakdown": breakdown,
        "recommendations": [
            "Add and validate structured data (Organization, Product, FAQ schema).",
            "Publish authoritative, intent-matched content that AI models can cite.",
            "Strengthen your entity presence across Wikipedia, Crunchbase and industry directories.",
            "Earn and monitor unlinked brand mentions to build citation authority.",
        ],
    }


@api_router.post("/aeo-grade", response_model=AEOGradeResult)
async def aeo_grade(req: AEOGradeRequest):
    if not req.brand.strip():
        raise HTTPException(status_code=400, detail="Brand name is required.")

    data = None
    try:
        if not EMERGENT_LLM_KEY:
            raise RuntimeError("LLM key not configured")
        prompt = (
            "You are an AEO/GEO (Answer/Generative Engine Optimization) analyst. Estimate how well "
            f"the brand below is optimized to appear and be cited inside AI answer engines "
            f"(ChatGPT, Perplexity, Gemini, Google AI Overviews).\n\n"
            f"Brand: {req.brand}\nWebsite: {req.website or 'n/a'}\nIndustry: {req.industry or 'n/a'}\n\n"
            "Respond with ONLY valid minified JSON (no markdown, no prose) in this exact shape:\n"
            '{"overall_score": <int 0-100>, "summary": "<2 sentence assessment>", '
            '"breakdown": [{"label":"AI Answer Presence","score":<int>},'
            '{"label":"Entity & Knowledge Graph","score":<int>},'
            '{"label":"Structured Data / Schema","score":<int>},'
            '{"label":"Content Depth & Intent Match","score":<int>},'
            '{"label":"Brand Mentions & Citations","score":<int>}], '
            '"recommendations": ["<action>","<action>","<action>","<action>"]}'
        )
        grader = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"aeo-{uuid.uuid4()}",
            system_message="You output only strict JSON. Never include markdown fences or commentary.",
        ).with_model("openai", "gpt-5.4")
        raw = await grader.send_message(UserMessage(text=prompt))
        cleaned = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.MULTILINE).strip()
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        data = json.loads(match.group(0) if match else cleaned)
    except Exception as e:
        logger.error(f"AEO grade LLM error: {e}")
        data = _fallback_grade(req.brand)

    try:
        overall = int(max(0, min(100, data.get("overall_score", 50))))
        breakdown = [
            {"label": str(b.get("label", "")), "score": int(max(0, min(100, b.get("score", 0))))}
            for b in data.get("breakdown", [])
        ][:6]
        if not breakdown:
            raise ValueError("empty breakdown")
        recs = [str(r) for r in data.get("recommendations", [])][:6]
        summary = str(data.get("summary", ""))
    except Exception:
        fb = _fallback_grade(req.brand)
        overall = fb["overall_score"]
        breakdown = fb["breakdown"]
        recs = fb["recommendations"]
        summary = fb["summary"]

    result = AEOGradeResult(
        id=str(uuid.uuid4()),
        brand=req.brand,
        overall_score=overall,
        grade=_grade_letter(overall),
        summary=summary,
        breakdown=[ScoreItem(**b) for b in breakdown],
        recommendations=recs,
        created_at=now_iso(),
    )

    # persist submission (+ lead if email provided)
    await db.aeo_submissions.insert_one({**result.dict(),
                                         "email": req.email, "website": req.website,
                                         "industry": req.industry,
                                         "breakdown": breakdown})
    if req.email and req.email.strip():
        await db.leads.insert_one(Lead(
            name=req.brand,
            email=req.email,
            company=req.brand,
            service="AEO Grader",
            message=f"AEO score {overall}/100 for {req.website or req.brand}",
        ).dict())

    return result


app.include_router(api_router)

# OmniSearchIQ module (self-contained, portable). Mounted under /api/osq.
from omnisearchiq.router import router as osq_router  # noqa: E402
from omnisearchiq.notifications import router as osq_notif_router  # noqa: E402
from omnisearchiq.worker import start_inproc_worker  # noqa: E402
app.include_router(osq_router)
app.include_router(osq_notif_router)


@app.on_event("startup")
async def _osq_startup():
    # Background-job worker. In-process by default; can run as an external
    # worker later via OSQ_WORKER_MODE=external (keeps long jobs off requests).
    start_inproc_worker()
    try:
        from omnisearchiq.grouping import ensure_indexes as _osq_indexes
        await _osq_indexes()
    except Exception:
        pass

_cors_env = os.environ.get("CORS_ORIGINS", "*").strip()
# Browsers reject "*" together with credentials; production MUST set explicit origins
# e.g. CORS_ORIGINS="https://growmatix.in,https://www.growmatix.in"
_cors_origins = ["*"] if _cors_env == "*" else [o.strip() for o in _cors_env.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=_cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
