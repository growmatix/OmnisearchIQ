# Growmatix + OmniSearchIQ — Production Deployment Guide

Deployment prep only. Ships the **entire** project (Growmatix marketing site + OmniSearchIQ product), not OmniSearchIQ alone.

## 1. Architecture
| Layer | Target | URL |
|---|---|---|
| Frontend (whole SPA) | Vercel | https://growmatix.in (+ www → apex) |
| Backend (FastAPI) | Railway or Render (persistent) | https://api.growmatix.in |
| Database | MongoDB Atlas | (Atlas SRV) |
| Email | Resend | — |
| Payments | Razorpay (disabled at launch) | — |
| Source | GitHub | — |
| Emergent | **Dev only** — not used in production | — |

## 2. Repository layout
```
/ (repo root)
├── frontend/          # ENTIRE frontend: Growmatix marketing site + OmniSearchIQ (CRA + CRACO)
│   ├── src/App.js     # routing root
│   ├── vercel.json    # SPA rewrites
│   └── package.json   # build: "craco build" (yarn build)
├── backend/           # FastAPI (server.py) + omnisearchiq package + worker
│   ├── server.py      # ASGI app: `server:app`
│   ├── Procfile       # web: uvicorn server:app --host 0.0.0.0 --port $PORT
│   └── requirements.txt
└── .env.example       # variable names only
```

## 3. Routes (all preserved)
- `/` → Growmatix marketing **Home** (root landing page — unchanged)
- Marketing navbar contains the **OmniSearchIQ** entry → `/omnisearchiq` (public product landing)
- Public: `/omnisearchiq`, `/pricing`, `/login`, `/signup`, `/forgot-password`, `/reset-password`
- App (protected): `/app` (Dashboard), `/app/audit`, `/app/seo-strategy`, `/app/content-strategy`, `/app/competitors`, `/app/progress`, `/app/reports`, `/app/account`, `/app/evidence` (admin)
- SPA deep-link + refresh handled by `frontend/vercel.json` rewrite (everything except `/api/*` → `index.html`).

## 4. Frontend on Vercel
- **Root Directory:** `frontend`
- **Framework preset:** Create React App
- **Build command:** `yarn build`  (CRACO)
- **Output directory:** `build`
- **Env var:** `REACT_APP_BACKEND_URL=https://api.growmatix.in` (build-time; all OmniSearchIQ calls use `${REACT_APP_BACKEND_URL}/api/osq`). Marketing pages are static (no API dependency).
- Add domains `growmatix.in` + `www.growmatix.in`; set `www` → redirect to apex.

## 5. Backend on Railway/Render
- **Root Directory:** `backend`
- **Install:** `pip install -r requirements.txt`
- **Start:** `uvicorn server:app --host 0.0.0.0 --port $PORT` (see `Procfile`)
- **Health check:** `GET /api/health` → `{"status":"ok"}`
- All API routes are under `/api` (OmniSearchIQ under `/api/osq`).
- Set env from §7. Point DNS `api.growmatix.in` → the host.

## 6. Background jobs & scheduler
- **Architecture:** in-process background worker started on FastAPI `startup` (`start_inproc_worker`). Long tasks (Website Audit crawl, Re-run Audit, strategies) run via `osq_jobs` queue; the API only **acknowledges** and the frontend **polls** status (`GET /api/osq/v2/websites/{id}/audit-status`). No request is held open for a full crawl.
- **Restart risk:** an in-flight job is interrupted if the single web process restarts/deploys. For durability, run a **separate worker**: set `OSQ_WORKER_MODE=external` and run the worker as its own Railway/Render service (same repo/env). **SEPARATE WORKER: RECOMMENDED** (not required for launch).
- **Weekly scheduler:** endpoint `POST /api/osq/v2/scheduler/run-due` (admin-only, idempotent week-window dedup). No internal cron — **a production scheduler must call it ~daily** (Railway Cron / Render Cron Job / GitHub Actions / uptime ping with an admin token).

## 7. Environment variables (see `.env.example`)
- Frontend: `REACT_APP_BACKEND_URL`
- Backend: `MONGO_URL`, `DB_NAME`, `PORT`, `CORS_ORIGINS`, `APP_PUBLIC_URL`, `OSQ_WORKER_MODE`, `EMERGENT_LLM_KEY`/`TOGETHER_API_KEY`, `RESEND_API_KEY`, `RESEND_FROM_EMAIL`, `BILLING_CHECKOUT_ENABLED`, `RAZORPAY_*`.
- **No secrets in git.** `.gitignore` now excludes `.env` / `**/.env` / `.env.*` (keeps `.env.example`).

## 8. CORS
- `CORS_ORIGINS` env (comma-separated). Production: `https://growmatix.in,https://www.growmatix.in`. Never `*` with credentials.

## 9. Auth (cross-subdomain: growmatix.in ↔ api.growmatix.in)
- Verify session persistence, logout, protected routes, admin/owner isolation, forgot/reset password.
- If tokens are in `localStorage`/`Authorization` header (bearer), cross-subdomain works with correct CORS (current setup). If cookie-based, set cookie `Domain=.growmatix.in`, `Secure`, `SameSite=None`.

## 10. Password reset & Resend  → **CONFIGURATION REQUIRED**
- Ensure reset links use `APP_PUBLIC_URL=https://growmatix.in` (never localhost/preview).
- Verify the Resend sender domain (`growmatix.in`) and set `RESEND_API_KEY` + `RESEND_FROM_EMAIL`.

## 11. Razorpay  → **CONFIGURATION REQUIRED (billing disabled at launch)**
- Keep `BILLING_CHECKOUT_ENABLED=false`. Fill `RAZORPAY_*` placeholders + create Pro monthly/annual **Plan IDs** in the Razorpay dashboard when enabling.
- **USD:** Razorpay is INR-first — **account approval required for USD/international**. Do not fall back to INR.
- **Webhook route:** billing/webhook is **not yet implemented** (billing MVP paused). Build + expose it on the backend before enabling checkout.

## 12. Exports (PDF/CSV/XLSX)
- Generated in backend to the OS temp dir; standard on Linux hosts. Ensure the host allows temp-file writes (Railway/Render do). No persistent disk required.

## 13. Pricing (unchanged, USD)
- Free $0 · Pro Founding: $35→$30/mo (14% OFF), $350→$300/yr (14% OFF, $25/mo equivalent, Save 17% vs monthly). Canonical config: `frontend/src/omnisearchiq/lib/pricing.js`.

## 14. Launch verification checklist
1. `growmatix.in/` shows Growmatix Home; navbar → OmniSearchIQ works.
2. Direct-load + refresh of `/pricing`, `/login`, `/app`, `/app/audit` all resolve (SPA rewrite).
3. `api.growmatix.in/api/health` → ok.
4. Login → Dashboard reads canonical Search Presence.
5. CORS allows only growmatix.in origins.
6. No `.env` committed; secrets set in host dashboards.
7. Scheduler cron configured to call `run-due`.
8. `BILLING_CHECKOUT_ENABLED=false`.

## 15. Old cPanel Growmatix site
- Replaced by this project at DNS cutover. Do **not** migrate/modify cPanel. User backs up before switching DNS.

> Note: Railway production deployment uses `/backend` as the service root.
