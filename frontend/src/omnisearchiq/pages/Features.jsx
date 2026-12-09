import React, { useState, useEffect } from "react";
import {
  FileText, Users, Target, TrendingUp, Download, User as UserIcon, Info,
  Loader2, Sparkles, RotateCw, ExternalLink, CheckCircle2, ChevronDown, ChevronRight,
  Lightbulb, HelpCircle, Map, Globe, CreditCard, ShieldCheck, Settings,
  ArrowUpRight, ArrowDownRight, Minus, Star, Search as SearchIcon,
} from "lucide-react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import { api } from "../lib/api";
import client from "../lib/api";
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

const Chips = ({ items, color = "#00D5F4" }) => (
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
        title={<span className="flex items-center"><Target className="h-6 w-6 text-[#00D5F4] mr-2" /> SEO Strategy</span>}
        subtitle="Your prioritized growth plan — built from real audit findings"
        right={analyzed ? <GenerateCta label={strat ? "Regenerate" : "Generate My SEO Strategy"} onClick={generate} busy={busy} regenerate={!!strat} /> : null}
      />
      {!analyzed ? <AnalysisPrompt title="Run an audit to build your SEO strategy" description="Your executive summary, priorities, quick wins and 90-day roadmap are derived entirely from your real audit findings." />
        : !strat ? (
          <div className="osq-card rounded-2xl p-10 md:p-14 text-center flex flex-col items-center">
            <span className="flex h-14 w-14 items-center justify-center rounded-2xl bg-[#00D5F4]/12 border border-[#00D5F4]/25 mb-5"><Target className="h-7 w-7 text-[#00D5F4]" /></span>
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
          <h3 className="font-display font-bold mb-4 flex items-center gap-2"><Lightbulb className="h-5 w-5 text-[#00D5F4]" /> Quick Wins</h3>
          <div className="space-y-2">
            {s.quick_wins.map((w, i) => (
              <div key={i} className="flex items-center gap-3 text-sm"><CheckCircle2 className="h-4 w-4 text-[#00D5F4] shrink-0" /><span className="flex-1">{w.issue}</span><span className="osq-muted text-xs truncate max-w-[220px]">{w.url}</span></div>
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
            <a href={f.affected_url} target="_blank" rel="noreferrer" className="text-xs text-[#8256F5] hover:underline break-all">{f.affected_url}</a></div>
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
        title={<span className="flex items-center"><FileText className="h-6 w-6 text-[#00D5F4] mr-2" /> Content Strategy</span>}
        subtitle="Discover what to improve and what to create"
        right={analyzed ? <GenerateCta label={cs ? "Regenerate" : "Generate My Content Strategy"} onClick={generate} busy={busy} regenerate={!!cs} /> : null}
      />
      {!analyzed ? <AnalysisPrompt title="Run an audit to build your content strategy" description="Content gaps, topic map, question opportunities and pages to create are derived from your real crawl and topic analysis." />
        : !cs ? (
          <div className="osq-card rounded-2xl p-10 md:p-14 text-center flex flex-col items-center">
            <span className="flex h-14 w-14 items-center justify-center rounded-2xl bg-[#00D5F4]/12 border border-[#00D5F4]/25 mb-5"><FileText className="h-7 w-7 text-[#00D5F4]" /></span>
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
            {themes.map((t, i) => <span key={i} className="text-xs px-3 py-1 rounded-full bg-white/5 border border-white/10">{t.term} <b className="text-[#00D5F4]">{t.prominence}</b></span>)}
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
            <div className="flex items-center gap-2 mb-1"><FileText className="h-4 w-4 text-[#00D5F4]" /><span className="font-medium">{g.issue}</span></div>
            <a href={g.url} target="_blank" rel="noreferrer" className="text-xs text-[#8256F5] hover:underline break-all">{g.url}</a>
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
        <p className="text-xl font-display font-bold flex items-center gap-2"><Map className="h-5 w-5 text-[#00D5F4]" /> {tm.main_topic || "—"}</p>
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
          <div key={i} className="osq-card rounded-2xl p-4 flex items-center gap-3"><HelpCircle className="h-4 w-4 text-[#00D5F4] shrink-0" /><span>{q.question}</span></div>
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
      <PageHeader title={<span className="flex items-center"><Users className="h-6 w-6 text-[#00D5F4] mr-2" /> Competitor Research</span>}
        subtitle="Compare your website with competitors" />
      <div className="rounded-xl p-3 mb-4 border border-white/10 bg-white/[0.03] text-xs osq-muted flex items-start gap-2">
        <Info className="h-4 w-4 mt-0.5 shrink-0 text-[#8256F5]" />
        OmniSearchIQ compares crawlable public website content, topic coverage and structure only. It never uses competitor analytics, traffic estimates, rankings, backlinks or search volumes.
      </div>
      <SubNav tabs={TABS} active={tab} onChange={setTab} />
      <FutureState title={`${tab} will appear here`}
        description="Add up to 3 competitor domains and OmniSearchIQ compares public crawl-derived topic, content, AEO/GEO, entity and schema structure. This module is coming next." />
    </div>
  );
};

const TrendPill = ({ change, suffix = "" }) => {
  if (change === null || change === undefined) return <span className="text-xs osq-muted">—</span>;
  const up = change > 0, flat = change === 0;
  const Icon = flat ? Minus : up ? ArrowUpRight : ArrowDownRight;
  const cls = flat ? "osq-muted" : up ? "text-[#00D5F4]" : "text-rose-400";
  return <span className={`text-xs font-semibold inline-flex items-center gap-0.5 ${cls}`}><Icon className="h-3.5 w-3.5" />{up ? "+" : ""}{change}{suffix}</span>;
};

const WebsitePicker = ({ websites, value, onChange, allowAll }) => (
  <select value={value} onChange={(e) => onChange(e.target.value)} data-testid="website-selector"
    className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm">
    {allowAll && <option value="">All Websites</option>}
    {websites.map((w) => <option key={w.id} value={w.id}>{w.business_name || w.url}</option>)}
  </select>
);

const HistoryChart = ({ points }) => {
  if (!points || points.length < 2) return null;
  const w = 640, h = 160, pad = 24;
  const xs = points.map((_, i) => pad + i * (w - 2 * pad) / (points.length - 1));
  const ys = points.map((p) => h - pad - (Math.max(0, Math.min(100, p.score)) / 100) * (h - 2 * pad));
  const path = xs.map((x, i) => `${i ? "L" : "M"}${x.toFixed(1)},${ys[i].toFixed(1)}`).join(" ");
  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="w-full" data-testid="progress-chart">
      {[0, 25, 50, 75, 100].map((g) => { const y = h - pad - (g / 100) * (h - 2 * pad); return <line key={g} x1={pad} y1={y} x2={w - pad} y2={y} stroke="var(--osq-border)" strokeWidth="1" />; })}
      <path d={path} fill="none" stroke="#00D5F4" strokeWidth="2.5" />
      {xs.map((x, i) => <circle key={i} cx={x} cy={ys[i]} r="4" fill="#00D5F4"><title>{`${points[i].score} · ${points[i].status} · ${new Date(points[i].date).toLocaleDateString()}`}</title></circle>)}
    </svg>
  );
};

export const ProgressView = () => {
  const navigate = useNavigate();
  const [websites, setWebsites] = useState([]);
  const [wid, setWid] = useState("");
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [range, setRange] = useState("All Time");

  useEffect(() => { api.listWebsites().then((ws) => { setWebsites(ws || []); const p = (ws || []).find((w) => w.is_primary) || (ws || [])[0]; if (p) setWid(p.id); else setLoading(false); }).catch(() => setLoading(false)); }, []);
  useEffect(() => { if (!wid) return; setLoading(true); api.progress(wid).then(setData).catch(() => setData(null)).finally(() => setLoading(false)); }, [wid]);

  const cutoff = { "30 Days": 30, "90 Days": 90, "6 Months": 182, "1 Year": 365, "All Time": null };
  const historyFiltered = (data?.history || []).filter((h) => { const d = cutoff[range]; if (!d) return true; return (Date.now() - new Date(h.date).getTime()) / 86400000 <= d; });

  return (
    <div data-testid="progress-view">
      <PageHeader title={<span className="flex items-center"><TrendingUp className="h-6 w-6 text-[#00D5F4] mr-2" /> Progress</span>}
        subtitle="Track how your search presence changes over time." />
      {websites.length === 0 ? (
        <FutureState title="No website yet" description="Add and analyze a website to start tracking your search presence." />
      ) : (
        <>
          <div className="flex items-center justify-between gap-3 flex-wrap mb-6">
            <WebsitePicker websites={websites} value={wid} onChange={setWid} />
            <button onClick={() => navigate("/app/audit")} className="btn-primary text-sm" data-testid="reanalyze-btn"><RotateCw className="h-4 w-4" /> Re-analyze Website</button>
          </div>

          {loading ? <div className="flex justify-center py-16"><Loader2 className="h-6 w-6 animate-spin text-[#00D5F4]" /></div> :
            !data?.has_data ? <FutureState title="No analysis yet" description={data?.message || "Run a Website Audit to start tracking your search presence."} /> : (
            <div className="space-y-6">
              <div className="osq-card rounded-2xl p-6 flex flex-col md:flex-row gap-6 items-center md:items-stretch">
                <div className="flex flex-col items-center justify-center shrink-0">
                  <ScoreDonut value={data.summary.current} status={data.summary.score_status} />
                  <p className="text-xs mt-2 font-semibold" style={{ color: band(data.summary.current || 0).color }}>{data.summary.score_label}</p>
                </div>
                <div className="flex-1 grid sm:grid-cols-2 gap-x-6 gap-y-3 self-center">
                  <div><p className="text-[11px] osq-muted uppercase tracking-wide">Search presence</p><p className="text-2xl font-display font-extrabold flex items-center gap-2" data-testid="progress-current-score">{data.summary.current}<TrendPill change={data.comparable ? data.summary.change : null} /></p>{!data.comparable && <p className="text-[11px] osq-muted mt-0.5">Not enough comparable history yet.</p>}</div>
                  <div><p className="text-[11px] osq-muted uppercase tracking-wide">Status</p><p className="font-medium">{data.summary.score_status}</p></div>
                  <div><p className="text-[11px] osq-muted uppercase tracking-wide">Analysis coverage</p><p className="font-medium">{Math.round((data.summary.analysis_coverage || 0) * 100)}% · {data.summary.confidence}</p></div>
                  <div><p className="text-[11px] osq-muted uppercase tracking-wide">Pages analyzed</p><p className="font-medium">{data.summary.pages_analyzed ?? "—"}</p></div>
                  <div><p className="text-[11px] osq-muted uppercase tracking-wide">Last analyzed</p><p className="font-medium">{data.summary.last_analyzed ? new Date(data.summary.last_analyzed).toLocaleDateString() : "—"}</p></div>
                  <div><p className="text-[11px] osq-muted uppercase tracking-wide">Snapshots</p><p className="font-medium">{data.summary.snapshots}</p></div>
                </div>
              </div>

              <div className="osq-card rounded-2xl p-6" data-testid="progress-history">
                <div className="flex items-center justify-between mb-4 gap-3 flex-wrap">
                  <p className="font-display font-bold">Search Presence History</p>
                  <div className="flex gap-1">{Object.keys(cutoff).map((r) => <button key={r} onClick={() => setRange(r)} className={`text-xs px-2.5 py-1 rounded-full ${range === r ? "bg-[#00D5F4] text-[#081225]" : "osq-muted hover:text-white"}`}>{r}</button>)}</div>
                </div>
                {historyFiltered.length < 2 ? <p className="osq-muted text-sm py-8 text-center">Run another website analysis to start tracking progress.</p> : <HistoryChart points={historyFiltered} />}
              </div>

              <div className="osq-card rounded-2xl p-6" data-testid="progress-categories">
                <p className="font-display font-bold mb-4">Category Progress</p>
                {!data.comparable && <p className="osq-muted text-xs mb-3">Showing current health. Not enough comparable analysis history yet to show change.</p>}
                <div className="grid sm:grid-cols-2 gap-2">
                  {data.categories.map((c) => (
                    <div key={c.category} className="flex items-center justify-between rounded-xl border border-white/8 bg-white/[0.02] px-3 py-2">
                      <span className="text-sm">{c.category}</span>
                      <span className="flex items-center gap-3">
                        <span className="text-sm font-semibold" style={{ color: c.current != null ? band(c.current).color : "var(--osq-muted)" }}>{c.current != null ? c.current : "—"}</span>
                        {data.comparable && <TrendPill change={c.change} />}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              {data.what_changed && (
                <div className="grid md:grid-cols-2 gap-4" data-testid="progress-what-changed">
                  <div className="osq-card rounded-2xl p-6"><p className="font-display font-bold mb-3 text-[#00D5F4]">Improved</p>{data.what_changed.improved.length ? data.what_changed.improved.map((c, i) => <p key={i} className="text-sm flex justify-between py-1"><span>{c.category}</span><TrendPill change={c.change} /></p>) : <p className="osq-muted text-sm">No category improved since the last analysis.</p>}</div>
                  <div className="osq-card rounded-2xl p-6"><p className="font-display font-bold mb-3 text-rose-400">Declined</p>{data.what_changed.declined.length ? data.what_changed.declined.map((c, i) => <p key={i} className="text-sm flex justify-between py-1"><span>{c.category}</span><TrendPill change={c.change} /></p>) : <p className="osq-muted text-sm">No category declined since the last analysis.</p>}</div>
                </div>
              )}

              <div className="osq-card rounded-2xl p-6" data-testid="progress-fix-verification">
                <p className="font-display font-bold mb-2">Issue Verification</p>
                {data.comparable ? (
                  <p className="osq-muted text-sm">Issues are marked <b className="text-[#00D5F4]">Fixed</b> only when a later analysis verifies they are gone. Category-level changes are shown in "What Changed" above.</p>
                ) : (
                  <p className="osq-muted text-sm">Not enough comparable analysis history yet to verify fixes. Re-analyze this website to confirm which issues have been resolved.</p>
                )}
              </div>

              <div className="osq-card rounded-2xl p-6" data-testid="progress-priorities">                <p className="font-display font-bold mb-4">Current Priorities</p>
                {(data.priorities || []).length === 0 ? <p className="osq-muted text-sm">No outstanding priorities from the latest analysis.</p> : (
                  <div className="space-y-2">{data.priorities.map((p, i) => (
                    <div key={i} className="flex items-start gap-3 rounded-xl border border-white/8 bg-white/[0.02] p-3">
                      <PriorityBadge priority={p.priority_band} />
                      <div className="min-w-0"><p className="text-sm font-medium">{p.title}</p><p className="osq-muted text-xs">{p.category} · {p.effort} effort · {p.recommended_action}</p></div>
                    </div>
                  ))}</div>
                )}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
};

const REPORT_TYPE_ICON = { audit: SearchIcon, seo: Target, one_step: Sparkles, single_page: FileText, content: FileText, competitor: Users };

export const ReportsView = () => {
  const navigate = useNavigate();
  const [websites, setWebsites] = useState([]);
  const [wid, setWid] = useState("");
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [typeFilter, setTypeFilter] = useState("All");
  const [q, setQ] = useState("");
  const [dl, setDl] = useState("");

  useEffect(() => { api.listWebsites().then((ws) => setWebsites(ws || [])).catch(() => {}); }, []);
  useEffect(() => { setLoading(true); api.reports(wid || undefined).then(setData).catch(() => setData(null)).finally(() => setLoading(false)); }, [wid]);

  const doExport = async (r, fmt) => {
    setDl(`${r.id}-${fmt}`);
    try {
      let blob;
      if (r.type_key === "competitor") blob = (await client.get(`/v2/competitor-research/${r.id}/export.pdf`, { responseType: "blob" })).data;
      else blob = await api.exportSeoStrategy(r.id, fmt);
      const u = window.URL.createObjectURL(blob); const a = document.createElement("a");
      a.href = u; a.download = `${(r.name || "report").replace(/[^a-z0-9]/gi, "-")}.${fmt}`;
      document.body.appendChild(a); a.click(); a.remove(); window.URL.revokeObjectURL(u);
    } catch { /* noop */ } finally { setDl(""); }
  };

  const types = ["All", ...Array.from(new Set((data?.reports || []).map((r) => r.type)))];
  const filtered = (data?.reports || []).filter((r) => (typeFilter === "All" || r.type === typeFilter) && (!q || (r.name || "").toLowerCase().includes(q.toLowerCase()) || (r.website_domain || "").toLowerCase().includes(q.toLowerCase())));

  return (
    <div data-testid="reports-view">
      <PageHeader title={<span className="flex items-center"><Download className="h-6 w-6 text-[#00D5F4] mr-2" /> Reports</span>}
        subtitle="Access and export your search intelligence reports." />
      {loading ? <div className="flex justify-center py-16"><Loader2 className="h-6 w-6 animate-spin text-[#00D5F4]" /></div> :
        (data?.total || 0) === 0 ? (
        <FutureState title="No reports yet" description="Run a Website Audit or create an SEO Strategy to generate your first report." />
      ) : (
        <>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mb-6">
            {Object.entries(data.counts).slice(0, 4).map(([k, v]) => (
              <div key={k} className="osq-card rounded-2xl p-4"><p className="text-2xl font-display font-extrabold text-[#00D5F4]">{v}</p><p className="text-xs osq-muted mt-1">{k}</p></div>
            ))}
          </div>
          <div className="flex items-center gap-3 flex-wrap mb-4">
            {websites.length > 0 && <WebsitePicker websites={websites} value={wid} onChange={setWid} allowAll />}
            <select value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)} className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" data-testid="report-type-filter">
              {types.map((t) => <option key={t} value={t}>{t}</option>)}
            </select>
            <div className="relative flex-1 min-w-[160px]"><SearchIcon className="h-4 w-4 absolute left-3 top-1/2 -translate-y-1/2 osq-muted" /><input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search reports" className="w-full bg-white/[0.03] border border-white/10 rounded-lg pl-9 pr-3 py-2 text-sm" data-testid="report-search" /></div>
          </div>

          <div className="osq-card rounded-2xl overflow-hidden">
            <div className="hidden md:grid grid-cols-[1.6fr_1fr_0.9fr_0.7fr_1.3fr] gap-3 px-4 py-3 text-[11px] uppercase tracking-wide osq-muted border-b" style={{ borderColor: "var(--osq-border)" }}>
              <span>Report</span><span>Website</span><span>Created</span><span>Score</span><span>Actions</span>
            </div>
            {filtered.map((r) => { const I = REPORT_TYPE_ICON[r.type_key] || FileText; return (
              <div key={r.id} className="grid grid-cols-1 md:grid-cols-[1.6fr_1fr_0.9fr_0.7fr_1.3fr] gap-2 md:gap-3 px-4 py-3 border-b items-center hover:bg-white/[0.02]" style={{ borderColor: "var(--osq-border)" }} data-testid="report-row">
                <div className="flex items-center gap-2 min-w-0"><span className="h-8 w-8 rounded-lg osq-card flex items-center justify-center shrink-0"><I className="h-4 w-4 text-[#00D5F4]" /></span><div className="min-w-0"><p className="text-sm font-medium truncate">{r.name}</p><p className="text-[11px] osq-muted">{r.type}</p></div></div>
                <span className="text-sm osq-muted truncate">{r.website_domain || "—"}</span>
                <span className="text-sm osq-muted">{r.created_at ? new Date(r.created_at).toLocaleDateString() : "—"}</span>
                <span className="text-sm">{r.score != null ? <b style={{ color: band(r.score).color }}>{r.score}</b> : <span className="osq-muted">—</span>}</span>
                <div className="flex items-center gap-2 flex-wrap">
                  <button onClick={() => navigate(r.view_url)} className="text-xs px-2.5 py-1 rounded-lg border border-[#00D5F4]/30 text-[#00D5F4] hover:bg-[#00D5F4]/10 inline-flex items-center gap-1" data-testid="report-view-btn"><ExternalLink className="h-3 w-3" /> View</button>
                  {(r.exports || []).map((fmt) => (
                    <button key={fmt} onClick={() => doExport(r, fmt)} disabled={dl === `${r.id}-${fmt}`} className="text-xs px-2 py-1 rounded-lg osq-card osq-muted hover:text-[#00D5F4] uppercase" data-testid={`report-export-${fmt}`}>{dl === `${r.id}-${fmt}` ? "…" : fmt}</button>
                  ))}
                </div>
              </div>
            ); })}
            {filtered.length === 0 && <p className="px-4 py-8 text-center osq-muted text-sm">No reports match your filters.</p>}
          </div>
        </>
      )}
    </div>
  );
};

export const AccountView = () => {
  const { user, logout, refresh } = useAuth();
  const { mode, setMode } = useTheme();
  const navigate = useNavigate();
  const hashTab = { websites: "Websites", billing: "Plan & Billing", security: "Security", preferences: "Preferences", profile: "Profile" };
  const [tab, setTab] = useState(hashTab[(window.location.hash || "").replace("#", "")] || "Profile");
  const TABS = ["Profile", "Websites", "Security", "Plan & Billing", "Preferences"];

  // Profile state
  const [form, setForm] = useState({ name: user?.name || "", company: user?.company || "", job_role: user?.job_role || "" });
  const [profileMsg, setProfileMsg] = useState("");
  const [savingProfile, setSavingProfile] = useState(false);
  useEffect(() => { setForm({ name: user?.name || "", company: user?.company || "", job_role: user?.job_role || "" }); }, [user]);
  const saveProfile = async () => {
    setSavingProfile(true); setProfileMsg("");
    try { await api.updateProfile(form); await refresh(); setProfileMsg("Profile updated."); }
    catch (e) { setProfileMsg(e?.response?.data?.detail || "Could not update profile."); }
    finally { setSavingProfile(false); }
  };

  // Websites state
  const [websites, setWebsites] = useState([]);
  const [wReports, setWReports] = useState([]);
  const loadWebsites = () => { api.listWebsites().then((w) => setWebsites(w || [])).catch(() => {}); api.reports().then((d) => setWReports((d?.reports || []).filter((r) => r.type_key === "audit"))).catch(() => {}); };
  useEffect(() => { loadWebsites(); }, []);
  const latestAuditFor = (domain) => wReports.filter((r) => r.website_domain === domain).sort((a, b) => (b.created_at || "").localeCompare(a.created_at || ""))[0];
  const setPrimary = async (id) => { try { await api.setPrimaryWebsite(id); loadWebsites(); } catch { /* noop */ } };

  // Security state
  const [pw, setPw] = useState({ current_password: "", new_password: "", confirm: "" });
  const [pwMsg, setPwMsg] = useState(null);
  const [savingPw, setSavingPw] = useState(false);
  const changePw = async () => {
    setPwMsg(null);
    if (pw.new_password !== pw.confirm) { setPwMsg({ ok: false, text: "New passwords do not match." }); return; }
    setSavingPw(true);
    try { await api.changePassword({ current_password: pw.current_password, new_password: pw.new_password }); setPwMsg({ ok: true, text: "Your password has been updated." }); setPw({ current_password: "", new_password: "", confirm: "" }); }
    catch (e) { setPwMsg({ ok: false, text: e?.response?.data?.detail || "Could not change password." }); }
    finally { setSavingPw(false); }
  };

  const input = "w-full bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm";
  const label = "text-xs osq-muted uppercase tracking-wide mb-1 block";

  return (
    <div data-testid="account-view">
      <PageHeader title={<span className="flex items-center"><UserIcon className="h-6 w-6 text-[#00D5F4] mr-2" /> Account Settings</span>} subtitle="Profile, websites, security, plan & billing and preferences" />
      <SubNav tabs={TABS} active={tab} onChange={setTab} />

      {tab === "Profile" && (
        <div className="osq-card rounded-2xl p-6 max-w-2xl" data-testid="account-profile">
          <div className="grid sm:grid-cols-2 gap-4">
            <div><span className={label}>Full name</span><input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className={input} data-testid="profile-name" /></div>
            <div><span className={label}>Email (read-only)</span><input value={user?.email || ""} readOnly disabled className={`${input} opacity-60 cursor-not-allowed`} data-testid="profile-email" /></div>
            <div><span className={label}>Company name</span><input value={form.company} onChange={(e) => setForm({ ...form, company: e.target.value })} className={input} data-testid="profile-company" /></div>
            <div><span className={label}>Job role (optional)</span><input value={form.job_role} onChange={(e) => setForm({ ...form, job_role: e.target.value })} className={input} data-testid="profile-jobrole" /></div>
          </div>
          <div className="grid sm:grid-cols-2 gap-4 mt-4 pt-4 border-t" style={{ borderColor: "var(--osq-border)" }}>
            <div><span className={label}>Account created</span><p className="text-sm">{user?.created_at ? new Date(user.created_at).toLocaleDateString() : "—"}</p></div>
            <div><span className={label}>Current plan</span><p className="text-sm capitalize text-[#00D5F4] font-semibold">{user?.access_tier === "full" ? "Full Access" : "Free"}</p></div>
          </div>
          <div className="flex items-center gap-3 mt-5">
            <button onClick={saveProfile} disabled={savingProfile} className="btn-primary text-sm disabled:opacity-60" data-testid="profile-save-btn">{savingProfile ? <Loader2 className="h-4 w-4 animate-spin" /> : <CheckCircle2 className="h-4 w-4" />} Save changes</button>
            {profileMsg && <span className="text-sm text-[#00D5F4]" data-testid="profile-msg">{profileMsg}</span>}
          </div>
        </div>
      )}

      {tab === "Websites" && (
        <div className="space-y-3" data-testid="account-websites">
          <div className="flex justify-end"><button onClick={() => navigate("/app/audit")} className="btn-primary text-sm" data-testid="add-website-btn"><Globe className="h-4 w-4" /> Add Website</button></div>
          {websites.length === 0 ? <FutureState title="No website yet" description="Add and analyze a website to begin." /> :
            websites.map((w) => { const dom = (w.url || "").replace(/^https?:\/\//, "").replace(/\/$/, ""); const la = latestAuditFor(dom); return (
              <div key={w.id} className="osq-card rounded-2xl p-5 flex flex-col md:flex-row md:items-center gap-3" data-testid="website-row">
                <div className="flex-1 min-w-0">
                  <p className="font-semibold flex items-center gap-2">{w.business_name || w.url}{w.is_primary && <span className="text-[10px] px-2 py-0.5 rounded-full bg-[#00D5F4]/15 text-[#00D5F4] inline-flex items-center gap-1" data-testid="primary-badge"><Star className="h-3 w-3" /> Primary</span>}</p>
                  <p className="osq-muted text-sm truncate">{w.url}</p>
                  <div className="flex flex-wrap gap-x-5 gap-y-1 mt-2 text-xs osq-muted">
                    <span>Added {w.created_at ? new Date(w.created_at).toLocaleDateString() : "—"}</span>
                    <span>Last analysis: {la?.created_at ? new Date(la.created_at).toLocaleDateString() : "Not analyzed"}</span>
                    <span>Search Presence: {la?.score != null ? <b style={{ color: band(la.score).color }}>{la.score} ({la.score_status})</b> : "—"}</span>
                  </div>
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  {!w.is_primary && <button onClick={() => setPrimary(w.id)} className="text-xs px-2.5 py-1 rounded-lg osq-card osq-muted hover:text-[#00D5F4]" data-testid="set-primary-btn">Set as Primary</button>}
                  <button onClick={() => navigate("/app/audit")} className="text-xs px-2.5 py-1 rounded-lg border border-[#00D5F4]/30 text-[#00D5F4] hover:bg-[#00D5F4]/10 inline-flex items-center gap-1" data-testid="view-audit-btn"><ExternalLink className="h-3 w-3" /> View Audit</button>
                </div>
              </div>
            ); })}
        </div>
      )}

      {tab === "Security" && (
        <div className="osq-card rounded-2xl p-6 max-w-md" data-testid="account-security">
          <p className="font-semibold mb-4">Change Password</p>
          <div className="space-y-3">
            <div><span className={label}>Current password</span><input type="password" value={pw.current_password} onChange={(e) => setPw({ ...pw, current_password: e.target.value })} className={input} data-testid="current-password" /></div>
            <div><span className={label}>New password</span><input type="password" value={pw.new_password} onChange={(e) => setPw({ ...pw, new_password: e.target.value })} className={input} data-testid="new-password" /></div>
            <div><span className={label}>Confirm new password</span><input type="password" value={pw.confirm} onChange={(e) => setPw({ ...pw, confirm: e.target.value })} className={input} data-testid="confirm-password" /></div>
          </div>
          <div className="flex items-center gap-3 mt-5">
            <button onClick={changePw} disabled={savingPw || !pw.current_password || !pw.new_password} className="btn-primary text-sm disabled:opacity-60" data-testid="change-password-btn">{savingPw ? <Loader2 className="h-4 w-4 animate-spin" /> : <ShieldCheck className="h-4 w-4" />} Update password</button>
            {pwMsg && <span className={`text-sm ${pwMsg.ok ? "text-[#00D5F4]" : "text-rose-400"}`} data-testid="pw-msg">{pwMsg.text}</span>}
          </div>
        </div>
      )}

      {tab === "Plan & Billing" && (
        <div className="space-y-4 max-w-2xl" data-testid="account-billing">
          <div className="osq-card rounded-2xl p-6">
            <div className="grid sm:grid-cols-2 gap-4">
              <div><span className={label}>Current plan</span><p className="text-lg font-display font-bold capitalize text-[#00D5F4]">{user?.access_tier === "full" ? "Full Access" : "Free"}</p></div>
              <div><span className={label}>Plan status</span><p className="text-sm">Active</p></div>
              <div><span className={label}>Billing cycle</span><p className="text-sm osq-muted">Not billed</p></div>
              <div><span className={label}>Website usage</span><p className="text-sm">{websites.length} website{websites.length === 1 ? "" : "s"} in use</p></div>
            </div>
          </div>
          <div className="osq-card rounded-2xl p-6">
            <p className="font-semibold mb-2">Billing</p>
            <p className="osq-muted text-sm mb-4">Live billing is not connected yet. Subscription management, payment methods and invoices will appear here once billing is enabled.</p>
            <div className="flex flex-wrap gap-2">
              {["Upgrade Plan", "Manage Subscription", "Update Payment Method"].map((b) => (
                <button key={b} disabled title="Live billing integration required" className="text-xs px-3 py-2 rounded-lg osq-card osq-muted opacity-50 cursor-not-allowed" data-testid="billing-action">{b}</button>
              ))}
            </div>
          </div>
          <div className="osq-card rounded-2xl p-6">
            <p className="font-semibold mb-2">Billing History</p>
            <p className="osq-muted text-sm">No billing history yet.</p>
          </div>
        </div>
      )}

      {tab === "Preferences" && (
        <div className="osq-card rounded-2xl p-6 max-w-md" data-testid="account-preferences">
          <p className="font-semibold mb-3">Appearance</p>
          <span className={label}>Theme</span>
          <div className="flex gap-2">
            {["light", "dark", "system"].map((m) => (
              <button key={m} onClick={() => setMode(m)} className={`px-4 py-2 rounded-lg text-sm capitalize transition-colors ${mode === m ? "bg-[#00D5F4] text-[#081225]" : "osq-card osq-muted hover:text-[#00D5F4]"}`} data-testid={`theme-${m}`}>{m}</button>
            ))}
          </div>
          <button onClick={() => { logout(); navigate("/login"); }} className="mt-8 text-sm text-red-400 hover:text-red-300" data-testid="account-logout">Log out</button>
        </div>
      )}
    </div>
  );
};
