import React, { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Loader2, Plus, Globe, ArrowLeft, ChevronRight, Trash2, Shield } from "lucide-react";
import { api } from "../lib/api";

const cx = (...a) => a.filter(Boolean).join(" ");
const short = (u) => (u || "").replace(/^https?:\/\//, "").replace(/\/$/, "") || "\u2014";
const Pill = ({ children, cls }) => <span className={cx("text-[10px] px-2 py-0.5 rounded-full border", cls || "osq-muted bg-white/6 border-white/10")}>{children}</span>;
const PRIORITY = { CRITICAL: "text-rose-400 bg-rose-500/12 border-rose-500/30", HIGH: "text-orange-400 bg-orange-500/12 border-orange-500/30", MEDIUM: "text-amber-400 bg-amber-500/12 border-amber-500/30", LOW: "text-sky-400 bg-sky-500/12 border-sky-500/30" };
const STATE_CLR = { STRONGER: "text-[#34E3A6]", WEAKER: "text-rose-400", COMPARABLE: "osq-muted", DIFFERENT: "text-[#8B7DFF]", INSUFFICIENT_EVIDENCE: "text-slate-500", NOT_APPLICABLE: "text-slate-600", STRONG: "text-[#34E3A6]", PRESENT: "text-sky-400", WEAK: "text-amber-400", MISSING: "text-rose-400" };

export default function CompetitorResearchV2() {
  const [view, setView] = useState({ name: "list" });
  return (
    <div className="max-w-6xl mx-auto px-4 py-6" data-testid="competitor-research-page">
      {view.name === "list" && <Landing onNew={() => setView({ name: "setup" })} onOpen={(id) => setView({ name: "result", id })} />}
      {view.name === "setup" && <Setup onCancel={() => setView({ name: "list" })} onReady={(id) => setView({ name: "result", id })} />}
      {view.name === "result" && <Result id={view.id} onBack={() => setView({ name: "list" })} />}
    </div>
  );
}

const Landing = ({ onNew, onOpen }) => {
  const qc = useQueryClient();
  const { data: items = [], isLoading } = useQuery({ queryKey: ["osq", "competitor-research"], queryFn: () => api.listCompetitorResearch() });
  const del = useMutation({ mutationFn: (id) => api.deleteCompetitorResearch(id), onSuccess: () => qc.invalidateQueries({ queryKey: ["osq", "competitor-research"] }) });
  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl md:text-3xl font-display font-extrabold">Competitor Research</h1>
          <p className="osq-muted text-sm mt-1">Compare your website's public content, topic coverage, search journey, AEO/GEO readiness and site architecture with selected competitors.</p>
        </div>
        <button onClick={onNew} className="btn-primary" data-testid="new-research-btn"><Plus className="h-4 w-4" /> Analyze Competitors</button>
      </div>
      <p className="text-[11px] osq-muted mb-4 flex items-center gap-1"><Shield className="h-3 w-3" /> Based on public website content &amp; structure. External ranking/traffic metrics are not included yet.</p>
      {isLoading ? <Loader2 className="h-5 w-5 animate-spin text-[#34E3A6]" /> : !items.length ? (
        <div className="osq-card rounded-2xl p-10 text-center" data-testid="competitor-empty">
          <Globe className="h-8 w-8 text-[#34E3A6] mx-auto mb-3" />
          <p className="font-semibold">No competitor research yet</p>
          <p className="osq-muted text-sm mt-1">Select a website and add up to 3 competitors to compare.</p>
          <button onClick={onNew} className="btn-primary mx-auto mt-4" data-testid="empty-new-btn">Analyze Competitors</button>
        </div>
      ) : (
        <div className="grid gap-3" data-testid="research-list">
          {items.map((r) => (
            <div key={r.id} data-testid={`research-row-${r.id}`} className="osq-card rounded-xl p-4 flex items-center justify-between hover:border-white/20 cursor-pointer" onClick={() => onOpen(r.id)}>
              <div>
                <p className="font-semibold">{r.name}</p>
                <div className="flex gap-2 mt-1.5 flex-wrap items-center">
                  <span className="text-xs osq-muted flex items-center gap-1"><Globe className="h-3 w-3" />{r.website_domain}</span>
                  <Pill>{(r.competitors || []).length} competitors</Pill>
                  <Pill cls={r.status === "ANALYSIS_COMPLETE" ? "text-[#34E3A6] bg-[#34E3A6]/12 border-[#34E3A6]/30" : ""}>{(r.status || "").replace(/_/g, " ")}</Pill>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <button onClick={(e) => { e.stopPropagation(); del.mutate(r.id); }} className="osq-muted hover:text-rose-400" data-testid={`delete-${r.id}`}><Trash2 className="h-4 w-4" /></button>
                <ChevronRight className="h-4 w-4 osq-muted" />
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

const Setup = ({ onCancel, onReady }) => {
  const { data: sites = [] } = useQuery({ queryKey: ["osq", "cs-websites"], queryFn: () => api.csWebsites() });
  const [name, setName] = useState("");
  const [websiteId, setWebsiteId] = useState("");
  const [comps, setComps] = useState(["", "", ""]);
  const [phase, setPhase] = useState("form"); // form | crawling | analyzing
  const [err, setErr] = useState("");
  const inputCls = "w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm text-white placeholder:text-slate-500 focus:outline-none focus:border-[#34E3A6]/50";

  const run = async () => {
    setErr("");
    const competitors = comps.map((c) => c.trim()).filter(Boolean);
    if (!websiteId) { setErr("Select a website."); return; }
    if (!competitors.length) { setErr("Add at least one competitor domain."); return; }
    try {
      const created = await api.createCompetitorResearch({ name: name || "Competitor research", website_id: websiteId, competitors });
      setPhase("crawling");
      await api.crawlCompetitorResearch(created.id, 60);
      // poll crawl
      let status = "CRAWLING_COMPETITORS";
      while (status === "CRAWLING_COMPETITORS" || status === "NOT_STARTED") {
        await new Promise((r) => setTimeout(r, 5000));
        const s = await api.competitorResearchStatus(created.id);
        status = s.status;
        if (status === "ANALYSIS_FAILED") { setErr("Competitor crawl failed. Please try different domains."); setPhase("form"); return; }
      }
      setPhase("analyzing");
      await api.analyzeCompetitorResearch(created.id);
      onReady(created.id);
    } catch (e) {
      setErr(e?.response?.data?.detail?.error || e?.response?.data?.detail || "Something went wrong. Please try again.");
      setPhase("form");
    }
  };

  if (phase !== "form") {
    return (
      <div className="osq-card rounded-2xl p-10 text-center" data-testid="research-progress">
        <Loader2 className="h-8 w-8 animate-spin text-[#34E3A6] mx-auto mb-3" />
        <p className="font-semibold">{phase === "crawling" ? "Analyzing competitor websites\u2026" : "Building your competitive comparison\u2026"}</p>
        <p className="osq-muted text-sm mt-1">This can take a couple of minutes \u2014 OmniSearchIQ is reading public pages and comparing coverage.</p>
      </div>
    );
  }
  const usable = sites.filter((s) => s.has_intelligence);
  return (
    <div className="max-w-2xl" data-testid="research-setup">
      <button onClick={onCancel} className="text-sm osq-muted hover:text-white flex items-center gap-1 mb-4"><ArrowLeft className="h-4 w-4" /> Back</button>
      <h1 className="text-2xl font-display font-extrabold mb-4">Analyze Competitors</h1>
      <div className="space-y-4 osq-card rounded-2xl p-6">
        <label className="block"><span className="text-xs font-medium osq-muted">Research Name</span>
          <input className={cx(inputCls, "mt-1")} value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. Competitive Landscape" data-testid="research-name" /></label>
        <label className="block"><span className="text-xs font-medium osq-muted">Website (your primary site)</span>
          <select className={cx(inputCls, "mt-1")} value={websiteId} onChange={(e) => setWebsiteId(e.target.value)} data-testid="research-website">
            <option value="" className="bg-[#0B1120]">Select a website\u2026</option>
            {usable.map((s) => <option key={s.website_id} value={s.website_id} className="bg-[#0B1120]">{s.domain}</option>)}
          </select>
          {!usable.length && <span className="text-[11px] text-amber-400">No analyzed websites yet \u2014 run a Website Audit first.</span>}
        </label>
        <div>
          <span className="text-xs font-medium osq-muted">Competitor Websites (up to 3)</span>
          {comps.map((c, i) => (
            <input key={i} className={cx(inputCls, "mt-2")} value={c} data-testid={`competitor-input-${i}`}
              onChange={(e) => setComps((p) => p.map((x, j) => (j === i ? e.target.value : x)))} placeholder={`competitor${i + 1}.com`} />
          ))}
        </div>
        {err && <p className="text-sm text-rose-400" data-testid="setup-error">{String(err)}</p>}
        <button onClick={run} className="btn-primary w-full justify-center" data-testid="analyze-btn">Analyze Competitors</button>
      </div>
    </div>
  );
};

const TABS = ["Overview", "Competitor Comparison", "Content Gaps", "Topic Gaps", "AEO/GEO Gaps"];
const Result = ({ id, onBack }) => {
  const [tab, setTab] = useState("Overview");
  const { data, isLoading } = useQuery({ queryKey: ["osq", "competitor-research", id], queryFn: () => api.getCompetitorResearch(id) });
  if (isLoading) return <Loader2 className="h-6 w-6 animate-spin text-[#34E3A6]" />;
  const c = data?.comparison;
  const domains = (data?.competitor_profiles || []).map((p) => p.domain);
  return (
    <div data-testid="competitor-result">
      <button onClick={onBack} className="text-sm osq-muted hover:text-white flex items-center gap-1 mb-3"><ArrowLeft className="h-4 w-4" /> All research</button>
      <div className="flex items-center gap-2 flex-wrap mb-4">
        <h1 className="text-2xl font-display font-extrabold">{data?.name}</h1>
        <span className="text-xs osq-muted flex items-center gap-1"><Globe className="h-3 w-3" />{data?.website_domain}</span>
        {c && <Pill cls="text-[#34E3A6] bg-[#34E3A6]/10 border-[#34E3A6]/30">Analysis confidence: {c.analysis_confidence}</Pill>}
      </div>
      {!c ? <div className="osq-card rounded-2xl p-8 text-center osq-muted text-sm">This research hasn't been analyzed yet.</div> : (
        <>
          <div className="flex gap-1.5 overflow-x-auto border-b border-white/10 mb-5">
            {TABS.map((t) => <button key={t} onClick={() => setTab(t)} data-testid={`tab-${t.replace(/[^a-z]/gi, "-").toLowerCase()}`}
              className={cx("px-3 py-2 text-sm whitespace-nowrap border-b-2 -mb-px", tab === t ? "border-[#34E3A6] text-white" : "border-transparent osq-muted")}>{t}</button>)}
          </div>
          {tab === "Overview" && <Overview data={data} c={c} domains={domains} />}
          {tab === "Competitor Comparison" && <Comparison c={c} domains={domains} />}
          {tab === "Content Gaps" && <Gaps rows={c.content_gaps} kind="content" />}
          {tab === "Topic Gaps" && <TopicGaps rows={c.topic_gaps} />}
          {tab === "AEO/GEO Gaps" && <AeoGeo c={c} />}
        </>
      )}
    </div>
  );
};

const Card = ({ title, children }) => <div className="osq-card rounded-2xl p-5"><p className="text-xs font-semibold osq-muted uppercase tracking-wide mb-3">{title}</p>{children}</div>;

const Overview = ({ data, c, domains }) => (
  <div className="space-y-5" data-testid="cr-overview">
    <div className="grid md:grid-cols-4 gap-3">
      {[["Primary website", data.website_domain], ["Competitors", domains.join(", ")], ["Coverage", Object.values(data.coverage || {}).map((x) => `${x.meaningful_pages}p`).join(" / ")], ["Confidence", c.analysis_confidence]].map(([k, v]) => (
        <div key={k} className="osq-card rounded-xl p-4"><p className="text-[11px] osq-muted">{k}</p><p className="font-semibold text-sm mt-1 break-words">{v || "\u2014"}</p></div>
      ))}
    </div>
    <p className="text-sm text-slate-300 leading-relaxed osq-card rounded-2xl p-5" data-testid="cr-summary">{c.summary}</p>
    <div className="grid md:grid-cols-2 gap-4">
      <Card title="Your competitive strengths">
        <div className="space-y-2">{c.competitive_strengths.map((s, i) => <div key={i} className="text-sm"><p className="font-medium text-[#34E3A6]">{s.area}</p><p className="osq-muted text-xs">{s.why}</p></div>)}</div>
      </Card>
      <Card title="Top competitive opportunities">
        <div className="space-y-2" data-testid="cr-top-opps">{c.competitive_opportunities.slice(0, 5).map((o, i) => (
          <div key={i} className="text-sm flex items-start gap-2"><Pill cls={PRIORITY[o.priority]}>{o.priority}</Pill><div><p className="font-medium">{o.title} <span className="osq-muted text-[11px]">\u00b7 {o.opportunity_score}</span></p><p className="osq-muted text-xs">{o.differentiation === "DIFFERENTIATION" ? "Differentiation" : "Catch-up"} \u00b7 {o.competitor_consensus}</p></div></div>
        ))}</div>
      </Card>
    </div>
  </div>
);

const Comparison = ({ c, domains }) => (
  <div className="osq-card rounded-2xl p-2 overflow-x-auto" data-testid="cr-comparison">
    <table className="w-full text-sm min-w-[640px]">
      <thead><tr className="text-left osq-muted text-xs border-b border-white/10">
        <th className="py-2 px-3">Topic / Concept</th><th className="px-3">My site</th>{domains.map((d) => <th key={d} className="px-3">{d}</th>)}<th className="px-3">Relevance</th></tr></thead>
      <tbody>{c.coverage_matrix.map((r, i) => (
        <tr key={i} className="border-b border-white/5" data-testid="matrix-row">
          <td className="py-2 px-3 font-medium">{r.concept}</td>
          <td className={cx("px-3 font-semibold", STATE_CLR[r.primary])}>{r.primary}</td>
          {domains.map((d) => { const m = (r.competitors || []).find((x) => x.domain === d); return <td key={d} className={cx("px-3", STATE_CLR[m?.state])}>{m?.state || "\u2014"}</td>; })}
          <td className="px-3 text-xs osq-muted">{(r.relevance || "").replace(/_/g, " ")}</td>
        </tr>
      ))}</tbody>
    </table>
  </div>
);

const Gaps = ({ rows, kind }) => (
  <div className="space-y-2" data-testid="cr-content-gaps">
    {rows.map((g, i) => (
      <details key={i} className="osq-card rounded-xl p-4" data-testid="gap-row">
        <summary className="cursor-pointer flex items-center gap-2 flex-wrap">
          <Pill cls={PRIORITY[g.priority]}>{g.priority}</Pill>
          <Pill>{(g.gap_type || "").replace(/_/g, " ")}</Pill>
          <span className="font-medium text-sm">{g.gap}</span>
          <span className="osq-muted text-[11px] ml-auto">Covered by {g.competitors_covering} \u00b7 {(g.relevance || "").replace(/_/g, " ")}</span>
        </summary>
        <div className="mt-3 text-xs space-y-1.5 osq-muted">
          <p><b className="text-slate-300">Competitor evidence:</b> {g.competitor_evidence}</p>
          <p><b className="text-slate-300">Your site:</b> {g.primary_status}</p>
          <p><b className="text-slate-300">Why it matters:</b> {g.why_it_matters}</p>
          <p><b className="text-slate-300">Recommended action:</b> {g.recommended_action} <Pill>{g.differentiation === "DIFFERENTIATION" ? "Differentiation" : "Catch-up"}</Pill></p>
          <p className="text-[11px]">Intent: {g.intent} \u00b7 Journey: {g.journey_stage} \u00b7 Score {g.opportunity_score} \u00b7 Confidence {g.confidence}</p>
        </div>
      </details>
    ))}
  </div>
);

const TopicGaps = ({ rows }) => (
  <div className="space-y-2" data-testid="cr-topic-gaps">
    {rows.map((t, i) => (
      <div key={i} className="osq-card rounded-xl p-4 text-sm" data-testid="topic-row">
        <div className="flex items-center gap-2 flex-wrap"><span className={cx("font-semibold", STATE_CLR[t.primary_coverage])}>{(t.primary_coverage || "").replace(/_/g, " ")}</span><span className="font-medium">{t.topic}</span><span className="osq-muted text-[11px] ml-auto">{t.consensus}</span></div>
        <p className="osq-muted text-xs mt-1.5">{t.opportunity}</p>
        <p className="osq-muted text-[11px] mt-1">Competitor coverage: {t.competitor_coverage} \u00b7 Intent: {t.intent} \u00b7 {(t.relevance || "").replace(/_/g, " ")}</p>
      </div>
    ))}
  </div>
);

const AeoGeo = ({ c }) => (
  <div className="grid md:grid-cols-2 gap-4" data-testid="cr-aeo-geo">
    <Card title="AEO \u2014 answer-engine gaps">
      <div className="space-y-3">
        {c.question_gaps.map((q, i) => <div key={i} className="text-sm"><p className="font-medium">{q.question}</p><p className="osq-muted text-xs">Competitors: {q.competitors_answering} \u00b7 You: {q.primary_status} \u2192 {q.recommended_placement}</p></div>)}
        {c.aeo_gaps.map((a, i) => <div key={i} className="text-sm border-t border-white/5 pt-2"><p className="font-medium">{a.area}</p><p className="osq-muted text-xs">{a.recommended_action}</p></div>)}
        {!c.question_gaps.length && !c.aeo_gaps.length && <p className="osq-muted text-xs">No material AEO gaps detected.</p>}
      </div>
    </Card>
    <Card title="GEO \u2014 generative-engine gaps">
      <p className="text-[11px] osq-muted mb-2">State: {(c.geo_state || "").replace(/_/g, " ")}</p>
      <div className="space-y-3">
        {c.geo_gaps.map((g, i) => <div key={i} className="text-sm"><p className="font-medium">{g.area} <Pill>{(g.state || "").replace(/_/g, " ")}</Pill></p><p className="osq-muted text-xs">{g.competitor_evidence}</p><p className="osq-muted text-xs">{g.recommended_action}</p></div>)}
        {!c.geo_gaps.length && <p className="osq-muted text-xs">{c.geo_state === "INSUFFICIENT_EVIDENCE" ? "Insufficient evidence to assess GEO." : "No material GEO difference detected."}</p>}
      </div>
    </Card>
  </div>
);
