import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Sparkles, RefreshCw, AlertTriangle, CheckCircle2, HelpCircle, FileText, Map, Lightbulb, ClipboardList, Layers } from "lucide-react";
import { PageHeader } from "../components/EmptyState";
import { Tip } from "../components/ui";
import { OsqLoader, AnalysisPrompt } from "../components/audit-ui";
import { useLatestAudit } from "../lib/useOsq";
import { api } from "../lib/api";

const TABS = ["Overview", "Content Gaps", "Topic Map", "Topic Opportunities", "Question Opportunities", "Search Appearance", "Existing Content", "Content Plan"];
const PRIO = { "Critical Content Fix": "text-rose-400", "High Priority": "text-orange-400", "Strategic Expansion": "text-[#8256F5]", "Quick Win": "text-[#7AA2FF]", "Supporting Opportunity": "text-sky-400", "Maintenance": "osq-muted" };
const Badge = ({ children, cls }) => <span className={`text-[11px] px-2 py-0.5 rounded-full bg-white/6 ${cls || ""}`}>{children}</span>;
const Card = ({ children, testid }) => <div className="osq-card rounded-xl p-4" data-testid={testid}>{children}</div>;

export const ContentStrategyPage = () => {
  const navigate = useNavigate();
  const { loading, site, audit } = useLatestAudit();
  const [cs, setCs] = useState(null);
  const [tab, setTab] = useState("Overview");
  const [gen, setGen] = useState(false);
  const analyzed = audit && (audit.analyzed || audit.analysis);

  // Only accept strategies produced by the current engine (new schema has
  // `clusters` + `content_plan`). Older embedded strategies are treated as
  // stale so we regenerate instead of showing outdated data.
  const isFresh = (s) => s && Array.isArray(s.clusters) && !!s.content_plan && Array.isArray(s.serp_opportunities);

  useEffect(() => {
    const s = audit?.content_strategy;
    setCs(isFresh(s) ? s : null);
  }, [audit]);

  const generate = async () => {
    setGen(true);
    try { setCs(await api.genContentStrategy(audit.id)); } finally { setGen(false); }
  };

  // Auto-refresh once when the stored strategy is missing or from the old engine.
  useEffect(() => {
    if (analyzed && !cs && !gen && audit?.id) generate();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [analyzed, cs, audit?.id]);

  if (loading) return <OsqLoader />;
  if (!analyzed) return <div className="space-y-6"><PageHeader title="Content Strategy" subtitle="Topics, gaps, questions and what to write next" /><AnalysisPrompt /></div>;

  return (
    <div className="space-y-6" data-testid="content-strategy-page">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <PageHeader title="Content Strategy" subtitle="Topics, gaps, questions and what to write next" />
        {cs && <button onClick={generate} disabled={gen} className="btn-secondary text-sm shrink-0" data-testid="regenerate-content-strategy"><RefreshCw className={`h-4 w-4 ${gen ? "animate-spin" : ""}`} /> Regenerate</button>}
      </div>

      {cs?.analysis_quality && cs.analysis_quality.state !== "Reliable" && (
        <div className="rounded-xl p-3 border border-amber-500/30 bg-amber-500/[0.06] text-sm flex items-start gap-2">
          <AlertTriangle className="h-4 w-4 text-amber-400 shrink-0 mt-0.5" />
          <span>Some content signals need additional analysis before we can provide high-confidence recommendations ({cs.analysis_quality.flags.join("; ")}).</span>
        </div>
      )}

      {!cs ? (
        <div className="osq-card rounded-2xl p-10 text-center">
          <Sparkles className="h-8 w-8 text-[#7AA2FF] mx-auto" />
          <h3 className="text-lg font-display font-bold mt-3">Generate your Content Strategy</h3>
          <p className="osq-muted text-sm mt-1 max-w-md mx-auto">Turn your real crawl into topic clusters, content gaps, question opportunities and a prioritised plan.</p>
          <button onClick={generate} disabled={gen} className="btn-primary mt-5 mx-auto" data-testid="generate-content-strategy">
            <Sparkles className="h-4 w-4" /> {gen ? "Analysing…" : "Generate My Content Strategy"}
          </button>
        </div>
      ) : (
        <>
          <div className="flex gap-1 overflow-x-auto border-b border-white/8 pb-px">
            {TABS.map((t) => (
              <button key={t} onClick={() => setTab(t)} data-testid={`cs-tab-${t.toLowerCase().replace(/[^a-z]+/g, "-")}`}
                className={`whitespace-nowrap px-3.5 py-2 rounded-lg text-sm font-medium transition-colors ${tab === t ? "text-[#7AA2FF] bg-[#3D74F5]/10" : "osq-muted hover:text-white hover:bg-white/5"}`}>{t}</button>
            ))}
          </div>

          {tab === "Overview" && <Overview cs={cs} />}
          {tab === "Content Gaps" && <Gaps cs={cs} />}
          {tab === "Topic Map" && <TopicMap cs={cs} />}
          {tab === "Topic Opportunities" && <TopicOpps cs={cs} />}
          {tab === "Question Opportunities" && <Questions cs={cs} />}
          {tab === "Search Appearance" && <SerpOps cs={cs} />}
          {tab === "Existing Content" && <Existing cs={cs} />}
          {tab === "Content Plan" && <Plan cs={cs} />}
        </>
      )}
    </div>
  );
};

const Overview = ({ cs }) => (
  <div className="space-y-5" data-testid="content-overview">
    <Card><p className="text-sm leading-relaxed">{cs.content_health_summary}</p></Card>
    <div className="grid sm:grid-cols-2 gap-4">
      <Card testid="strong-topics"><p className="font-semibold flex items-center gap-2 mb-2"><CheckCircle2 className="h-4 w-4 text-[#7AA2FF]" /> What you cover well</p>{(cs.strong_topics || []).length ? <div className="flex flex-wrap gap-1.5">{cs.strong_topics.map((t) => <Badge key={t}>{t}</Badge>)}</div> : <p className="osq-muted text-sm">No standout clusters yet.</p>}</Card>
      <Card testid="weak-topics"><p className="font-semibold flex items-center gap-2 mb-2"><AlertTriangle className="h-4 w-4 text-amber-400" /> Where coverage is weak</p>{(cs.weak_topics || []).length ? <div className="flex flex-wrap gap-1.5">{cs.weak_topics.map((t) => <Badge key={t}>{t}</Badge>)}</div> : <p className="osq-muted text-sm">No weak clusters detected.</p>}</Card>
    </div>
    <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
      {[["Topic clusters", (cs.clusters || []).length], ["Content gaps", (cs.content_gaps || []).length], ["Question opportunities", (cs.question_opportunities || []).length], ["Pages to improve", (cs.pages_to_improve || []).length]].map(([l, n]) => (
        <Card key={l}><p className="text-2xl font-display font-bold">{n}</p><p className="osq-muted text-xs">{l}</p></Card>
      ))}
    </div>
    <p className="osq-muted text-xs">{cs.disclaimer}</p>
  </div>
);

const Gaps = ({ cs }) => {
  const [f, setF] = useState("All");
  const types = ["All", ...Array.from(new Set((cs.content_gaps || []).map((g) => g.type)))];
  const rows = (cs.content_gaps || []).filter((g) => f === "All" || g.type === f);
  return (
    <div className="space-y-3" data-testid="content-gaps">
      <div className="flex flex-wrap gap-1.5">{types.map((t) => <button key={t} onClick={() => setF(t)} className={`text-xs px-3 py-1.5 rounded-full border ${f === t ? "border-[#3D74F5]/50 bg-[#3D74F5]/10 text-[#7AA2FF]" : "border-white/10 osq-muted"}`}>{t}</button>)}</div>
      {rows.length === 0 ? <p className="osq-muted text-sm py-6 text-center">No content gaps in this category.</p> : rows.map((g, i) => (
        <Card key={i}>
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0"><p className="font-medium text-sm">{g.gap}</p><p className="osq-muted text-xs mt-0.5">{g.parent_topic} · Coverage: {g.current_coverage}</p></div>
            <Badge cls={PRIO[g.priority]}>{g.priority}</Badge>
          </div>
          <p className="osq-muted text-sm mt-2">{g.why}</p>
          <div className="flex flex-wrap gap-2 mt-2 text-[11px]"><Badge>{g.type}</Badge><Badge cls="text-[#7AA2FF]">{g.recommended_action}</Badge><Badge>AEO: {g.aeo_value}</Badge><Badge>GEO: {g.geo_value}</Badge></div>
          {g.existing_page && <a href={g.existing_page} target="_blank" rel="noreferrer" className="text-xs text-[#7AA2FF] mt-2 inline-block break-all">{g.existing_page}</a>}
        </Card>
      ))}
    </div>
  );
};

const TopicMap = ({ cs }) => (
  <div className="space-y-3" data-testid="topic-map">
    <p className="osq-muted text-sm">Core topic <span className="text-white font-medium">{cs.topic_map?.main_topic}</span> → clusters → supporting pages.</p>
    {(cs.clusters || []).map((c, i) => (
      <Card key={i}>
        <div className="flex items-center justify-between gap-2">
          <p className="font-medium flex items-center gap-2"><Layers className="h-4 w-4 text-[#7AA2FF]" /> {c.cluster}</p>
          <div className="flex items-center gap-2"><Badge>{c.page_count} pages</Badge><Badge cls={c.coverage_score >= 70 ? "text-[#7AA2FF]" : "text-amber-400"}>Coverage {c.coverage_score}</Badge></div>
        </div>
        <p className="osq-muted text-xs mt-2">Pillar: {c.pillar_status} · Questions answered: {c.questions_answered} · Links: {c.internal_connections}</p>
        {c.missing_areas?.length > 0 && <p className="text-xs mt-1"><span className="osq-muted">Missing:</span> {c.missing_areas.join(", ")}</p>}
        <div className="mt-2 space-y-0.5">{(c.pages || []).slice(0, 5).map((u) => <a key={u} href={u} target="_blank" rel="noreferrer" className="block text-xs osq-muted hover:text-[#7AA2FF] break-all">{u}</a>)}</div>
      </Card>
    ))}
  </div>
);

const TopicOpps = ({ cs }) => (
  <div className="space-y-3" data-testid="topic-opportunities">
    {(cs.topic_opportunities || []).map((o, i) => (
      <Card key={i}>
        <div className="flex items-start justify-between gap-3">
          <div><p className="font-medium text-sm flex items-center gap-2"><Lightbulb className="h-4 w-4 text-[#8256F5]" /> {o.topic}</p><p className="osq-muted text-xs mt-0.5">{o.ownership} · Coverage {o.coverage}</p></div>
          <Badge cls={PRIO[o.priority]}>{o.priority}</Badge>
        </div>
        <div className="flex flex-wrap gap-2 mt-2 text-[11px]"><Badge cls="text-[#7AA2FF]">{o.recommended_action}</Badge><Badge>AEO: {o.aeo}</Badge><Badge>GEO: {o.geo}</Badge></div>
        {o.missing_areas?.length > 0 && <p className="text-xs mt-2"><span className="osq-muted">Missing:</span> {o.missing_areas.join(", ")}</p>}
      </Card>
    ))}
  </div>
);

const Questions = ({ cs }) => (
  <div className="space-y-2" data-testid="question-opportunities">
    <p className="osq-muted text-sm flex items-center gap-2"><HelpCircle className="h-4 w-4" /> Questions your audience may ask that aren't clearly answered yet.</p>
    {(cs.question_opportunities || []).map((q, i) => (
      <Card key={i}>
        <div className="flex items-start justify-between gap-3">
          <p className="font-medium text-sm">{q.question}</p>
          <Badge cls={PRIO[q.priority]}>{q.priority}</Badge>
        </div>
        <div className="flex flex-wrap gap-2 mt-2 text-[11px]"><Badge>{q.parent_topic}</Badge><Badge>{q.intent}</Badge><Badge>{q.journey_stage}</Badge><Badge cls="text-[#7AA2FF]">{q.recommended_format}</Badge></div>
      </Card>
    ))}
  </div>
);

const HEALTH_C = { Keep: "text-[#7AA2FF]", Refresh: "text-sky-400", Improve: "text-amber-400", Expand: "text-orange-400" };
const Existing = ({ cs }) => {
  const [limit, setLimit] = useState(50);
  const all = cs.existing_content || [];
  const rows = all.slice(0, limit);
  return (
  <div data-testid="existing-content">
  <div className="osq-card rounded-2xl overflow-x-auto">
    <table className="w-full text-sm min-w-[840px]">
      <thead><tr className="text-[11px] uppercase tracking-wide osq-muted border-b border-white/8">
        <th className="text-left px-4 py-3">Page</th><th className="px-3">Type</th><th className="px-3">Purpose <Tip text="Why this page exists — Explain, Sell, Compare, Educate, Lead Generation, Local Discovery, etc. Recommendations are judged against this purpose." /></th><th className="text-left px-3">Primary Topic</th><th className="px-3">Intent</th><th className="px-3">Semantic <Tip text="How completely a page covers the important concepts around its main topic (OmniSearchIQ site-derived analysis)." /></th><th className="px-3">Action</th><th className="px-3">Priority</th>
      </tr></thead>
      <tbody>
        {rows.map((e, i) => (
          <tr key={i} className="border-b border-white/6">
            <td className="px-4 py-2.5 max-w-[240px]"><span className="truncate block osq-muted text-xs">{e.url}</span></td>
            <td className="px-3 text-center"><Badge>{e.page_type}</Badge></td>
            <td className="px-3 text-center text-xs">{e.purpose}</td>
            <td className="px-3 max-w-[180px]"><span className="truncate block">{e.primary_topic}</span></td>
            <td className="px-3 text-center text-xs">{e.intent}</td>
            <td className="px-3 text-center font-medium">{e.semantic_coverage}</td>
            <td className={`px-3 text-center text-xs font-medium ${HEALTH_C[e.recommended_action] || "osq-muted"}`}>{e.recommended_action}</td>
            <td className="px-3 text-center"><Badge cls={PRIO[e.priority]}>{e.priority}</Badge></td>
          </tr>
        ))}
      </tbody>
    </table>
  </div>
  <div className="flex items-center justify-between mt-3 text-xs osq-muted">
    <span>Showing {rows.length} of {all.length} analysed pages</span>
    {limit < all.length && <button onClick={() => setLimit((l) => l + 50)} className="btn-secondary text-xs" data-testid="existing-load-more">Show more</button>}
  </div>
  </div>
  );
};

const SerpOps = ({ cs }) => (
  <div className="space-y-3" data-testid="search-appearance">
    <p className="osq-muted text-sm flex items-center gap-2"><Sparkles className="h-4 w-4 text-[#7AA2FF]" /> {cs.serp_note}</p>
    {(cs.serp_opportunities || []).length === 0 && <Card><p className="osq-muted text-sm">No high-confidence search-appearance opportunities found on your top pages.</p></Card>}
    {(cs.serp_opportunities || []).map((s, i) => (
      <Card key={i}>
        <div className="flex items-start justify-between gap-3">
          <div><p className="font-medium text-sm">{s.primary_topic}</p><p className="osq-muted text-xs truncate max-w-[420px]">{s.url}</p></div>
          <Badge>{s.page_type}</Badge>
        </div>
        <div className="mt-2 space-y-1.5">
          {s.hints.map((h, j) => (
            <div key={j} className="text-sm flex gap-2"><Badge cls="text-[#7AA2FF] shrink-0">{h.format}</Badge><span className="osq-muted">{h.action} <span className="opacity-70">— may improve eligibility.</span></span></div>
          ))}
        </div>
      </Card>
    ))}
  </div>
);

const Briefs = ({ cs }) => {
  const [open, setOpen] = useState(null);
  const items = (cs.pages_to_create || []).filter((x) => x.brief);
  if (!items.length) return null;
  return (
    <Card>
      <p className="font-semibold flex items-center gap-2 mb-2"><Sparkles className="h-4 w-4 text-[#8256F5]" /> Content briefs (ready to hand off)</p>
      <div className="space-y-2" data-testid="content-briefs">
        {items.map((it, i) => {
          const b = it.brief;
          return (
            <div key={i} className="rounded-lg border border-white/8">
              <button onClick={() => setOpen(open === i ? null : i)} data-testid="brief-toggle" className="w-full flex items-center justify-between gap-2 p-3 text-left">
                <span className="text-sm font-medium">{b.working_title}</span>
                <span className="text-[10px] px-2 py-0.5 rounded-full bg-orange-500/12 text-orange-400 shrink-0">{b.review_state}</span>
              </button>
              {open === i && (
                <div className="px-3 pb-3 text-xs space-y-1.5 osq-muted">
                  <p><b className="text-white">Recommended H1:</b> {b.recommended_h1}</p>
                  <p><b className="text-white">H2 outline:</b> {(b.recommended_h2s || []).join(" · ")}</p>
                  <p><b className="text-white">Questions to answer:</b> {(b.questions_to_answer || []).join(" · ")}</p>
                  {b.entities_to_explain?.length > 0 && <p><b className="text-white">Entities to explain:</b> {b.entities_to_explain.join(", ")}</p>}
                  <p><b className="text-white">Intent / journey:</b> {b.audience_intent} · {b.journey_stage}</p>
                  <p><b className="text-white">Internal links out:</b> {(b.internal_links_out || []).join(", ") || "—"}</p>
                  <p><b className="text-white">Schema:</b> {b.schema_opportunity} · <b className="text-white">CTA:</b> {b.cta_objective}</p>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </Card>
  );
};

const Plan = ({ cs }) => {
  const p = cs.content_plan || {};
  const Col = ({ title, items, icon: I }) => (
    <Card><p className="font-semibold flex items-center gap-2 mb-2"><I className="h-4 w-4 text-[#7AA2FF]" /> {title}</p>{(items || []).length ? <ul className="space-y-1.5">{items.map((x, i) => <li key={i} className="text-sm flex gap-2"><span className="text-[#7AA2FF]">•</span><span>{x}</span></li>)}</ul> : <p className="osq-muted text-sm">Nothing here right now.</p>}</Card>
  );
  return (
    <div className="space-y-4" data-testid="content-plan">
      <div className="grid md:grid-cols-3 gap-4">
        <Col title="Days 1–30" items={p.days_1_30} icon={ClipboardList} />
        <Col title="Days 31–60" items={p.days_31_60} icon={ClipboardList} />
        <Col title="Days 61–90" items={p.days_61_90} icon={ClipboardList} />
      </div>
      <div className="grid md:grid-cols-2 gap-4">
        <Col title="Pages to improve" items={p.pages_to_improve} icon={FileText} />
        <Col title="Content to create" items={p.content_to_create} icon={Sparkles} />
        <Col title="Questions to answer" items={p.questions_to_answer} icon={HelpCircle} />
        <Col title="Top priorities" items={p.top_priorities} icon={Map} />
      </div>
      <Briefs cs={cs} />
    </div>
  );
};

export default ContentStrategyPage;
