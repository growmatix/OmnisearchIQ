import React, { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Loader2, Plus, Globe, ArrowLeft, ChevronRight, Trash2, Shield, ExternalLink, Info, Download, Zap } from "lucide-react";
import { Link } from "react-router-dom";
import { api } from "../lib/api";

const cx = (...a) => a.filter(Boolean).join(" ");
const short = (u) => (u || "").replace(/^https?:\/\//, "").replace(/\/$/, "") || "-";
const label = (s) => (s || "").replace(/_/g, " ");
const Pill = ({ children, cls }) => <span className={cx("text-[10px] px-2 py-0.5 rounded-full border whitespace-nowrap", cls || "osq-muted bg-white/6 border-white/10")}>{children}</span>;

const PRIORITY = { CRITICAL: "text-rose-400 bg-rose-500/12 border-rose-500/30", HIGH: "text-orange-400 bg-orange-500/12 border-orange-500/30", MEDIUM: "text-amber-400 bg-amber-500/12 border-amber-500/30", LOW: "text-sky-400 bg-sky-500/12 border-sky-500/30" };
// per-site state (what THAT site has)
const STATE_CLR = { STRONG: "text-[#00D5F4] bg-[#00D5F4]/10 border-[#00D5F4]/30", PRESENT: "text-sky-400 bg-sky-500/10 border-sky-500/30", PARTIAL: "text-amber-400 bg-amber-500/10 border-amber-500/30", NOT_OBSERVED: "text-slate-400 bg-white/5 border-white/10", INSUFFICIENT_EVIDENCE: "text-slate-500 bg-white/5 border-white/10", DIFFERENT: "text-[#8256F5] bg-[#8256F5]/10 border-[#8256F5]/30", NOT_APPLICABLE: "text-slate-600 bg-white/5 border-white/10" };
// comparison verdict
const VERDICT_CLR = { PRIMARY_STRONGER: "text-[#00D5F4] bg-[#00D5F4]/12 border-[#00D5F4]/30", COMPETITOR_STRONGER: "text-rose-400 bg-rose-500/12 border-rose-500/30", COMPARABLE: "text-slate-300 bg-white/6 border-white/12", MIXED: "text-amber-400 bg-amber-500/12 border-amber-500/30", INSUFFICIENT_EVIDENCE: "text-slate-500 bg-white/5 border-white/10" };
const VERDICT_TXT = { PRIMARY_STRONGER: "Your site stronger", COMPETITOR_STRONGER: "Competitor stronger", COMPARABLE: "Comparable", MIXED: "Mixed", INSUFFICIENT_EVIDENCE: "Insufficient evidence" };
const CAT_LABEL = { SERVICE_PRODUCT: "Service / Product", TOPIC_COVERAGE: "Topic Coverage", CONTENT_ARCHITECTURE: "Content Architecture", SEARCH_JOURNEY: "Search Journey", AEO: "AEO", GEO: "GEO", SCHEMA: "Schema", COMPETITIVE_STRENGTH: "Your Strength", CONTENT_GAP: "Content Gap" };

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

/* ------------------------------------------------------------------ Landing */
const Landing = ({ onNew, onOpen }) => {
  const qc = useQueryClient();
  const { data: items = [], isLoading } = useQuery({ queryKey: ["osq", "competitor-research"], queryFn: () => api.listCompetitorResearch() });
  const del = useMutation({ mutationFn: (id) => api.deleteCompetitorResearch(id), onSuccess: () => qc.invalidateQueries({ queryKey: ["osq", "competitor-research"] }) });
  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl md:text-3xl font-display font-extrabold">Competitor Research</h1>
          <p className="osq-muted text-sm mt-1">See exactly how your website compares with competitors, side by side, backed by evidence from their public pages.</p>
        </div>
        <button onClick={onNew} className="btn-primary" data-testid="new-research-btn"><Plus className="h-4 w-4" /> Analyze Competitors</button>
      </div>
      <p className="text-[11px] osq-muted mb-4 flex items-center gap-1"><Shield className="h-3 w-3" /> Based on public website content and structure only. No traffic, ranking or search-volume estimates are used or invented.</p>
      {isLoading ? <Loader2 className="h-5 w-5 animate-spin text-[#00D5F4]" /> : !items.length ? (
        <div className="osq-card rounded-2xl p-10 text-center" data-testid="competitor-empty">
          <Globe className="h-8 w-8 text-[#00D5F4] mx-auto mb-3" />
          <p className="font-semibold">No competitor research yet</p>
          <p className="osq-muted text-sm mt-1">Pick your website and add up to 3 competitors to compare.</p>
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
                  <Pill cls={r.status === "ANALYSIS_COMPLETE" ? "text-[#00D5F4] bg-[#00D5F4]/12 border-[#00D5F4]/30" : ""}>{label(r.status)}</Pill>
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

/* -------------------------------------------------------------------- Setup */
const Setup = ({ onCancel, onReady }) => {
  const { data: sites = [] } = useQuery({ queryKey: ["osq", "cs-websites"], queryFn: () => api.csWebsites() });
  const [name, setName] = useState("");
  const [mode, setMode] = useState("select"); // select | url
  const [websiteId, setWebsiteId] = useState("");
  const [urlInput, setUrlInput] = useState("");
  const [resolved, setResolved] = useState(null); // {found, website_id, domain, state, has_intelligence}
  const [resolving, setResolving] = useState(false);
  const [comps, setComps] = useState(["", "", ""]);
  const [phase, setPhase] = useState("form"); // form | crawling | analyzing
  const [err, setErr] = useState("");
  const inputCls = "w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm text-white placeholder:text-slate-500 focus:outline-none focus:border-[#00D5F4]/50";

  const resolveUrl = async () => {
    const url = urlInput.trim();
    if (!url) { setResolved(null); return; }
    setResolving(true); setErr("");
    try {
      const r = await api.resolveWebsite({ url });
      setResolved(r);
    } catch { setResolved({ found: false }); }
    setResolving(false);
  };

  const readyWebsiteId = mode === "select" ? websiteId : (resolved?.has_intelligence ? resolved.website_id : "");

  const run = async () => {
    setErr("");
    const competitors = comps.map((c) => c.trim()).filter(Boolean);
    if (!readyWebsiteId) { setErr("Choose an analyzed website (or enter a URL that has been analyzed)."); return; }
    if (!competitors.length) { setErr("Add at least one competitor domain."); return; }
    try {
      const created = await api.createCompetitorResearch({ name: name || "Competitor research", website_id: readyWebsiteId, competitors });
      setPhase("crawling");
      await api.crawlCompetitorResearch(created.id, 60);
      let status = "CRAWLING_COMPETITORS";
      while (status === "CRAWLING_COMPETITORS" || status === "NOT_STARTED") {
        await new Promise((r) => setTimeout(r, 5000));
        const s = await api.competitorResearchStatus(created.id);
        status = s.status;
        if (status === "ANALYSIS_FAILED") { setErr("Competitor analysis failed. Please try different domains."); setPhase("form"); return; }
      }
      setPhase("analyzing");
      await api.analyzeCompetitorResearch(created.id);
      // synthesis runs in the background (it exceeds the ingress timeout) - poll until done
      let astatus = "ANALYZING";
      while (astatus === "ANALYZING" || astatus === "PROFILES_READY") {
        await new Promise((r) => setTimeout(r, 5000));
        const s = await api.competitorResearchStatus(created.id);
        astatus = s.status;
        if (astatus === "ANALYSIS_FAILED") { setErr("We could not build the comparison. Please try again."); setPhase("form"); return; }
      }
      onReady(created.id);
    } catch (e) {
      setErr(e?.response?.data?.detail?.error || e?.response?.data?.detail || "Something went wrong. Please try again.");
      setPhase("form");
    }
  };

  if (phase !== "form") {
    return (
      <div className="osq-card rounded-2xl p-10 text-center" data-testid="research-progress">
        <Loader2 className="h-8 w-8 animate-spin text-[#00D5F4] mx-auto mb-3" />
        <p className="font-semibold">{phase === "crawling" ? "Reading competitor websites..." : "Building your side-by-side comparison..."}</p>
        <p className="osq-muted text-sm mt-1">This can take a couple of minutes. OmniSearchIQ is reading public pages and comparing coverage.</p>
      </div>
    );
  }

  const usable = sites.filter((s) => s.has_intelligence);
  return (
    <div className="max-w-2xl" data-testid="research-setup">
      <button onClick={onCancel} className="text-sm osq-muted hover:text-white flex items-center gap-1 mb-4"><ArrowLeft className="h-4 w-4" /> Back</button>
      <h1 className="text-2xl font-display font-extrabold mb-4">Analyze Competitors</h1>
      <div className="space-y-5 osq-card rounded-2xl p-6">
        <label className="block"><span className="text-xs font-medium osq-muted">Research Name</span>
          <input className={cx(inputCls, "mt-1")} value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. Competitive Landscape" data-testid="research-name" /></label>

        {/* Your website: URL entry OR analyzed-site selector */}
        <div>
          <span className="text-xs font-medium osq-muted">Your Website</span>
          <div className="flex gap-2 mt-2 mb-3">
            <button type="button" onClick={() => setMode("select")} data-testid="mode-select"
              className={cx("text-xs px-3 py-1.5 rounded-lg border", mode === "select" ? "border-[#00D5F4]/50 text-[#00D5F4] bg-[#00D5F4]/10" : "border-white/10 osq-muted")}>Choose an analyzed website</button>
            <button type="button" onClick={() => setMode("url")} data-testid="mode-url"
              className={cx("text-xs px-3 py-1.5 rounded-lg border", mode === "url" ? "border-[#00D5F4]/50 text-[#00D5F4] bg-[#00D5F4]/10" : "border-white/10 osq-muted")}>Enter website URL</button>
          </div>

          {mode === "select" ? (
            <>
              <select className={inputCls} value={websiteId} onChange={(e) => setWebsiteId(e.target.value)} data-testid="research-website">
                <option value="" className="bg-[#0D1A33]">Select an analyzed website...</option>
                {usable.map((s) => <option key={s.website_id} value={s.website_id} className="bg-[#0D1A33]">{s.domain}</option>)}
              </select>
              {!usable.length && <span className="text-[11px] text-amber-400 mt-1 block">No analyzed websites yet. Run a Website Audit first, then compare.</span>}
            </>
          ) : (
            <>
              <div className="flex gap-2">
                <input className={inputCls} value={urlInput} data-testid="research-url-input"
                  onChange={(e) => { setUrlInput(e.target.value); setResolved(null); }} onBlur={resolveUrl}
                  placeholder="yourwebsite.com" />
                <button type="button" onClick={resolveUrl} className="text-xs px-3 rounded-lg border border-white/10 osq-muted hover:text-white whitespace-nowrap" data-testid="resolve-url-btn">Check</button>
              </div>
              {resolving && <span className="text-[11px] osq-muted mt-1 flex items-center gap-1"><Loader2 className="h-3 w-3 animate-spin" /> Checking...</span>}
              {resolved && !resolving && (
                <div className="mt-2 text-[11px]" data-testid="resolve-state">
                  {resolved.has_intelligence ? (
                    <span className="text-[#00D5F4] flex items-center gap-1"><Shield className="h-3 w-3" /> {resolved.domain} is analyzed and ready to compare.</span>
                  ) : resolved.found ? (
                    <span className="text-amber-400">
                      {resolved.domain}: analysis is {label(resolved.state).toLowerCase()}. <Link to="/app/audit" className="underline inline-flex items-center gap-0.5">View Website Audit <ExternalLink className="h-3 w-3" /></Link>
                    </span>
                  ) : (
                    <span className="text-amber-400">
                      Website analysis required. <Link to="/app/audit" className="underline inline-flex items-center gap-0.5">Analyze Website <ExternalLink className="h-3 w-3" /></Link> first, then come back to compare.
                    </span>
                  )}
                </div>
              )}
            </>
          )}
        </div>

        <div>
          <span className="text-xs font-medium osq-muted">Competitor Websites (up to 3)</span>
          {comps.map((c, i) => (
            <input key={i} className={cx(inputCls, "mt-2")} value={c} data-testid={`competitor-input-${i}`}
              onChange={(e) => setComps((p) => p.map((x, j) => (j === i ? e.target.value : x)))} placeholder={`competitor${i + 1}.com`} />
          ))}
        </div>
        {err && <p className="text-sm text-rose-400" data-testid="setup-error">{String(err)}</p>}
        <button onClick={run} disabled={!readyWebsiteId} className={cx("btn-primary w-full justify-center", !readyWebsiteId && "opacity-50 cursor-not-allowed")} data-testid="analyze-btn">Analyze Competitors</button>
      </div>
    </div>
  );
};

/* ------------------------------------------------------------------- Result */
const TABS = ["Overview", "Competitor Comparison", "Content Gaps", "Topic Gaps", "AEO/GEO"];
const Result = ({ id, onBack }) => {
  const [tab, setTab] = useState("Overview");
  const [dl, setDl] = useState(false);
  const { data, isLoading } = useQuery({
    queryKey: ["osq", "competitor-research", id], queryFn: () => api.getCompetitorResearch(id),
    refetchInterval: (q) => (q.state.data?.status === "ANALYZING" ? 5000 : false),
  });
  if (isLoading) return <Loader2 className="h-6 w-6 animate-spin text-[#00D5F4]" />;
  const c = data?.comparison;
  const analyzing = data?.status === "ANALYZING";
  const domains = (data?.competitor_profiles || []).map((p) => p.domain);
  const dims = c?.comparison_dimensions || [];
  const byCat = (cats) => dims.filter((d) => cats.includes(d.category));

  const downloadPdf = async () => {
    setDl(true);
    try {
      const blob = await api.exportCompetitorResearchPdf(id);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url; a.download = `${(data?.name || "competitor-brief").replace(/[^a-z0-9]+/gi, "-")}.pdf`;
      document.body.appendChild(a); a.click(); a.remove();
      window.URL.revokeObjectURL(url);
    } catch { /* noop */ }
    setDl(false);
  };

  return (
    <div data-testid="competitor-result">
      <button onClick={onBack} className="text-sm osq-muted hover:text-white flex items-center gap-1 mb-3"><ArrowLeft className="h-4 w-4" /> All research</button>
      <div className="flex items-center gap-2 flex-wrap mb-4">
        <h1 className="text-2xl font-display font-extrabold">{data?.name}</h1>
        <span className="text-xs osq-muted flex items-center gap-1"><Globe className="h-3 w-3" />{data?.website_domain}</span>
        {c && <Pill cls="text-[#00D5F4] bg-[#00D5F4]/10 border-[#00D5F4]/30">Comparison confidence: {c.overview?.comparison_confidence}</Pill>}
        {c && <button onClick={downloadPdf} disabled={dl} className="ml-auto text-xs px-3 py-1.5 rounded-lg border border-white/15 osq-muted hover:text-white hover:border-white/30 flex items-center gap-1.5" data-testid="download-pdf-btn">{dl ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Download className="h-3.5 w-3.5" />} Download brief (PDF)</button>}
      </div>
      {analyzing && !c ? (
        <div className="osq-card rounded-2xl p-10 text-center" data-testid="cr-analyzing"><Loader2 className="h-8 w-8 animate-spin text-[#00D5F4] mx-auto mb-3" /><p className="font-semibold">Building your comparison...</p><p className="osq-muted text-sm mt-1">This runs in the background and takes a couple of minutes.</p></div>
      ) : !c ? <div className="osq-card rounded-2xl p-8 text-center osq-muted text-sm">This research has not been analyzed yet.</div> : (
        <>
          <div className="flex gap-1.5 overflow-x-auto border-b border-white/10 mb-5">
            {TABS.map((t) => <button key={t} onClick={() => setTab(t)} data-testid={`tab-${t.replace(/[^a-z]/gi, "-").toLowerCase()}`}
              className={cx("px-3 py-2 text-sm whitespace-nowrap border-b-2 -mb-px", tab === t ? "border-[#00D5F4] text-white" : "border-transparent osq-muted")}>{t}</button>)}
          </div>
          {tab === "Overview" && <Overview data={data} c={c} domains={domains} />}
          {tab === "Competitor Comparison" && <Comparison c={c} domains={domains} dims={dims} />}
          {tab === "Content Gaps" && <DimensionList rows={byCat(["CONTENT_GAP", "SERVICE_PRODUCT"])} domains={domains} testid="cr-content-gaps" empty="No material content gaps detected within analyzed pages." opps={(c.opportunities || [])} />}
          {tab === "Topic Gaps" && <DimensionList rows={byCat(["TOPIC_COVERAGE", "CONTENT_ARCHITECTURE"])} domains={domains} testid="cr-topic-gaps" empty="No material topic gaps detected within analyzed pages." />}
          {tab === "AEO/GEO" && <AeoGeo c={c} domains={domains} dims={byCat(["AEO", "GEO", "SCHEMA"])} />}
        </>
      )}
    </div>
  );
};

const Card = ({ title, children, testid }) => <div className="osq-card rounded-2xl p-5" data-testid={testid}><p className="text-xs font-semibold osq-muted uppercase tracking-wide mb-3">{title}</p>{children}</div>;
const StateBadge = ({ state }) => <span className={cx("text-[10px] px-2 py-0.5 rounded-full border font-medium", STATE_CLR[state] || STATE_CLR.NOT_OBSERVED)}>{label(state)}</span>;

/* Core comparison-first card: My site vs each competitor + verdict + why + confidence + action */
const ComparisonCard = ({ d, domains }) => (
  <details className="osq-card rounded-xl overflow-hidden" data-testid="comparison-dimension">
    <summary className="cursor-pointer p-4 flex items-center gap-2 flex-wrap list-none">
      <Pill cls="bg-white/6 border-white/10 osq-muted">{CAT_LABEL[d.category] || label(d.category)}</Pill>
      <span className="font-semibold text-sm flex-1 min-w-[180px]">{d.dimension}</span>
      <span className={cx("text-[10px] px-2 py-0.5 rounded-full border font-medium", VERDICT_CLR[d.verdict_state])}>{VERDICT_TXT[d.verdict_state] || label(d.verdict_state)}</span>
      <Pill>Confidence: {d.confidence}</Pill>
      <ChevronRight className="h-4 w-4 osq-muted" />
    </summary>
    <div className="px-4 pb-4 space-y-3">
      <div className="grid md:grid-cols-3 gap-3">
        <SiteBlock heading="Your website" domain="" site={d.my_site} primary />
        {d.competitors.map((cmp) => <SiteBlock key={cmp.domain} heading={cmp.domain} site={cmp} />)}
      </div>
      <div className="rounded-lg bg-white/[0.03] border border-white/8 p-3 space-y-1.5">
        <p className="text-sm"><span className={cx("text-[10px] px-2 py-0.5 rounded-full border font-medium mr-2", VERDICT_CLR[d.verdict_state])}>{VERDICT_TXT[d.verdict_state] || label(d.verdict_state)}</span><b className="text-slate-200">Verdict:</b> {d.verdict}</p>
        {d.why && <p className="text-xs osq-muted"><b className="text-slate-300">Why:</b> {d.why}</p>}
        <p className="text-[11px] osq-muted">Relevance: {label(d.relevance)}
          {d.differentiation && d.differentiation !== "NOT_APPLICABLE" && <> {" "}| {d.differentiation === "DIFFERENTIATION" ? "Differentiation" : "Catch-up"}</>}
        </p>
        {d.recommended_action && <p className="text-xs text-[#00D5F4]"><b>Recommended action:</b> {d.recommended_action}</p>}
      </div>
    </div>
  </details>
);

const SiteBlock = ({ heading, site, primary }) => (
  <div className={cx("rounded-lg border p-3", primary ? "border-[#00D5F4]/25 bg-[#00D5F4]/[0.04]" : "border-white/8 bg-white/[0.02]")}>
    <div className="flex items-center justify-between gap-2 mb-1.5">
      <p className={cx("text-xs font-semibold truncate", primary ? "text-[#00D5F4]" : "text-slate-200")}>{heading}</p>
      <StateBadge state={site.state} />
    </div>
    <p className="text-xs text-slate-300 leading-relaxed">{site.summary}</p>
    {(site.evidence || []).length > 0 && (
      <ul className="mt-2 space-y-1">
        {site.evidence.slice(0, 4).map((e, i) => <li key={i} className="text-[11px] osq-muted flex gap-1.5"><span className="text-slate-600 mt-0.5">-</span><span className="break-words">{e}</span></li>)}
      </ul>
    )}
  </div>
);

/* --------------------------------------------------------------- Overview */
const Overview = ({ data, c, domains }) => {
  const ov = c.overview || {};
  return (
    <div className="space-y-5" data-testid="cr-overview">
      <div className="grid md:grid-cols-4 gap-3">
        {[["Your website", data.website_domain], ["Competitors", domains.join(", ")],
          ["Comparison dimensions", (c.comparison_dimensions || []).length], ["Confidence", ov.comparison_confidence]].map(([k, v]) => (
          <div key={k} className="osq-card rounded-xl p-4"><p className="text-[11px] osq-muted">{k}</p><p className="font-semibold text-sm mt-1 break-words">{v || "-"}</p></div>
        ))}
      </div>

      <div className="osq-card rounded-2xl p-5" data-testid="cr-summary"><p className="text-xs font-semibold osq-muted uppercase tracking-wide mb-2">How you compare</p><p className="text-sm text-slate-300 leading-relaxed">{ov.position_summary}</p></div>

      <CrawlConfidence c={c} domains={domains} website={data.website_domain} />

      <div className="grid md:grid-cols-2 gap-4">
        <Card title="Key findings" testid="cr-key-findings"><ul className="space-y-1.5">{(ov.key_findings || []).map((f, i) => <li key={i} className="text-sm text-slate-300 flex gap-2"><span className="text-[#00D5F4] mt-0.5">-</span>{f}</li>)}</ul></Card>
        <Card title="Your competitive strengths" testid="cr-strengths"><ul className="space-y-1.5">{(ov.strengths || []).map((s, i) => <li key={i} className="text-sm text-[#00D5F4] flex gap-2"><span className="mt-0.5">+</span>{s}</li>)}</ul></Card>
      </div>

      <Card title="Top gaps to close" testid="cr-top-gaps"><ul className="grid md:grid-cols-2 gap-x-6 gap-y-1.5">{(ov.top_gaps || []).map((g, i) => <li key={i} className="text-sm text-slate-300 flex gap-2"><span className="text-amber-400 mt-0.5">!</span>{g}</li>)}</ul></Card>

      <Snapshot c={c} domains={domains} website={data.website_domain} />

      {(c.opportunities || []).length > 0 && (
        <Card title="Recommended actions (quick wins first)" testid="cr-top-opps">
          <div className="space-y-2.5">{c.opportunities.slice(0, 6).map((o, i) => (
            <div key={i} className="text-sm flex items-start gap-2">
              <Pill cls={PRIORITY[o.priority]}>{o.priority}</Pill>
              {o.quick_win && <Pill cls="text-[#00D5F4] bg-[#00D5F4]/12 border-[#00D5F4]/30 flex items-center gap-1"><Zap className="h-3 w-3" /> Quick win</Pill>}
              <div className="flex-1">
                <p className="font-medium">{o.title} <span className="osq-muted text-[11px]">score {o.opportunity_score}</span></p>
                {o.first_step && <p className="osq-muted text-xs mt-0.5"><b className="text-[#00D5F4]">First step:</b> {o.first_step}</p>}
                <p className="osq-muted text-[11px]">{o.differentiation === "DIFFERENTIATION" ? "Differentiation" : "Catch-up"} | effort {o.effort} | {o.competitor_consensus}</p>
              </div>
            </div>
          ))}</div>
        </Card>
      )}
    </div>
  );
};

const CrawlConfidence = ({ c, domains, website }) => {
  const cc = c.crawl_completion || {};
  return (
    <div className="osq-card rounded-2xl p-4" data-testid="cr-crawl-confidence">
      <p className="text-xs font-semibold osq-muted uppercase tracking-wide mb-2 flex items-center gap-1"><Info className="h-3 w-3" /> Coverage and confidence</p>
      <p className="text-[11px] osq-muted mb-3">Crawl completion is how much of the configured page budget was analyzed. It is separate from comparison confidence. All findings describe the analyzed pages only, not the entire competitor site.</p>
      <div className="grid sm:grid-cols-3 gap-2">
        {[website, ...domains].map((dom) => { const v = cc[dom] || {}; return (
          <div key={dom} className="rounded-lg bg-white/[0.03] border border-white/8 p-3">
            <p className="text-xs font-semibold truncate">{dom}</p>
            <p className="text-[11px] mt-1"><Pill cls={v.state === "COMPLETE" ? "text-[#00D5F4] bg-[#00D5F4]/10 border-[#00D5F4]/30" : "text-amber-400 bg-amber-500/10 border-amber-500/30"}>{v.state === "COMPLETE" ? "Crawl complete" : "Partial crawl"}</Pill></p>
            <p className="text-[11px] osq-muted mt-1.5">{v.detail}</p>
          </div>
        ); })}
      </div>
    </div>
  );
};

/* --------------------------------------------------------------- Comparison */
const Comparison = ({ c, domains, dims }) => (
  <div className="space-y-5" data-testid="cr-comparison">
    <Snapshot c={c} domains={domains} website={null} embedded />
    <div className="space-y-2">
      <p className="text-xs font-semibold osq-muted uppercase tracking-wide">Side-by-side dimensions</p>
      {dims.map((d, i) => <ComparisonCard key={i} d={d} domains={domains} />)}
    </div>
    <PageMatches c={c} domains={domains} />
  </div>
);

/* Deterministic factual snapshot table (counts of analyzed pages + schema, no fake %) */
const Snapshot = ({ c, domains, website, embedded }) => {
  const rows = c.snapshot || [];
  const cols = website ? [website, ...domains] : (rows[0] ? Object.keys(rows[0].values || {}) : [website, ...domains]);
  const [showSchema, setShowSchema] = useState(false);
  const visible = rows.filter((r) => r.group === "schema" ? showSchema : true);
  return (
    <div className="osq-card rounded-2xl p-2 overflow-x-auto" data-testid="cr-snapshot">
      <div className="flex items-center justify-between px-3 py-2">
        <p className="text-xs font-semibold osq-muted uppercase tracking-wide">Website snapshot (analyzed pages)</p>
        <button onClick={() => setShowSchema((s) => !s)} className="text-[11px] osq-muted hover:text-white" data-testid="toggle-schema-rows">{showSchema ? "Hide" : "Show"} schema rows</button>
      </div>
      <table className="w-full text-sm min-w-[560px]">
        <thead><tr className="text-left osq-muted text-xs border-b border-white/10">
          <th className="py-2 px-3">Metric</th>{cols.map((d) => <th key={d} className="px-3">{d}</th>)}</tr></thead>
        <tbody>{visible.map((r, i) => (
          <tr key={i} className="border-b border-white/5" data-testid="snapshot-row">
            <td className="py-2 px-3 text-slate-300">{r.metric}{r.note && <span className="block text-[10px] osq-muted">{r.note}</span>}</td>
            {cols.map((d) => { const v = r.values?.[d]; return <td key={d} className="px-3">{r.kind === "bool" ? (v ? <span className="text-[#00D5F4]">Yes</span> : <span className="text-slate-500">Not observed</span>) : <span className="text-slate-200">{v ?? 0}</span>}</td>; })}
          </tr>
        ))}</tbody>
      </table>
    </div>
  );
};

/* Generic list of comparison dimensions (used for Content Gaps + Topic Gaps tabs) */
const DimensionList = ({ rows, domains, testid, empty, opps }) => (
  <div className="space-y-2" data-testid={testid}>
    {(!rows || !rows.length) ? <div className="osq-card rounded-2xl p-8 text-center osq-muted text-sm">{empty}</div>
      : rows.map((d, i) => <ComparisonCard key={i} d={d} domains={domains} />)}
    {opps && opps.length > 0 && (
      <div className="osq-card rounded-2xl p-5 mt-2" data-testid="cr-gap-actions">
        <p className="text-xs font-semibold osq-muted uppercase tracking-wide mb-3">Recommended actions (quick wins first)</p>
        <div className="space-y-2">{opps.map((o, i) => (
          <details key={i} className="text-sm border-b border-white/5 pb-2" data-testid="opp-row">
            <summary className="cursor-pointer flex items-center gap-2 flex-wrap list-none">
              <Pill cls={PRIORITY[o.priority]}>{o.priority}</Pill>
              {o.quick_win && <Pill cls="text-[#00D5F4] bg-[#00D5F4]/12 border-[#00D5F4]/30 flex items-center gap-1"><Zap className="h-3 w-3" /> Quick win</Pill>}
              <span className="font-medium">{o.title}</span>
              <span className="osq-muted text-[11px] ml-auto">{o.action} | effort {o.effort} | score {o.opportunity_score}</span>
            </summary>
            <div className="mt-2 text-xs osq-muted space-y-1">
              <p><b className="text-slate-300">Evidence:</b> {o.evidence}</p>
              {o.first_step && <p><b className="text-[#00D5F4]">First step:</b> {o.first_step}</p>}
              {o.expected_impact && <p><b className="text-slate-300">Expected impact:</b> {o.expected_impact}</p>}
              <p><b className="text-slate-300">Target:</b> {o.target} <Pill>{o.differentiation === "DIFFERENTIATION" ? "Differentiation" : "Catch-up"}</Pill> <span className="ml-1">{o.competitor_consensus}</span></p>
            </div>
          </details>
        ))}</div>
      </div>
    )}
  </div>
);

/* --------------------------------------------------------------- AEO / GEO */
const AeoGeo = ({ c, domains, dims }) => (
  <div className="space-y-4" data-testid="cr-aeo-geo">
    <div className="osq-card rounded-2xl p-4">
      <p className="text-xs font-semibold osq-muted uppercase tracking-wide mb-1">Generative Engine Optimization (GEO)</p>
      <p className="text-[11px] osq-muted">GEO is about how AI answer engines can understand and cite your content: entity clarity, factual structure, first-party evidence and extractable explanations. It is not about geography. Overall state: <b className="text-slate-300">{label(c.geo_state)}</b>.</p>
    </div>
    {dims.map((d, i) => <ComparisonCard key={i} d={d} domains={domains} />)}
    {c.schema_comparison_note && (
      <div className="osq-card rounded-2xl p-4" data-testid="cr-schema-note">
        <p className="text-xs font-semibold osq-muted uppercase tracking-wide mb-1">Schema (factual)</p>
        <p className="text-xs text-slate-300 leading-relaxed">{c.schema_comparison_note}</p>
        <p className="text-[10px] osq-muted mt-1.5">Structured-data presence is factual only. It does not guarantee rankings, rich results or AI citations.</p>
      </div>
    )}
  </div>
);

/* --------------------------------------------------------------- Page matches + drilldown */
const PageMatches = ({ c, domains }) => {
  const rows = c.page_matches || [];
  const [open, setOpen] = useState(null);
  if (!rows.length) return null;
  return (
    <div className="osq-card rounded-2xl p-4" data-testid="cr-page-matches">
      <p className="text-xs font-semibold osq-muted uppercase tracking-wide">Page-level comparison</p>
      <p className="text-[11px] osq-muted mb-3">Your key pages matched to the most similar competitor page (by page type and topic). Click a row to compare structure and topic coverage side by side.</p>
      <div className="space-y-2">
        {rows.map((m, i) => {
          const matched = (m.competitors || []).filter((x) => x.url);
          return (
            <div key={i} className="rounded-lg border border-white/8 bg-white/[0.02]" data-testid="page-match-row">
              <button onClick={() => setOpen(open === i ? null : i)} className="w-full text-left p-3 flex items-center gap-2 flex-wrap" data-testid={`page-match-toggle-${i}`}>
                <Pill>{label(m.page_type)}</Pill>
                <span className="font-medium text-sm flex-1 min-w-[180px]">{m.concept}</span>
                <span className="osq-muted text-[11px]">{matched.length} of {domains.length} competitors have a comparable page</span>
                <ChevronRight className={cx("h-4 w-4 osq-muted transition-transform", open === i && "rotate-90")} />
              </button>
              {open === i && (
                <div className="px-3 pb-3 grid md:grid-cols-3 gap-3" data-testid={`page-match-detail-${i}`}>
                  <div className="rounded-lg border border-[#00D5F4]/25 bg-[#00D5F4]/[0.04] p-3">
                    <p className="text-xs font-semibold text-[#00D5F4] mb-1">Your page</p>
                    <a href={m.my_site.url} target="_blank" rel="noreferrer" className="text-[11px] text-sky-400 hover:underline break-all">{short(m.my_site.url)}</a>
                    <p className="text-[11px] osq-muted mt-1">{m.my_site.word_count} words</p>
                    <p className="text-[11px] font-medium text-slate-300 mt-2">Sections on your page</p>
                    <ul className="mt-1 space-y-0.5">{(m.my_site.headings || []).slice(0, 10).map((h, k) => <li key={k} className="text-[11px] osq-muted flex gap-1"><span className="text-slate-600">-</span>{h}</li>)}
                      {!(m.my_site.headings || []).length && <li className="text-[11px] osq-muted">Headings not captured for this page.</li>}</ul>
                  </div>
                  {m.competitors.map((cm) => (
                    <div key={cm.domain} className="rounded-lg border border-white/8 bg-white/[0.02] p-3">
                      <p className="text-xs font-semibold text-slate-200 mb-1">{cm.domain}</p>
                      {cm.url ? (
                        <>
                          <a href={cm.url} target="_blank" rel="noreferrer" className="text-[11px] text-sky-400 hover:underline break-all">{short(cm.url)}</a>
                          <p className="text-[11px] osq-muted mt-1">{cm.word_count} words {cm.h1 ? `· ${cm.h1}` : ""}</p>
                          {(cm.unique_to_competitor || []).length > 0 && (
                            <><p className="text-[11px] font-medium text-amber-400 mt-2">Topics they cover that you may not</p>
                            <div className="flex flex-wrap gap-1 mt-1">{cm.unique_to_competitor.slice(0, 8).map((t, k) => <Pill key={k} cls="text-amber-400 bg-amber-500/10 border-amber-500/25">{t}</Pill>)}</div></>
                          )}
                          {(cm.shared_topics || []).length > 0 && (
                            <><p className="text-[11px] font-medium text-slate-400 mt-2">Shared topics</p>
                            <div className="flex flex-wrap gap-1 mt-1">{cm.shared_topics.slice(0, 8).map((t, k) => <Pill key={k}>{t}</Pill>)}</div></>
                          )}
                        </>
                      ) : <p className="text-[11px] text-slate-500 mt-1">No comparable page observed within analyzed pages.</p>}
                    </div>
                  ))}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};
