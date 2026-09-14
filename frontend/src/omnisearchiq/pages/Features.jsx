import React, { useState, useEffect } from "react";
import {
  FileText, Users, Target, TrendingUp, Download, User as UserIcon, Info,
  Loader2, Sparkles, RotateCw, ExternalLink, CheckCircle2, ChevronDown, ChevronRight,
  Lightbulb, HelpCircle, Map,
} from "lucide-react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import { api } from "../lib/api";
import { useLatestAudit } from "../lib/useOsq";
import { PageHeader } from "../components/EmptyState";
import { SubNav, FutureState, Tip } from "../components/ui";
import {
  CATEGORY_META, ScoreDonut, ScoreBar, band, PriorityBadge, SeverityBadge,
  AnalysisPrompt, OsqLoader, EvidenceList,
} from "../components/audit-ui";

const useTabs = (tabs) => { const [tab, setTab] = useState(tabs[0]); return [tab, setTab]; };

const GenerateCta = ({ label, onClick, busy, regenerate }) => (
  <button onClick={onClick} disabled={busy} className="btn-primary text-sm disabled:opacity-60" data-testid="generate-strategy-button">
    {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : regenerate ? <RotateCw className="h-4 w-4" /> : <Sparkles className="h-4 w-4" />}
    {busy ? "Generating…" : label}
  </button>
);

const Accordion = ({ title, count, children, defaultOpen }) => {
  const [open, setOpen] = useState(!!defaultOpen);
  return (
    <div className="osq-card rounded-2xl overflow-hidden">
      <button onClick={() => setOpen((o) => !o)} className="w-full flex items-center gap-3 px-5 py-4 hover:bg-white/[0.03]">
        {open ? <ChevronDown className="h-4 w-4 osq-muted" /> : <ChevronRight className="h-4 w-4 osq-muted" />}
        <span className="font-display font-bold">{title}</span>
        {count != null && <span className="text-xs px-2 py-0.5 rounded-full bg-white/5 border border-white/10 osq-muted">{count}</span>}
      </button>
      {open && <div className="px-5 pb-5">{children}</div>}
    </div>
  );
};

const Chips = ({ items, color = "#34E3A6" }) => (
  <div className="flex flex-wrap gap-2">
    {items.map((t, i) => <span key={i} className="text-xs px-3 py-1 rounded-full border" style={{ borderColor: `${color}40`, color, background: `${color}14` }}>{t}</span>)}
  </div>
);

// ============================== SEO STRATEGY ==============================
export const SEOStrategy = () => {
  const TABS = ["Strategy Overview", "Today's Priorities", "90-Day Roadmap"];
  const [tab, setTab] = useTabs(TABS);
  const { loading, audit } = useLatestAudit();
  const [strat, setStrat] = useState(null);
  const [busy, setBusy] = useState(false);
  const analyzed = audit && (audit.analyzed || audit.analysis);

  useEffect(() => { if (audit?.seo_strategy?.executive_summary) setStrat(audit.seo_strategy); }, [audit]);

  const generate = async () => {
    if (!audit) return;
    setBusy(true);
    try { setStrat(await api.genSeoStrategy(audit.id)); } catch (e) { /* noop */ } finally { setBusy(false); }
  };

  if (loading) return <OsqLoader />;

  return (
    <div>
      <PageHeader
        title={<span className="flex items-center"><Target className="h-6 w-6 text-[#34E3A6] mr-2" /> SEO Strategy</span>}
        subtitle="Your prioritized growth plan — built from real audit findings"
        right={analyzed ? <GenerateCta label={strat ? "Regenerate" : "Generate My SEO Strategy"} onClick={generate} busy={busy} regenerate={!!strat} /> : null}
      />
      {!analyzed ? <AnalysisPrompt title="Run an audit to build your SEO strategy" description="Your executive summary, priorities, quick wins and 90-day roadmap are derived entirely from your real audit findings." />
        : !strat ? (
          <div className="osq-card rounded-2xl p-10 md:p-14 text-center flex flex-col items-center">
            <span className="flex h-14 w-14 items-center justify-center rounded-2xl bg-[#34E3A6]/12 border border-[#34E3A6]/25 mb-5"><Target className="h-7 w-7 text-[#34E3A6]" /></span>
            <h3 className="text-xl font-display font-bold">Generate your SEO strategy</h3>
            <p className="mt-2 osq-muted max-w-md">We'll turn your audit findings into an executive summary, prioritized actions, quick wins and a practical 90-day roadmap.</p>
            <div className="mt-6"><GenerateCta label="Generate My SEO Strategy" onClick={generate} busy={busy} /></div>
          </div>
        ) : (
          <>
            <SubNav tabs={TABS} active={tab} onChange={setTab} />
            {tab === "Strategy Overview" && <SeoOverview s={strat} />}
            {tab === "Today's Priorities" && <TodaysPriorities focus={strat.todays_focus} />}
            {tab === "90-Day Roadmap" && <Roadmap roadmap={strat.roadmap} />}
            <p className="text-xs osq-muted mt-6">{strat.disclaimer}</p>
          </>
        )}
    </div>
  );
};

const SeoOverview = ({ s }) => {
  const cp = s.current_position || {};
  const cats = cp.category_scores || {};
  const catStrats = [
    ["technical", s.technical_strategy], ["on_page", s.on_page_strategy], ["content", s.content_strategy],
    ["aeo", s.aeo_strategy], ["geo", s.geo_strategy], ["topical_authority", s.topical_authority_strategy],
    ["internal_linking", s.internal_linking_strategy], ["structured_data", s.structured_data_strategy],
  ].filter(([, v]) => v && v.actions && v.actions.length);
  return (
    <div className="space-y-6" data-testid="seo-overview">
      <div className="osq-card rounded-2xl p-6"><p className="leading-relaxed">{s.executive_summary}</p></div>

      <div className="osq-card rounded-2xl p-6 flex flex-col md:flex-row items-center gap-8">
        <ScoreDonut value={cp.search_presence_score} />
        <div className="flex-1 w-full">
          <p className="font-display font-bold mb-3">Current Position — <span style={{ color: band(cp.search_presence_score || 0).color }}>{(cp.band || "").toString()}</span></p>
          <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
            {Object.entries(cats).map(([k, v]) => <ScoreBar key={k} label={CATEGORY_META[k]?.label || k} value={v} />)}
          </div>
        </div>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <div className="osq-card rounded-2xl p-6"><h3 className="font-display font-bold mb-3">Strengths</h3>
          {s.strengths?.length ? <Chips items={s.strengths} /> : <p className="osq-muted text-sm">—</p>}</div>
        <div className="osq-card rounded-2xl p-6"><h3 className="font-display font-bold mb-3">Weaknesses</h3>
          {s.weaknesses?.length ? <Chips items={s.weaknesses} color="#fb7185" /> : <p className="osq-muted text-sm">—</p>}</div>
      </div>

      <div className="osq-card rounded-2xl p-6" data-testid="top-priorities">
        <h3 className="font-display font-bold mb-4">Top Priorities</h3>
        <div className="space-y-2">
          {(s.top_priorities || []).map((p, i) => (
            <div key={i} className="flex items-center gap-3 rounded-xl border border-white/10 p-3">
              <SeverityBadge severity={p.severity} />
              <div className="min-w-0 flex-1"><p className="font-medium truncate">{p.issue}</p><p className="osq-muted text-xs truncate">{p.category} · {p.url}</p></div>
              <PriorityBadge priority={p.priority} />
            </div>
          ))}
        </div>
      </div>

      {s.quick_wins?.length > 0 && (
        <div className="osq-card rounded-2xl p-6">
          <h3 className="font-display font-bold mb-4 flex items-center gap-2"><Lightbulb className="h-5 w-5 text-[#34E3A6]" /> Quick Wins</h3>
          <div className="space-y-2">
            {s.quick_wins.map((w, i) => (
              <div key={i} className="flex items-center gap-3 text-sm"><CheckCircle2 className="h-4 w-4 text-[#34E3A6] shrink-0" /><span className="flex-1">{w.issue}</span><span className="osq-muted text-xs truncate max-w-[220px]">{w.url}</span></div>
            ))}
          </div>
        </div>
      )}

      {catStrats.length > 0 && (
        <div className="space-y-3">
          <h3 className="text-lg font-display font-bold">By Category</h3>
          {catStrats.map(([k, cs]) => (
            <Accordion key={k} title={CATEGORY_META[k]?.label || k} count={cs.actions.length}>
              <p className="osq-muted text-sm mb-3">{cs.summary}</p>
              <div className="space-y-2">
                {cs.actions.map((a, i) => (
                  <div key={i} className="rounded-xl border border-white/10 p-3">
                    <div className="flex items-center justify-between gap-2"><span className="font-medium text-sm">{a.action}</span><span className="text-xs osq-muted">{a.occurrences}×</span></div>
                    {a.example_urls?.length > 0 && <p className="osq-muted text-xs mt-1 truncate">e.g. {a.example_urls[0]}</p>}
                  </div>
                ))}
              </div>
            </Accordion>
          ))}
        </div>
      )}
    </div>
  );
};

const TodaysPriorities = ({ focus }) => (
  <div className="space-y-3" data-testid="todays-priorities">
    {(focus || []).length === 0 ? <p className="osq-muted text-sm">No pressing actions right now.</p> : focus.map((f, i) => (
      <div key={i} className="osq-card rounded-2xl p-5">
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0"><p className="font-semibold">{f.issue}</p>
            <a href={f.affected_url} target="_blank" rel="noreferrer" className="text-xs text-[#22D3EE] hover:underline break-all">{f.affected_url}</a></div>
          <PriorityBadge priority={f.priority} />
        </div>
        <p className="text-sm mt-2">{f.suggested_fix}</p>
        {f.why_it_matters && <p className="text-xs osq-muted mt-1">Why: {f.why_it_matters}</p>}
        <div className="flex gap-3 mt-2 text-xs osq-muted"><span>Impact: <b className="text-white">{f.impact}</b></span><span>Effort: <b className="text-white">{f.effort}</b></span></div>
      </div>
    ))}
  </div>
);

const Roadmap = ({ roadmap }) => {
  const cols = [
    ["Days 1–30 · Foundation", roadmap?.days_1_30_foundation || []],
    ["Days 31–60 · Authority", roadmap?.days_31_60_authority || []],
    ["Days 61–90 · Growth", roadmap?.days_61_90_growth || []],
  ];
  return (
    <div className="grid md:grid-cols-3 gap-4" data-testid="roadmap">
      {cols.map(([title, tasks]) => (
        <div key={title} className="osq-card rounded-2xl p-5">
          <h3 className="font-display font-bold mb-3">{title}</h3>
          {tasks.length === 0 ? <p className="osq-muted text-sm">Nothing scheduled here.</p> : (
            <div className="space-y-2">
              {tasks.map((t, i) => (
                <div key={i} className="rounded-xl border border-white/10 p-3">
                  <p className="text-sm font-medium">{t.task}</p>
                  <p className="osq-muted text-xs mt-1">{t.category}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      ))}
    </div>
  );
};

// ============================== CONTENT STRATEGY ==============================
export const ContentStrategy = () => {
  const TABS = ["Overview", "Content Gaps", "Topic Map", "Topic Opportunities", "Question Opportunities", "Existing Content"];
  const [tab, setTab] = useTabs(TABS);
  const { loading, audit } = useLatestAudit();
  const [cs, setCs] = useState(null);
  const [busy, setBusy] = useState(false);
  const analyzed = audit && (audit.analyzed || audit.analysis);
  const intel = audit?.intelligence || {};

  useEffect(() => { if (audit?.content_strategy?.content_health_summary) setCs(audit.content_strategy); }, [audit]);

  const generate = async () => {
    if (!audit) return;
    setBusy(true);
    try { setCs(await api.genContentStrategy(audit.id)); } catch (e) { /* noop */ } finally { setBusy(false); }
  };

  if (loading) return <OsqLoader />;

  return (
    <div>
      <PageHeader
        title={<span className="flex items-center"><FileText className="h-6 w-6 text-[#34E3A6] mr-2" /> Content Strategy</span>}
        subtitle="Discover what to improve and what to create"
        right={analyzed ? <GenerateCta label={cs ? "Regenerate" : "Generate My Content Strategy"} onClick={generate} busy={busy} regenerate={!!cs} /> : null}
      />
      {!analyzed ? <AnalysisPrompt title="Run an audit to build your content strategy" description="Content gaps, topic map, question opportunities and pages to create are derived from your real crawl and topic analysis." />
        : !cs ? (
          <div className="osq-card rounded-2xl p-10 md:p-14 text-center flex flex-col items-center">
            <span className="flex h-14 w-14 items-center justify-center rounded-2xl bg-[#34E3A6]/12 border border-[#34E3A6]/25 mb-5"><FileText className="h-7 w-7 text-[#34E3A6]" /></span>
            <h3 className="text-xl font-display font-bold">Generate your content strategy</h3>
            <p className="mt-2 osq-muted max-w-md">We'll map your topics, surface content gaps and question opportunities, and suggest pages to improve or create.</p>
            <div className="mt-6"><GenerateCta label="Generate My Content Strategy" onClick={generate} busy={busy} /></div>
          </div>
        ) : (
          <>
            <SubNav tabs={TABS} active={tab} onChange={setTab} />
            {tab === "Overview" && <ContentOverview cs={cs} />}
            {tab === "Content Gaps" && <ContentGaps cs={cs} />}
            {tab === "Topic Map" && <TopicMapView cs={cs} ownership={intel.topic_ownership || []} />}
            {tab === "Topic Opportunities" && <TopicOpportunities cs={cs} />}
            {tab === "Question Opportunities" && <QuestionOpportunities cs={cs} />}
            {tab === "Existing Content" && <ExistingContent primary={intel.primary_topics || {}} />}
            <p className="text-xs osq-muted mt-6">{cs.disclaimer}</p>
          </>
        )}
    </div>
  );
};

const ContentOverview = ({ cs }) => {
  const sj = cs.search_journey || {};
  const themes = cs.keyword_intelligence?.themes || [];
  return (
    <div className="space-y-6" data-testid="content-overview">
      <div className="osq-card rounded-2xl p-6"><p>{cs.content_health_summary}</p></div>
      <div className="grid lg:grid-cols-2 gap-6">
        <div className="osq-card rounded-2xl p-6"><h3 className="font-display font-bold mb-3">Strong Topics</h3>
          {cs.strong_topics?.length ? <Chips items={cs.strong_topics} /> : <p className="osq-muted text-sm">No standout topics yet.</p>}</div>
        <div className="osq-card rounded-2xl p-6"><h3 className="font-display font-bold mb-3">Weak Topics</h3>
          {cs.weak_topics?.length ? <Chips items={cs.weak_topics} color="#fbbf24" /> : <p className="osq-muted text-sm">—</p>}</div>
      </div>
      <div className="osq-card rounded-2xl p-6">
        <h3 className="font-display font-bold mb-4">Search Journey Coverage</h3>
        <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
          {Object.entries(sj.coverage || {}).map(([stage, n]) => (
            <div key={stage} className="rounded-xl border border-white/10 p-3 text-center"><p className="text-2xl font-display font-bold">{n}</p><p className="osq-muted text-xs mt-1">{stage}</p></div>
          ))}
        </div>
        {sj.missing_stages?.length > 0 && <p className="text-xs text-amber-400 mt-3">Missing coverage: {sj.missing_stages.join(", ")}</p>}
      </div>
      {themes.length > 0 && (
        <div className="osq-card rounded-2xl p-6">
          <h3 className="font-display font-bold mb-2">Content Themes</h3>
          <p className="osq-muted text-xs mb-4">{cs.keyword_intelligence?.note}</p>
          <div className="flex flex-wrap gap-2">
            {themes.map((t, i) => <span key={i} className="text-xs px-3 py-1 rounded-full bg-white/5 border border-white/10">{t.term} <b className="text-[#34E3A6]">{t.prominence}</b></span>)}
          </div>
        </div>
      )}
    </div>
  );
};

const ContentGaps = ({ cs }) => {
  const gaps = cs.pages_to_improve || cs.content_gaps || [];
  return (
    <div className="space-y-3" data-testid="content-gaps">
      {gaps.length === 0 ? <div className="osq-card rounded-2xl p-10 text-center osq-muted">No content gaps found — your pages have solid depth.</div>
        : gaps.map((g, i) => (
          <div key={i} className="osq-card rounded-2xl p-5">
            <div className="flex items-center gap-2 mb-1"><FileText className="h-4 w-4 text-[#34E3A6]" /><span className="font-medium">{g.issue}</span></div>
            <a href={g.url} target="_blank" rel="noreferrer" className="text-xs text-[#22D3EE] hover:underline break-all">{g.url}</a>
            <EvidenceList evidence={g.evidence} />
          </div>
        ))}
    </div>
  );
};

const TopicMapView = ({ cs, ownership }) => {
  const tm = cs.topic_map || {};
  return (
    <div className="space-y-6" data-testid="topic-map">
      <div className="osq-card rounded-2xl p-6">
        <p className="osq-muted text-xs">Main topic</p>
        <p className="text-xl font-display font-bold flex items-center gap-2"><Map className="h-5 w-5 text-[#34E3A6]" /> {tm.main_topic || "—"}</p>
      </div>
      <div>
        <h3 className="text-lg font-display font-bold mb-3">Topic Ownership</h3>
        {ownership.length === 0 ? <p className="osq-muted text-sm">No topic clusters detected.</p> : (
          <div className="grid md:grid-cols-2 gap-4">
            {ownership.map((t, i) => (
              <div key={i} className="osq-card rounded-2xl p-5">
                <div className="flex items-center justify-between gap-2 mb-2"><p className="font-semibold truncate">{t.topic}</p><span className="text-sm font-display font-bold" style={{ color: band(t.coverage_score).color }}>{t.coverage_score}</span></div>
                <div className="h-1.5 rounded-full bg-white/8 overflow-hidden mb-3"><div className="h-full rounded-full" style={{ width: `${t.coverage_score}%`, background: band(t.coverage_score).color }} /></div>
                <div className="flex gap-4 text-xs osq-muted">
                  <span>{t.relevant_page_count} pages</span><span>{t.questions_answered} Q&A</span><span>{t.internal_connections} links</span>
                </div>
                {t.missing_areas?.length > 0 && <p className="text-xs text-amber-400 mt-2">Needs: {t.missing_areas.join(", ")}</p>}
              </div>
            ))}
          </div>
        )}
      </div>
      {tm.missing_areas?.length > 0 && (
        <div className="osq-card rounded-2xl p-6"><h3 className="font-display font-bold mb-3">Site-wide gaps</h3><Chips items={tm.missing_areas} color="#fbbf24" /></div>
      )}
    </div>
  );
};

const TopicOpportunities = ({ cs }) => {
  const missing = cs.missing_topics || [];
  const create = cs.pages_to_create || [];
  return (
    <div className="space-y-6" data-testid="topic-opportunities">
      <div>
        <h3 className="text-lg font-display font-bold mb-3">Under-covered Topics</h3>
        {missing.length === 0 ? <p className="osq-muted text-sm">No under-covered topics.</p> : (
          <div className="grid md:grid-cols-2 gap-4">
            {missing.map((m, i) => (
              <div key={i} className="osq-card rounded-2xl p-5">
                <div className="flex items-center justify-between gap-2"><p className="font-semibold truncate">{m.topic}</p><span className="text-sm font-display font-bold" style={{ color: band(m.coverage_score).color }}>{m.coverage_score}</span></div>
                {m.missing?.length > 0 && <p className="text-xs text-amber-400 mt-2">{m.missing.join(", ")}</p>}
              </div>
            ))}
          </div>
        )}
      </div>
      <div>
        <h3 className="text-lg font-display font-bold mb-3">Suggested New Pages</h3>
        {create.length === 0 ? <p className="osq-muted text-sm">Nothing to create right now.</p> : (
          <div className="space-y-2">
            {create.map((p, i) => (
              <div key={i} className="osq-card rounded-2xl p-4"><p className="font-medium">{p.suggested_topic}</p><p className="osq-muted text-xs mt-1">{p.reason}</p></div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

const QuestionOpportunities = ({ cs }) => {
  const qs = cs.question_opportunities || [];
  return (
    <div className="space-y-2" data-testid="question-opportunities">
      {qs.length === 0 ? <div className="osq-card rounded-2xl p-10 text-center osq-muted">No question opportunities detected in your content.</div>
        : qs.map((q, i) => (
          <div key={i} className="osq-card rounded-2xl p-4 flex items-center gap-3"><HelpCircle className="h-4 w-4 text-[#34E3A6] shrink-0" /><span>{q.question}</span></div>
        ))}
    </div>
  );
};

const ExistingContent = ({ primary }) => {
  const rows = Object.entries(primary);
  return (
    <div className="osq-card rounded-2xl overflow-hidden" data-testid="existing-content">
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead><tr className="text-left osq-muted border-b" style={{ borderColor: "var(--osq-border)" }}>
            <th className="px-4 py-3 font-medium">Page</th><th className="px-4 py-3 font-medium">Primary Topic</th>
            <th className="px-4 py-3 font-medium">Intent</th><th className="px-4 py-3 font-medium">Type</th>
            <th className="px-4 py-3 font-medium">Words</th><th className="px-4 py-3 font-medium">Confidence</th>
          </tr></thead>
          <tbody>
            {rows.length === 0 ? <tr><td colSpan={6} className="px-4 py-8 text-center osq-muted">No content analyzed.</td></tr>
              : rows.map(([url, m]) => (
                <tr key={url} className="border-b" style={{ borderColor: "var(--osq-border)" }}>
                  <td className="px-4 py-3 max-w-xs"><span className="truncate block osq-muted" title={url}>{url}</span></td>
                  <td className="px-4 py-3">{m.detected_primary_topic}</td>
                  <td className="px-4 py-3">{m.intent}</td>
                  <td className="px-4 py-3">{m.content_type}</td>
                  <td className="px-4 py-3">{m.word_count ?? "—"}</td>
                  <td className="px-4 py-3">{m.confidence}%</td>
                </tr>
              ))}
          </tbody>
        </table>
      </div>
    </div>
  );
};

// ============================== UNCHANGED (future modules) ==============================
export const CompetitorResearch = () => {
  const TABS = ["Overview", "Competitor Comparison", "Content Gaps", "Topic Gaps", "AEO/GEO Gaps"];
  const [tab, setTab] = useTabs(TABS);
  return (
    <div>
      <PageHeader title={<span className="flex items-center"><Users className="h-6 w-6 text-[#34E3A6] mr-2" /> Competitor Research</span>}
        subtitle="Compare your website with competitors" />
      <div className="rounded-xl p-3 mb-4 border border-white/10 bg-white/[0.03] text-xs osq-muted flex items-start gap-2">
        <Info className="h-4 w-4 mt-0.5 shrink-0 text-[#22D3EE]" />
        OmniSearchIQ compares crawlable public website content, topic coverage and structure only. It never uses competitor analytics, traffic estimates, rankings, backlinks or search volumes.
      </div>
      <SubNav tabs={TABS} active={tab} onChange={setTab} />
      <FutureState title={`${tab} will appear here`}
        description="Add up to 3 competitor domains and OmniSearchIQ compares public crawl-derived topic, content, AEO/GEO, entity and schema structure. This module is coming next." />
    </div>
  );
};

export const ProgressView = () => (
  <div>
    <PageHeader title={<span className="flex items-center"><TrendingUp className="h-6 w-6 text-[#34E3A6] mr-2" /> Progress</span>}
      subtitle="See what improved between audits" />
    <FutureState title="Progress will appear after your second audit"
      description="Once you have more than one audit, you'll see Search Presence and health-category changes, issues Fixed / New / Recurring, and an immutable audit-history timeline. No history is fabricated." />
  </div>
);

export const ReportsView = () => (
  <div>
    <PageHeader title={<span className="flex items-center"><Download className="h-6 w-6 text-[#34E3A6] mr-2" /> Reports</span>}
      subtitle="Download and share your analysis" />
    <FutureState title="Reports are coming soon"
      description="Full Website Audit, Executive Summary, SEO Strategy, Content Strategy, Progress and Issue exports (PDF / CSV / XLSX) will be generated from your real audit data." />
  </div>
);

export const AccountView = () => {
  const { user, logout } = useAuth();
  const { mode, setMode } = useTheme();
  const [site, setSite] = useState(null);
  const [pwMsg, setPwMsg] = useState("");
  useEffect(() => { api.listWebsites().then((w) => setSite((w || [])[0])).catch(() => {}); }, []);
  useEffect(() => {
    const h = window.location.hash?.replace("#", "");
    if (h) { const el = document.getElementById(h); if (el) setTimeout(() => el.scrollIntoView({ behavior: "smooth", block: "start" }), 120); }
  }, []);
  const sendReset = async () => {
    setPwMsg("");
    try { await api.forgotPassword(user?.email); setPwMsg("We've sent password reset instructions to your email."); }
    catch { setPwMsg("Could not start password reset. Please try again."); }
  };
  return (
    <div>
      <PageHeader title={<span className="flex items-center"><UserIcon className="h-6 w-6 text-[#34E3A6] mr-2" /> Account Settings</span>} subtitle="Profile, websites, plan & billing, security and preferences" />
      <div className="grid md:grid-cols-2 gap-4">
        <div id="profile" className="osq-card rounded-2xl p-6 scroll-mt-24" data-testid="account-profile">
          <p className="font-semibold mb-3">Profile</p>
          <p className="text-sm osq-muted">Name</p><p className="font-medium">{user?.name}</p>
          <p className="text-sm osq-muted mt-3">Email</p><p className="font-medium">{user?.email}</p>
        </div>
        <div id="websites" className="osq-card rounded-2xl p-6 scroll-mt-24" data-testid="account-websites">
          <p className="font-semibold mb-3">Websites</p>
          {site ? (<><p className="font-medium">{site.business_name}</p><p className="osq-muted text-sm">{site.url}</p>
            <p className="text-sm osq-muted mt-3">Industry</p><p>{site.industry || "—"}</p></>) : <p className="osq-muted text-sm">No website yet.</p>}
        </div>
        <div id="billing" className="osq-card rounded-2xl p-6 scroll-mt-24" data-testid="account-billing">
          <p className="font-semibold mb-3">Plan & Billing</p>
          <p className="text-sm">Current plan: <b className="capitalize text-[#34E3A6]">{user?.access_tier === "full" ? "Full Access" : "Free"}</b></p>
          <p className="osq-muted text-xs mt-2">Plan management and billing arrive in a later phase.</p>
        </div>
        <div id="security" className="osq-card rounded-2xl p-6 scroll-mt-24" data-testid="account-security">
          <p className="font-semibold mb-3">Security</p>
          <p className="text-sm osq-muted">Password</p>
          <button onClick={sendReset} className="mt-2 text-sm px-4 py-2 rounded-lg osq-card osq-muted hover:text-[#34E3A6]" data-testid="change-password-btn">Change password</button>
          {pwMsg && <p className="text-xs text-[#34E3A6] mt-2" data-testid="pw-reset-msg">{pwMsg}</p>}
        </div>
        <div id="preferences" className="osq-card rounded-2xl p-6 scroll-mt-24" data-testid="account-preferences">
          <p className="font-semibold mb-3">Preferences</p>
          <p className="text-sm osq-muted mb-1">Theme</p>
          <div className="flex gap-2">
            {["light", "dark", "system"].map((m) => (
              <button key={m} onClick={() => setMode(m)} className={`px-4 py-2 rounded-lg text-sm capitalize transition-colors ${mode === m ? "bg-[#34E3A6] text-[#04120C]" : "osq-card osq-muted hover:text-[#34E3A6]"}`}>{m}</button>
            ))}
          </div>
          <button onClick={logout} className="mt-6 text-sm text-red-400 hover:text-red-300" data-testid="account-logout">Log out</button>
        </div>
      </div>
    </div>
  );
};
