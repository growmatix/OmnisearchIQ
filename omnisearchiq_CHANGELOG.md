# OmniSearchIQ Changelog

## Phase 1 — Product Foundation
Status: Complete · Backend verified (28/28 automated tests) · Marketing site regression passed.

### Added (Backend — `/app/backend/omnisearchiq/`, portable module, routes under `/api/osq`)
- Single shared user system (`osq_users`) with JWT auth (email+password, pbkdf2_sha256). No duplicate user system.
- Endpoints: `auth/signup`, `auth/login`, `auth/me`; `websites` (create/list/get/update, ownership + tier limits); `admin/config` (get/update), `admin/users`, `admin/users/{id}`, `admin/websites`, `admin/jobs`; `health`.
- Admin bootstrap via env `OSQ_ADMIN_EMAILS` (auto role=admin, access_tier=full). No hardcoded admin.
- Access tiers Free/Full with **admin-configurable** limits in `osq_config` (crawl pages 25/500, re-crawl 7d, competitor limit 3 / 50 pages, max websites, maintenance mode, feature flags).
- Collections/schema defined (osq_-prefixed): users, websites, website_settings, config + future-phase model stubs (audits, audit_pages, page_snapshots, jobs, issue_definitions, issue_occurrences, scores, topics, topic_clusters, entities, internal_links, target_topics, strategies, strategy_tasks, competitors, competitor_snapshots, reports). No data generated yet.
- Onboarding fields captured: URL, Business Name, Industry, Business Type, Country, Language, Main Product/Service, Target Audience, Primary Goal, optional Target Topics & Competitors.

### Added (Frontend — `/app/frontend/src/omnisearchiq/`)
- AuthContext (JWT in localStorage), ThemeContext (Dark default + Light + System, scoped to `#osq-root` — marketing site untouched).
- Protected `/app` shell (sidebar nav: Overview, Audit, Intelligence, Strategy, Content, Competitors, Progress, Reports, Account) + `/admin`.
- `/login`, `/signup`, `/app/onboarding` flows; honest empty states (no fake scores/progress/dead controls).
- Header "OmniSearchIQ (NEW)" link now routes to `/app`.

### Preserved
- Existing marketing site, Matix LLM chatbot, and legacy AEO/GEO grader (`/api/aeo-grade`) untouched (guideline 21).

### Security
- Passwords hashed; JWT-guarded routes; server-side ownership isolation & tier enforcement; admin-only guards; no password fields in responses.

### Portability notes / risks
- All infra via env (`MONGO_URL`, `DB_NAME`, `OSQ_JWT_SECRET`, `OSQ_ADMIN_EMAILS`, `OSQ_TOKEN_EXPIRE_HOURS`, `REACT_APP_BACKEND_URL`). No secrets committed. Standard Mongo driver.
- Module is self-contained under `omnisearchiq/` for later separable deployment.
- **Risk:** none new. OmniSearchIQ intentionally avoids external/LLM APIs (deterministic-only per V1 policy). Long-running crawler/worker deferred to Phase 2 (will use background-job architecture).

### Not in this phase (deferred)
- Crawler, rule engine, scoring, intelligence, strategy, competitors, exports, re-audit, billing/payments.
