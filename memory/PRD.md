# OmniSearchIQ — Product Requirements & State

## Original problem statement
Build **OmniSearchIQ**, a deterministic Search Intelligence SaaS, inside the Growmatix marketing site (React + FastAPI + MongoDB). URL-first onboarding, custom SSRF-safe crawler, and **100% deterministic** rule-based scoring / intelligence / strategy (NO LLM for core audits). Marketing site stays intact; SaaS lives behind JWT auth at `/app`. Frontend shows **only real backend data**. Monetization/billing is the FINAL phase (deferred — DO NOT BUILD).

## Architecture
- Backend `/app/backend/omnisearchiq/`: router, models, security, netsafe, crawler, worker, analysis (P3 rules), intelligence (P4), strategy (P5), **rulebook** (content library + tab/difficulty/rec-type/who mappings), **scoring** (prevalence engine), **grouping** (issue groups). Routes under `/api/osq`.
- Frontend `/app/frontend/src/omnisearchiq/`: AppShell, Auth/Theme context, `lib/api.js`, `lib/osqQueries.js` (React Query hooks), `lib/useOsq.js`, `components/audit-ui.jsx` + `components/issues-ui.jsx`, pages + `pages/audit/*`.
- Data: JWT auth. 13 scored categories → Search Presence Score. Collections: osq_users, osq_websites, osq_audits, osq_audit_pages, osq_page_snapshots, osq_issues, **osq_issue_groups**, osq_scores, osq_ignores, osq_jobs.

## Implemented
- Phases 1-5 backend (auth, SSRF crawler, rules, intelligence, strategy).
- Frontend Batch 1-3: Dashboard, Website Audit, SEO/Content Strategy real-data integration.
- **Phases 3-5 FINAL CORRECTION (2026-06):**
  - **Scoring v2.0** (`scoring.py`): prevalence-based penalties (affected%×severity×importance, floor 0.3), NO page-count dilution; severity CAPS (live Critical→≤72, High→≤88); per-category auditability (eligible/passed/failed rules, eligible/analysed pages, penalty, breakdown); categories with 0 eligible checks = `not_analyzed` (score null, excluded from SP weighting) — never silently 100; Analysis Coverage (analysed / eligible-internal, external/excluded excluded); Confidence (Complete/Partial/Limited/Insufficient); provisional flag; scoring_version/rule_version/audit_version; "why this score" reconciliation breakdown.
  - **Grouped issues** (`grouping.py` → osq_issue_groups): ONE authoritative group per rule with nested duplicate-value clusters (title/meta/h1/content) and broken-link clusters (by destination); occurrence counts (images count many per page); group status lifecycle (open/fixed/recurring/ignored); human content library (what it means / what we found / why it matters / numbered fix steps / recommendation type / difficulty / who fixes it / verification).
  - **Endpoints:** GET score-summary, issues-summary, issue-groups (?tab/category/severity/status/include_resolved/with_occurrences), issue-group/{id}; POST issue-groups/{id}/ignore (recomputes scores + rebuilds groups). Kept legacy /scores, /issues.
  - **Website Audit 11 tabs:** Overview, Issues, SEO, Technical SEO, Content, AEO, GEO & AI, Internal Links, Schema, Pages, Crawl Details (one authoritative issue system; category tabs are filtered views).
  - **UI:** grouped Issues table + rich Issue Group detail drawer (adaptive affected-pages tables, duplicate clusters, Copy Fix, Ignore, Technical Details expander, Escape-to-close); CategoryScorecard with reconciliation + caps badge; clickable Health cards → category tabs; **fixed score-ring** (canonical strokeDashoffset; Dashboard hardcoded 12/340 ring removed); customer-friendly Pages (issue types vs occurrences, per-page category dots, pagination, grouped Page Detail); Dashboard grouped counts + grouped priorities.
  - **Performance (Batch D):** React Query caching (staleTime 5m) so tab switches read cache (no recompute on navigation); compact summary endpoints + lean group projections (heavy occurrences lazy-loaded only in detail/Pages); Mongo indexes (audit_id+category/status/tab/severity, pages, audits); Pages pagination; stable AppShell (only content swaps). Measured tab switch ~200-260ms, no shell blanking.

## Verified (real data)
- Nukleus (104 pages) reprocessed: SP 97→94 (95 after an ignore), auditable; on_page 75, content 88, images 87 (dilution fixed); 353 raw issues → 12 groups; duplicate-content clustering.
- Growmatix (34 pages) reprocessed: SP 95, technical 83; 8 groups. Fresh crawl completed end-to-end (worker auto-builds groups, scoring_version 2.0). Strategies generate without crash.
- Frontend testing agent iteration_2.json: 100% of 10 items pass, no blocking bugs.

## Guardrails
- NO LLM / mock data for OmniSearchIQ metrics. NO billing yet. Do not lightly alter `netsafe.py`.
- Old audits keep old scoring; new scoring applies to reprocessed Nukleus + all new audits.

## Phase 5.1 — Content Intelligence Correction (done, real data)
- Root cause fixed: `classify_page` output was never persisted → intelligence defaulted every page to Other/Informational; primary topic used single highest-freq token.
- Now: phrase-first primary topics (title/H1/URL evidence + agreement); real page-type + primary/secondary intent (Homepage/Service/Service+Location/Location/Comparison/Guide/List/FAQ/Article/Case Study/Product/Category/About/Contact/Legal/Author/Other); CALCULATED confidence (High/Med/Low); concept-based clusters; multi-level content gaps (Question/AEO/GEO/Topic Cluster/Page); deduped question opportunities (intent+journey); strategic existing-content actions + site-derived semantic coverage; analysis-quality sanity state (Reliable/Partial/Needs Review). Honest language (no ranking/AI-citation guarantees).
- Frontend: new `ContentStrategyPage.jsx` — 7 tabs (Overview, Content Gaps, Topic Map, Topic Opportunities, Question Opportunities, Existing Content, Content Plan) with tooltips.
- Verified on TWO domains: Nukleus (topics like "Virtual Office in India", "Hot Desk vs Dedicated Desk"; quality Reliable, 3% single-word) and Growmatix B2B agency ("B2B Digital Marketing Agency", "Digital PR for B2B"). Generic, not hard-coded. Frontend iteration_3.json: 100% (10/10) pass, no regressions.

## Backlog / Roadmap
### Deep Contextual Audit (approved 5-batch plan; "Exists ≠ Good") — IN PROGRESS
- **Batch 1 (DONE, validated):** `contextual.py` deep extraction. Main-content isolation via density-block selection + cross-page n-gram boilerplate stripping (`site_boilerplate`/`strip_boilerplate`) so menus/footers no longer pollute topics/entities/claims. Per-page **Knowledge Profile** persisted in `intelligence.primary_topics`: page **Purpose** (Explain/Sell/Compare/Educate/Lead Generation/Local Discovery/Answer Questions/…) + secondary; Q&A blocks with **answer-quality grading** (directness/completeness/clarity/standalone → score+issues); **claims** (numbers/%/dates/pricing) tagged first-party vs third-party-unsourced; **entities + relationship edges**; lists/tables/CTA/form/pricing flags; generic-ratio; unique-value; extraction-confidence. Topic/semantic analysis now runs on main content. Surfaced: Purpose column in Content Strategy → Existing Content. Validated on Nukleus (104 pages, extraction High) + generic on Growmatix.
- **Batch 2 (DONE, validated):** Quality-based AEO issues from the Knowledge Profile — `AEO-Q1` (Weak/Indirect Answer + "no concise definition of the main topic") and `AEO-Q2` (important questions unanswered). Each occurrence carries a CONTEXTUAL recommendation: current_text → detected_gap → recommended_change → reason → confidence, plus impact mapping (Improves AEO/SEO/Semantic/…) and human-review state (Safe / Review Recommended / Business Input Required / Developer / SME). Frontend: `ContextualRecs` block in Issue Detail. Nukleus: AEO-Q1×46 → AEO score 54 (realistic, capped, reconciled).
- **Batch 3 (DONE, validated):** GEO source-quality — `GEO-S1` (unsupported third-party claim, "Business Input Required"), `GEO-S2` (low sourceworthiness / generic content), `GEO-S3` (weak entity clarity), and cross-page `FACT-1` (founding-year inconsistency). Claims tagged first-party vs third-party-unsourced; sourceworthiness = unique_value + generic_ratio. Nukleus: GEO-S1×25. All flow through the grouped-issue system + rulebook content; honest verification states (no external-verification claims).
- **Batch 4 (DONE, validated):** Relational topical authority (coverage now quality-weighted: page-count capped, + internal connections + question coverage + avg unique-value, so 20 weak pages don't beat 5 strong). `TPL-1` template-dominance/low-unique-value (uses cross-page boilerplate + unique_value). `LINK-CTX` contextual internal-link opportunity (guide/article → cluster commercial page, with anchor guidance) — Nukleus LINK-CTX×3. Missing-area signals per cluster.
- **Batch 5 (DONE, validated):** Quality-aware **"Improved"** lifecycle — `build_issue_groups` diffs each quality finding (AEO answer quality / unique value / template ratio) against the previous analysed audit; if a page improved but still fails, group status → improved + `improved_count`. Per-issue **"Why am I seeing this?"** evidence panel + StatusBadge "Improved" + improved-note in Issue Detail. Better **FAQ detection** (details/summary, dt/dd, accordion/faq/question class blocks — not only headings). **Knowledge Profile surfaced** in Pages → Page Detail (purpose, intent, topic confidence, answer quality, unique value, Q/answered, entities, secondary topics).
- Deep Contextual Audit plan (Batches 1-5) COMPLETE. Deferred/light (honest): entity-relationship edges basic; SERP-format opportunities and deterministic content briefs not built; FACT-1 limited to founding-year; TPL-1/GEO-S2 fire only when evidence is strong.
- **Batch 5:** quality-aware lifecycle ("Improved"), re-audit quality diffing, per-issue evidence panel, audit-quality-score, negative/positive tests, DEEP CONTEXTUAL AUDIT REPORT.

## Phase 5.2 — SERP Appearance Opportunities + Content Briefs (DONE, verified 2026-06)
- Backend `strategy.py`: deterministic `serp_opportunities` (per top page, format-eligibility hints: Definition block / Ordered steps / Comparison table / Concise Q&A / Structured data, derived from page purpose + missing structures) with honest `serp_note` (no ranking/snippet/AI-citation guarantees); deterministic Content Briefs at `pages_to_create[].brief` (working_title, recommended_h1, recommended_h2s, questions_to_answer, entities_to_explain, intent/journey, internal_links_in/out, schema_opportunity, cta_objective, review_state). No LLM.
- Frontend `ContentStrategyPage.jsx`: new "Search Appearance" tab (`SerpOps`) + "Content briefs (ready to hand off)" section in Content Plan tab (`Briefs`, expandable).
- **Bug fixed (user could not see the new tab/briefs):** `isFresh()` now also requires `Array.isArray(serp_opportunities)`, so pre-5.2 strategies (had clusters+content_plan but lacked serp_opportunities) auto-regenerate on load instead of rendering empty.
- Verified: Nukleus 39 serp opps + 4 briefs; Growmatix 15 serp opps + 8 briefs. testing_agent iteration_5.json: backend 2/2 pytest, frontend 100%, no blocking bugs.
- Known non-blocking (deferred per user): Growmatix Content Strategy > Overview "strong/weak" count sentence is out of sync with the cluster chips rendered below it (classifier threshold). Skipped by user choice.

## Prior Backlog
- P0: Re-Audit / Fix-Verification / Progress UI (Progress screen still coming-soon; lifecycle statuses computed).
- P1: Competitor Intelligence (coming-soon). P1: Exports/Reporting PDF/CSV (coming-soon).
- P2: Production/hosting/migration readiness.
- P3 (FINAL, do NOT build): Monetization, pricing, feature gating, payments.
