from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional
import uuid
from datetime import datetime, timezone

from emergentintegrations.llm.chat import LlmChat, UserMessage

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

EMERGENT_LLM_KEY = os.environ.get('EMERGENT_LLM_KEY', '')

app = FastAPI()
api_router = APIRouter(prefix="/api")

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


app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
