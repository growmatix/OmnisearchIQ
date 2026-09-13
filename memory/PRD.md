# OmniSearchIQ — Product Requirements & State

## Original problem statement
Build **OmniSearchIQ**, a Search Intelligence SaaS, *inside* the existing Growmatix marketing site (React + FastAPI + MongoDB). URL-first onboarding, a custom SSRF-safe crawler, and **100% deterministic** rule-based scoring / intelligence / strategy (NO LLMs for core audits). The marketing site stays intact; the SaaS lives behind JWT auth at `/app`. Frontend must show **only real backend data** (no mocks/placeholders). Monetization/billing is the final phase (deferred).

## Architecture
- Backend: `/app/backend/server.py` + `/app/backend/omnisearchiq/` (router, models, security, netsafe, crawler, worker, analysis [Phase 3], intelligence [Phase 4], strategy [Phase 5]). All routes under `/api/osq`.
- Frontend: `/app/frontend/src/omnisearchiq/` — AppShell, AuthContext/ThemeContext, `lib/api.js`, `lib/useOsq.js` (useLatestAudit), pages, shared `components/audit-ui.jsx`.
- Data: JWT auth (email+password). Deterministic scoring across 13 categories → Search Presence Score.

## Implemented (as of 2026-06)
- Marketing site premium revamp; Matix AI chat widget (Emergent LLM key, gpt-5.4) — only LLM usage.
- Phase 1 Foundation (auth, websites, admin), Phase 2 SSRF-safe crawler, Phase 2.5/2.75 UX (URL-first, IA), Phase 3 rule engine + scoring, Phase 4 intelligence (TF-IDF/topics), Phase 5 strategy.
- **Frontend Batch 1**: Dashboard real-data integration + `/audits/{id}/reanalyze`.
- **Frontend Batch 2 (this session, 2026-06)**: Website Audit redesigned into tabs — **Overview** (Search Presence donut, Why-this-score, What-Needs-Your-Attention, 13 category ScoreBars, Fix-These-First from `/todays-focus`), **Issues** (grouped-by-category accordions, severity filters, show fixed/ignored toggle, expandable rows with evidence/verification, Ignore action), **Pages** (customer-friendly inventory with health/primary-topic/priority + detail drawer via `/pages/{id}`), **Crawl Details** (relocated raw crawler UI).
- **Frontend Batch 3 (this session)**: **SEO Strategy** (Overview/Today's Priorities/90-Day Roadmap) and **Content Strategy** (Overview/Content Gaps/Topic Map+Ownership/Topic Opportunities/Question Opportunities/Existing Content) with Generate/Regenerate → `POST /seo-strategy`, `POST /content-strategy`.
- **Bug fixes**: Dashboard severity-casing (counts were always 0 → now correct); Dashboard "Today's Priorities" wired to `/todays-focus`.
- Added API client methods: getSeoStrategy/genSeoStrategy/getContentStrategy/genContentStrategy/setTargetTopic/ignoreIssue.

## Verified
- Tested via frontend testing agent (iteration_1.json) + manual screenshots/curl against a real analyzed audit (growmatix.in, SP=97, 76 issues, intelligence + strategies). All tabs render real data on desktop + mobile (390px). Issues toggle verified 75↔76 with Ignored badge. No mocks.

## Test account
- user_92156@example.com / TestPass123 (owns growmatix.in with a fully-analyzed audit). See `/app/memory/test_credentials.md`.

## Backlog / Roadmap
- **P0**: Re-Audit / Fix-Verification / Progress UI (Progress screen still a coming-soon state; backend lifecycle statuses new/open/recurring/fixed already computed).
- **P1**: Competitor Intelligence module (screen is coming-soon).
- **P1**: Exports & Reporting — PDF/CSV/XLSX (Reports screen coming-soon).
- **P2**: Production / hosting / migration readiness.
- **P3 (FINAL, do not build yet)**: Monetization, pricing, feature gating, payments.

## Guardrails
- NO LLMs / mock data for OmniSearchIQ metrics. NO billing yet. Do not lightly alter `netsafe.py` (WAF-bypass headers are intentional).
