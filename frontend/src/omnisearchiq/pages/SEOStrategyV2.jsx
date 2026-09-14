import React, { useState, useRef, useEffect } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  Loader2, Plus, Globe, ArrowLeft, Trash2, Target, Download, Zap, ChevronRight, Search,
  FileText, Users, Building2, FilePlus, PenLine, CheckCircle2, AlertTriangle, Layers, Map as MapIcon, Lightbulb,
} from "lucide-react";
import { api } from "../lib/api";
import { band, ScoreDonut, PriorityBadge } from "../components/audit-ui";

const cx = (...a) => a.filter(Boolean).join(" ");
const short = (u) => (u || "").replace(/^https?:\/\//, "").replace(/\/$/, "") || "-";
const titleCase = (s) => (s || "").replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
// customer-facing rating/coverage label (Limited Coverage instead of Insufficient Evidence)
const covLabel = (d) => {
  const r = (d?.rating || "").toUpperCase();
  if (r === "LIMITED_COVERAGE" || r === "INSUFFICIENT_EVIDENCE" || r === "LIMITED_ANALYSIS") return "Limited Coverage";
  return titleCase(d?.rating);
};

const STAGE_SETS = {
  existing: [[10, "Preparing your strategy"], [25, "Analyzing your website"], [40, "Understanding search structure"],
    [55, "Evaluating technical, on-page & content"], [68, "Evaluating AEO & GEO readiness"],
    [80, "Identifying priorities & quick wins"], [90, "Building your 90-day roadmap"],
    [97, "Preparing checklist & details"], [100, "Finalizing strategy"]],
  new_website: [[15, "Understanding business & offering"], [30, "Planning website architecture"],
    [45, "Building search & content framework"], [60, "Planning AEO & GEO"], [75, "Building priorities"],
    [90, "Creating your 90-day roadmap"], [100, "Finalizing strategy"]],
  new_product: [[15, "Understanding your offering"], [30, "Planning destination & content"],
    [45, "Building search & content framework"], [60, "Planning AEO & GEO"], [75, "Building priorities"],
    [90, "Creating your 90-day roadmap"], [100, "Finalizing strategy"]],
  single_page: [[20, "Analyzing the page & context"], [40, "Evaluating on-page & content"],
    [60, "Evaluating AEO & GEO"], [75, "Identifying improvements"], [90, "Building the page checklist"],
    [100, "Finalizing page strategy"]],
  one_step: [[10, "Crawling website"], [25, "Understanding website"], [40, "Analyzing search readiness"],
    [55, "Evaluating content"], [68, "Evaluating AEO & GEO"], [82, "Building strategy"],
    [95, "Finalizing roadmap"], [100, "Finalizing strategy"]],
};
const labelFor = (m, pct) => {
  const set = STAGE_SETS[m] || STAGE_SETS.existing;
  for (const [u, l] of set) if (pct <= u) return l;
  return set[set.length - 1][1];
};

const PRIORITY_CLS = {
  CRITICAL: "text-rose-300 bg-rose-500/12 border-rose-500/30",
  HIGH: "text-amber-300 bg-amber-500/12 border-amber-500/30",
  MEDIUM: "text-sky-300 bg-sky-500/12 border-sky-500/30",
  LOW: "text-slate-300 bg-white/5 border-white/10", NONE: "text-slate-400 bg-white/5 border-white/10",
};
const STATUS_CLS = {
  PASSED: "text-[#34E3A6] bg-[#34E3A6]/12 border-[#34E3A6]/30",
  NEEDS_ATTENTION: "text-amber-300 bg-amber-500/12 border-amber-500/30",
  HIGH_PRIORITY: "text-rose-300 bg-rose-500/12 border-rose-500/30",
  EXTERNAL_DATA_REQUIRED: "text-violet-300 bg-violet-500/12 border-violet-500/30",
  INSUFFICIENT_EVIDENCE: "text-slate-400 bg-white/5 border-white/10",
  NOT_APPLICABLE: "text-slate-400 bg-white/5 border-white/10",
  PLANNED: "text-sky-300 bg-sky-500/12 border-sky-500/30",
  RECOMMENDED: "text-sky-300 bg-sky-500/12 border-sky-500/30",
  NOT_YET_VERIFIABLE: "text-slate-400 bg-white/5 border-white/10",
};

const Pill = ({ children, cls }) => (
  <span className={cx("text-[11px] px-2 py-0.5 rounded-full border whitespace-nowrap", cls || "text-slate-300 bg-white/5 border-white/10")}>{children}</span>
);
const Card = ({ title, children, testid, right }) => (
  <div className="osq-card rounded-2xl p-5" data-testid={testid}>
    {title && <div className="flex items-center gap-2 mb-3"><p className="text-xs font-semibold osq-muted uppercase tracking-wide">{title}</p>{right}</div>}
    {children}
  </div>
);

export default function SEOStrategyV2() {
  const [view, setView] = useState("list");
  const [activeId, setActiveId] = useState(null);
  const open = (id) => { setActiveId(id); setView("result"); };
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const oid = params.get("open");
    if (oid) {
      open(oid);
      window.history.replaceState({}, "", window.location.pathname);
    }
  }, []);
  return (
    <div className="max-w-6xl mx-auto" data-testid="seo-strategy-v2">
      {view === "list" && <StrategyList onNew={() => setView("setup")} onOpen={open} />}
      {view === "setup" && <Setup onCancel={() => setView("list")} onReady={open} />}
      {view === "result" && <Result id={activeId} onBack={() => { setActiveId(null); setView("list"); }} />}
    </div>
  );
}

/* ----------------------------------------------------------------- list */
const StrategyList = ({ onNew, onOpen }) => {
  const qc = useQueryClient();
  const { data = [], isLoading } = useQuery({ queryKey: ["osq", "seo-strategies"], queryFn: api.seoStrategies });
  const del = useMutation({ mutationFn: api.deleteSeoStrategyV2, onSuccess: () => qc.invalidateQueries({ queryKey: ["osq", "seo-strategies"] }) });
  return (
    <div>
      <div className="flex items-center justify-between mb-5">
        <div>
          <h1 className="text-2xl font-display font-extrabold flex items-center gap-2"><Target className="h-6 w-6 text-[#34E3A6]" /> SEO Strategy</h1>
          <p className="osq-muted text-sm mt-1">A connected, evidence-driven plan built from your OmniSearchIQ intelligence.</p>
        </div>
        <button onClick={onNew} className="btn-primary text-sm" data-testid="new-strategy-btn"><Plus className="h-4 w-4" /> New strategy</button>
      </div>
      {isLoading ? <Loader2 className="h-6 w-6 animate-spin text-[#34E3A6]" /> : !data.length ? (
        <div className="osq-card rounded-2xl p-10 text-center">
          <span className="flex h-14 w-14 items-center justify-center rounded-2xl bg-[#34E3A6]/12 border border-[#34E3A6]/25 mb-4 mx-auto"><Target className="h-7 w-7 text-[#34E3A6]" /></span>
          <h3 className="text-lg font-display font-bold">Build your first SEO strategy</h3>
          <p className="osq-muted text-sm mt-1 max-w-md mx-auto">We turn your Website Audit, Content Strategy and Competitor Research into one prioritized plan with a 90-day roadmap.</p>
          <button onClick={onNew} className="btn-primary text-sm mt-5 mx-auto"><Plus className="h-4 w-4" /> New strategy</button>
        </div>
      ) : (
        <div className="space-y-2" data-testid="strategy-list">
          {data.map((s) => (
            <div key={s.id} className="osq-card rounded-xl p-4 flex items-center gap-3 hover:border-white/20 cursor-pointer" onClick={() => onOpen(s.id)} data-testid="strategy-row">
              <Target className="h-5 w-5 text-[#34E3A6] shrink-0" />
              <div className="min-w-0 flex-1">
                <p className="font-medium truncate">{s.name}</p>
                <p className="osq-muted text-xs truncate">{titleCase(s.scope)} · {s.website_domain || "Not connected"}</p>
              </div>
              <Pill cls={s.generated ? "text-[#34E3A6] bg-[#34E3A6]/10 border-[#34E3A6]/30" : "text-amber-300 bg-amber-500/10 border-amber-500/30"}>{s.generated ? "Ready" : titleCase(s.status)}</Pill>
              {s.creation_source === "one_step" && <Pill cls="text-sky-300 bg-sky-500/10 border-sky-500/30">One-step</Pill>}
              <button onClick={(e) => { e.stopPropagation(); if (window.confirm("Delete this strategy?")) del.mutate(s.id); }} className="osq-muted hover:text-rose-400" data-testid="delete-strategy-btn"><Trash2 className="h-4 w-4" /></button>
              <ChevronRight className="h-4 w-4 osq-muted" />
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

/* ----------------------------------------------------------------- setup */
const MODES = [
  { id: "existing", label: "Existing Website", icon: Globe, desc: "Diagnose, prioritize and sequence improvements for a live site", active: true },
  { id: "new_website", label: "New / Upcoming Website", icon: Building2, desc: "Pre-launch plan and architecture", active: true },
  { id: "new_product", label: "New Product or Service", icon: FilePlus, desc: "Launch a new offering", active: true },
  { id: "page", label: "Single Page", icon: PenLine, desc: "Optimize one page (existing or planned)", active: true },
];

const Setup = ({ onCancel, onReady }) => {
  const [mode, setMode] = useState(null);
  const [inputMode, setInputMode] = useState("select");
  const [url, setUrl] = useState("");
  const [websiteId, setWebsiteId] = useState("");
  const [sources, setSources] = useState(null);
  const [resolving, setResolving] = useState(false);
  const [name, setName] = useState("");
  const [ctx, setCtx] = useState({ primary_goal: "", target_audience: "", target_geography: "", primary_conversion_goal: "", primary_cta: "", priority_topics: "" });
  const [phase, setPhase] = useState("form");
  const [genMode, setGenMode] = useState(null);
  const [progress, setProgress] = useState({ pct: 1, delayed: false });
  const backendPctRef = useRef(1);

  const pollUntilReady = async (id) => {
    backendPctRef.current = 3;
    setProgress({ pct: 3, delayed: false });
    const started = Date.now();
    const tick = setInterval(() => {
      setProgress((p) => {
        const cap = Math.min(backendPctRef.current + 6, 97);
        return { pct: Math.max(p.pct, Math.min(cap, p.pct + 1)), delayed: Date.now() - started > 210000 };
      });
    }, 700);
    try {
      // eslint-disable-next-line no-constant-condition
      while (true) {
        await new Promise((r) => setTimeout(r, 4000));
        const st = await api.seoStrategyStatus(id);
        if (typeof st.progress_percent === "number") backendPctRef.current = Math.max(backendPctRef.current, st.progress_percent);
        if (st.status === "FAILED") { clearInterval(tick); return "FAILED"; }
        if (st.status !== "GENERATING" && st.status !== "draft") { clearInterval(tick); setProgress({ pct: 100, delayed: false }); return "done"; }
      }
    } catch (e) { clearInterval(tick); throw e; }
  };
  const [err, setErr] = useState("");
  const { data: websites = [] } = useQuery({ queryKey: ["osq", "cs-websites"], queryFn: api.csWebsites });

  const checkSources = async (params) => {
    setResolving(true); setErr(""); setSources(null);
    try {
      const r = await api.seoStrategySources(params);
      setSources(r);
      if (r.found && r.website_id) setWebsiteId(r.website_id);
      if (r.found && r.domain && !name) setName(`${r.domain} SEO Strategy`);
    } catch { setErr("Could not check this website."); } finally { setResolving(false); }
  };

  const create = async () => {
    setErr("");
    if (!sources?.has_intelligence) { setErr("Analyze this website first (Website Audit) before building a strategy."); return; }
    setGenMode("existing");
    setPhase("generating"); setProgress({ pct: 1, delayed: false });
    try {
      const created = await api.createSeoStrategy({ name: name.trim() || "SEO Strategy", mode: "existing",
        scope: "Existing Website", website_id: websiteId || undefined, website_url: websiteId ? undefined : url,
        business_context: { strategy_name: name, ...ctx, priority_topics: (ctx.priority_topics || "").split(",").map((s) => s.trim()).filter(Boolean) } });
      await api.generateSeoStrategyV2(created.id);
      const res = await pollUntilReady(created.id);
      if (res === "FAILED") { setErr("We could not build the strategy. Please try again."); setPhase("form"); return; }
      onReady(created.id);
    } catch (e) {
      const d = e?.response?.data?.detail;
      setErr(d === "WEBSITE_ANALYSIS_REQUIRED" ? "This website needs a Website Audit first." : "Something went wrong. Please try again.");
      setPhase("form");
    }
  };

  const [planCtx, setPlanCtx] = useState({});
  const pset = (k, v) => setPlanCtx((p) => ({ ...p, [k]: v }));

  // Single Page mode (existing live page OR planned page)
  const [spMode, setSpMode] = useState("existing");
  const [spUrl, setSpUrl] = useState("");
  const [spCtx, setSpCtx] = useState({});
  const sset = (k, v) => setSpCtx((p) => ({ ...p, [k]: v }));
  const singlePage = async () => {
    setErr("");
    if (spMode === "existing" && !spUrl.trim()) { setErr("Please enter the page URL."); return; }
    if (spMode === "planned" && !name.trim() && !spCtx.page_name) { setErr("Please give the page a name."); return; }
    setGenMode("single_page");
    setPhase("generating"); setProgress({ pct: 1, delayed: false });
    try {
      const bc = spMode === "planned" ? { page_name: name || spCtx.page_name, ...spCtx } : { ...spCtx };
      const created = await api.seoStrategySinglePage({
        name: (name || spCtx.page_name || "").trim() || undefined,
        single_page_mode: spMode, url: spMode === "existing" ? spUrl.trim() : undefined,
        business_context: bc });
      const res = await pollUntilReady(created.id);
      if (res === "FAILED") { setErr("We could not build the page strategy. Please try again."); setPhase("form"); setGenMode(null); return; }
      onReady(created.id);
    } catch (e) {
      const d = e?.response?.data?.detail;
      setErr(typeof d === "string" ? d : "Something went wrong. Please try again.");
      setPhase("form"); setGenMode(null);
    }
  };

  // One-Step: build a full strategy directly from an unanalyzed URL (bounded crawl -> provisional strategy)
  const selectedWebsite = websites.find((w) => w.website_id === websiteId);
  const oneStepUrl = inputMode === "url" ? url : (selectedWebsite?.url || selectedWebsite?.domain || "");
  const oneStep = async () => {
    setErr("");
    if (!oneStepUrl) { setErr("Please enter a website URL."); return; }
    setGenMode("one_step");
    setPhase("generating"); setProgress({ pct: 1, delayed: false });
    try {
      const created = await api.seoStrategyOneStep({ name: name.trim() || undefined, url: oneStepUrl });
      const res = await pollUntilReady(created.id);
      if (res === "FAILED") { setErr("We could not build the strategy. Please try again."); setPhase("form"); setGenMode(null); return; }
      onReady(created.id);
    } catch (e) {
      const d = e?.response?.data?.detail;
      setErr(typeof d === "string" ? d : "Something went wrong. Please try again.");
      setPhase("form"); setGenMode(null);
    }
  };

  const createPlanning = async () => {
    setErr("");
    if (!name.trim() && !planCtx.brand_name && !planCtx.offering_name) { setErr("Please enter a name."); return; }
    setGenMode(mode);
    setPhase("generating"); setProgress({ pct: 1, delayed: false });
    try {
      const bc = { strategy_name: name, ...planCtx };
      const created = await api.createSeoStrategy({
        name: name.trim() || planCtx.brand_name || planCtx.offering_name || "SEO Strategy",
        mode, business_context: bc,
        website_id: mode === "new_product" && websiteId ? websiteId : undefined });
      await api.generateSeoStrategyV2(created.id);
      const res = await pollUntilReady(created.id);
      if (res === "FAILED") { setErr("We could not build the strategy. Please try again."); setPhase("form"); return; }
      onReady(created.id);
    } catch { setErr("Something went wrong. Please try again."); setPhase("form"); }
  };

  if (phase === "generating") return (
    <div className="osq-card rounded-2xl p-12 text-center" data-testid="strategy-generating">
      <div className="max-w-md mx-auto">
        <Loader2 className="h-8 w-8 animate-spin text-[#34E3A6] mx-auto mb-4" />
        <div className="flex items-center justify-between mb-2 gap-3">
          <p className="font-display font-bold text-base text-left">{labelFor(genMode || mode, progress.pct)}</p>
          <span className="text-[#34E3A6] font-bold tabular-nums" data-testid="progress-pct">{Math.round(progress.pct)}%</span>
        </div>
        <div className="h-2.5 w-full rounded-full bg-white/10 overflow-hidden">
          <div className="h-full rounded-full bg-[#34E3A6] transition-all duration-500" style={{ width: `${progress.pct}%` }} data-testid="progress-bar" />
        </div>
        <p className="osq-muted text-xs mt-3">{progress.delayed ? "Analysis is taking longer than expected. Hang tight, we are still working." : "This runs in the background and usually takes a couple of minutes."}</p>
      </div>
    </div>
  );

  return (
    <div>
      <button onClick={onCancel} className="text-sm osq-muted hover:text-white flex items-center gap-1 mb-3"><ArrowLeft className="h-4 w-4" /> Back</button>
      <h1 className="text-2xl font-display font-extrabold mb-1">What do you want to build a strategy for?</h1>
      <p className="osq-muted text-sm mb-5">Choose a scope. Each produces a meaningfully different strategy.</p>
      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3 mb-6">
        {MODES.map((m) => (
          <button key={m.id} disabled={!m.active} onClick={() => m.active && setMode(m.id)}
            className={cx("text-left rounded-2xl border p-4 transition", mode === m.id ? "border-[#34E3A6] bg-[#34E3A6]/[0.06]" : "border-white/10 bg-white/[0.02]", !m.active && "opacity-45 cursor-not-allowed")}
            data-testid={`mode-${m.id}`}>
            <m.icon className={cx("h-5 w-5 mb-2", mode === m.id ? "text-[#34E3A6]" : "osq-muted")} />
            <p className="font-semibold text-sm">{m.label}</p>
            <p className="osq-muted text-xs mt-1">{m.desc}</p>
            {!m.active && <Pill cls="mt-2 inline-block">Coming soon</Pill>}
          </button>
        ))}
      </div>

      {mode === "existing" && (
        <div className="space-y-5">
          <Card title="Your website" testid="website-picker">
            <div className="flex gap-2 mb-3">
              <button onClick={() => setInputMode("select")} className={cx("text-xs px-3 py-1.5 rounded-lg border", inputMode === "select" ? "border-[#34E3A6] text-[#34E3A6]" : "border-white/10 osq-muted")} data-testid="mode-select">Choose an analyzed website</button>
              <button onClick={() => setInputMode("url")} className={cx("text-xs px-3 py-1.5 rounded-lg border", inputMode === "url" ? "border-[#34E3A6] text-[#34E3A6]" : "border-white/10 osq-muted")} data-testid="mode-url">Enter website URL</button>
            </div>
            {inputMode === "select" ? (
              <select value={websiteId} onChange={(e) => { setWebsiteId(e.target.value); if (e.target.value) checkSources({ website_id: e.target.value }); }}
                className="w-full bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" data-testid="website-select">
                <option value="">Select an analyzed website...</option>
                {websites.map((w) => <option key={w.website_id} value={w.website_id}>{w.domain}{w.has_intelligence ? "" : " (needs analysis)"}</option>)}
              </select>
            ) : (
              <div className="flex gap-2">
                <input value={url} onChange={(e) => setUrl(e.target.value)} placeholder="yourdomain.com" className="flex-1 bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" data-testid="website-url-input" />
                <button onClick={() => { setWebsiteId(""); checkSources({ url }); }} disabled={!url || resolving} className="text-xs px-3 py-2 rounded-lg border border-white/15 hover:border-white/30 disabled:opacity-50" data-testid="resolve-url-btn">{resolving ? <Loader2 className="h-4 w-4 animate-spin" /> : "Check"}</button>
              </div>
            )}
            {sources && (
              <div className="mt-3 text-sm" data-testid="resolve-state">
                {sources.has_intelligence ? (
                  <div>
                    <p className="text-[#34E3A6] flex items-center gap-1.5"><CheckCircle2 className="h-4 w-4" /> {sources.domain} is analyzed and ready.</p>
                    <div className="mt-2 grid grid-cols-2 sm:grid-cols-4 gap-2" data-testid="source-availability">
                      {Object.entries(sources.sources || {}).map(([k, v]) => (
                        <div key={k} className="rounded-lg border border-white/8 bg-white/[0.02] p-2">
                          <p className="text-[11px] osq-muted">{titleCase(k)}</p>
                          <p className={cx("text-xs font-medium", v.included ? "text-[#34E3A6]" : "text-slate-500")}>{v.included ? "Included" : "Not connected"}</p>
                        </div>
                      ))}
                    </div>
                  </div>
                ) : (
                  <div data-testid="one-step-cta" className="space-y-3">
                    <p className="text-amber-300 flex items-center gap-1.5"><AlertTriangle className="h-4 w-4" /> {sources.domain || short(oneStepUrl)} isn't analyzed yet. Build a full SEO strategy directly from the URL, no separate audit needed.</p>
                    <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Strategy name (optional)" className="w-full bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" data-testid="one-step-name" />
                    <button onClick={oneStep} disabled={!oneStepUrl} className="btn-primary" data-testid="one-step-create-btn"><Zap className="h-4 w-4" /> Create SEO Strategy</button>
                    <p className="osq-muted text-[11px]">We crawl a focused set of pages and produce a provisional, evidence-based strategy. Run a full Website Audit later for deeper coverage.</p>
                  </div>
                )}
              </div>
            )}
          </Card>

          {sources?.has_intelligence && (
            <>
              <Card title="Business context (optional)" testid="business-context">
                <div className="grid sm:grid-cols-2 gap-3">
                  <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Strategy name" className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" data-testid="ctx-name" />
                  <select value={ctx.primary_goal} onChange={(e) => setCtx({ ...ctx, primary_goal: e.target.value })} className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" data-testid="ctx-goal">
                    <option value="">Primary business goal...</option>
                    {["Generate Leads", "Increase Sales", "Increase Qualified Organic Traffic", "Improve Brand Visibility", "Expand Into New Markets", "Launch New Product / Service", "Improve Local / Location Visibility", "Build Topical Authority", "Improve Search + AI Discoverability", "Other"].map((g) => <option key={g} value={g}>{g}</option>)}
                  </select>
                  <input value={ctx.target_audience} onChange={(e) => setCtx({ ...ctx, target_audience: e.target.value })} placeholder="Target audience" className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" data-testid="ctx-audience" />
                  <input value={ctx.target_geography} onChange={(e) => setCtx({ ...ctx, target_geography: e.target.value })} placeholder="Target geography" className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" data-testid="ctx-geo" />
                  <input value={ctx.primary_cta} onChange={(e) => setCtx({ ...ctx, primary_cta: e.target.value })} placeholder="Primary CTA (e.g. Book a tour)" className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" data-testid="ctx-cta" />
                  <input value={ctx.priority_topics} onChange={(e) => setCtx({ ...ctx, priority_topics: e.target.value })} placeholder="Priority topics (comma separated)" className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" data-testid="ctx-topics" />
                </div>
              </Card>
              {err && <p className="text-rose-400 text-sm">{err}</p>}
              <button onClick={create} className="btn-primary" data-testid="create-strategy-btn"><Target className="h-4 w-4" /> Create SEO Strategy</button>
            </>
          )}
          {err && !sources?.has_intelligence && <p className="text-rose-400 text-sm">{err}</p>}
        </div>
      )}

      {(mode === "new_website" || mode === "new_product") && (
        <div className="space-y-5" data-testid="planning-form">
          {mode === "new_product" && (
            <Card title="Connect an analyzed website (optional)" testid="plan-connect">
              <p className="osq-muted text-xs mb-2">Connect an already-analyzed site to integrate the new offering into its existing architecture. Leave empty for a standalone launch plan.</p>
              <select value={websiteId} onChange={(e) => setWebsiteId(e.target.value)} className="w-full bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" data-testid="plan-website-select">
                <option value="">No connected website (standalone)</option>
                {websites.filter((w) => w.has_intelligence).map((w) => <option key={w.website_id} value={w.website_id}>{w.domain}</option>)}
              </select>
            </Card>
          )}
          <Card title={mode === "new_website" ? "Business context" : "Offering details"} testid="plan-context">
            <div className="grid sm:grid-cols-2 gap-3">
              <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Strategy name" className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" data-testid="plan-name" />
              <input onChange={(e) => pset(mode === "new_website" ? "brand_name" : "offering_name", e.target.value)} placeholder={mode === "new_website" ? "Website / brand name" : "Product / service name"} className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" data-testid="plan-primary-name" />
              <textarea onChange={(e) => pset("description", e.target.value)} placeholder={mode === "new_website" ? "Business description" : "Description"} className="sm:col-span-2 bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" rows={2} data-testid="plan-desc" />
              {mode === "new_website" && <input onChange={(e) => pset("business_type", e.target.value)} placeholder="Business type" className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" />}
              <input onChange={(e) => pset("products_services", e.target.value)} placeholder={mode === "new_website" ? "Products / services" : "Features / benefits"} className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" />
              <input onChange={(e) => pset("target_audience", e.target.value)} placeholder="Target audience" className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" data-testid="plan-audience" />
              <input onChange={(e) => pset("target_geography", e.target.value)} placeholder="Target geography" className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" />
              <input onChange={(e) => pset("locations", e.target.value)} placeholder="Locations (comma separated)" className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" />
              <select onChange={(e) => pset("primary_goal", e.target.value)} className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" data-testid="plan-goal">
                <option value="">Primary {mode === "new_website" ? "business" : "conversion"} goal...</option>
                {["Generate Leads", "Increase Sales", "Increase Qualified Organic Traffic", "Improve Brand Visibility", "Expand Into New Markets", "Launch New Product / Service", "Build Topical Authority", "Improve Search + AI Discoverability", "Other"].map((g) => <option key={g} value={g}>{g}</option>)}
              </select>
              <input onChange={(e) => pset("primary_cta", e.target.value)} placeholder="Primary CTA" className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" />
              <input onChange={(e) => pset("differentiators", e.target.value)} placeholder="Differentiators / USPs" className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" />
              <input onChange={(e) => pset("seed_keywords", e.target.value)} placeholder="Seed keywords" className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" data-testid="plan-keywords" />
              <input onChange={(e) => pset("commercial_keywords", e.target.value)} placeholder="Commercial keywords" className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" />
              <input onChange={(e) => pset("question_keywords", e.target.value)} placeholder="Question keywords" className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" />
              <input onChange={(e) => pset("priority_topics", e.target.value)} placeholder="Priority / supporting topics" className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" />
              <textarea onChange={(e) => pset("additional_context", e.target.value)} placeholder="Additional context (optional)" className="sm:col-span-2 bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" rows={2} />
            </div>
          </Card>
          {err && <p className="text-rose-400 text-sm">{err}</p>}
          <button onClick={createPlanning} className="btn-primary" data-testid="create-plan-btn"><Target className="h-4 w-4" /> Create {mode === "new_website" ? "Pre-Launch" : "Launch"} Strategy</button>
        </div>
      )}

      {mode === "page" && (
        <div className="space-y-5" data-testid="single-page-form">
          <Card title="What are you working on?" testid="sp-mode">
            <div className="flex gap-2">
              <button onClick={() => setSpMode("existing")} className={cx("text-xs px-3 py-1.5 rounded-lg border", spMode === "existing" ? "border-[#34E3A6] text-[#34E3A6]" : "border-white/10 osq-muted")} data-testid="sp-mode-existing">Existing Page</button>
              <button onClick={() => setSpMode("planned")} className={cx("text-xs px-3 py-1.5 rounded-lg border", spMode === "planned" ? "border-[#34E3A6] text-[#34E3A6]" : "border-white/10 osq-muted")} data-testid="sp-mode-planned">New / Planned Page</button>
            </div>
          </Card>

          {spMode === "existing" ? (
            <Card title="Page details" testid="sp-existing">
              <input value={spUrl} onChange={(e) => setSpUrl(e.target.value)} placeholder="Page URL (e.g. yourdomain.com/service)" className="w-full bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm mb-3" data-testid="sp-url-input" />
              <div className="grid sm:grid-cols-2 gap-3">
                <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Strategy name (optional)" className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" data-testid="sp-name" />
                <input onChange={(e) => sset("primary_goal", e.target.value)} placeholder="Primary business goal (optional)" className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" />
                <input onChange={(e) => sset("conversion_goal", e.target.value)} placeholder="Conversion goal (optional)" className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" />
                <input onChange={(e) => sset("target_audience", e.target.value)} placeholder="Target audience (optional)" className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" />
                <input onChange={(e) => sset("primary_keyword", e.target.value)} placeholder="Primary keyword / topic (optional)" className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" />
                <textarea onChange={(e) => sset("additional_context", e.target.value)} placeholder="Additional context (optional)" className="sm:col-span-2 bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" rows={2} />
              </div>
            </Card>
          ) : (
            <Card title="Planned page brief" testid="sp-planned">
              <div className="grid sm:grid-cols-2 gap-3">
                <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Page name" className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" data-testid="sp-planned-name" />
                <input onChange={(e) => sset("page_type", e.target.value)} placeholder="Page type (e.g. service, guide, product)" className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" />
                <input onChange={(e) => sset("product_service_topic", e.target.value)} placeholder="Product / service / topic" className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" />
                <input onChange={(e) => sset("page_purpose", e.target.value)} placeholder="Page purpose" className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" />
                <input onChange={(e) => sset("target_audience", e.target.value)} placeholder="Target audience" className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" data-testid="sp-planned-audience" />
                <input onChange={(e) => sset("primary_topic", e.target.value)} placeholder="Primary topic" className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" />
                <input onChange={(e) => sset("primary_keyword", e.target.value)} placeholder="Primary keyword / seed" className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" />
                <input onChange={(e) => sset("secondary_keywords", e.target.value)} placeholder="Secondary keywords" className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" />
                <input onChange={(e) => sset("question_keywords", e.target.value)} placeholder="Question keywords" className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" />
                <select onChange={(e) => sset("search_intent", e.target.value)} className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm">
                  <option value="">Search intent...</option>
                  {["Informational", "Commercial", "Transactional", "Navigational", "Comparison"].map((g) => <option key={g} value={g}>{g}</option>)}
                </select>
                <select onChange={(e) => sset("journey_stage", e.target.value)} className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm">
                  <option value="">Journey stage...</option>
                  {["Awareness", "Consideration", "Decision", "Retention"].map((g) => <option key={g} value={g}>{g}</option>)}
                </select>
                <input onChange={(e) => sset("business_goal", e.target.value)} placeholder="Business goal" className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" />
                <input onChange={(e) => sset("conversion_goal", e.target.value)} placeholder="Conversion goal" className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" />
                <input onChange={(e) => sset("primary_cta", e.target.value)} placeholder="Primary CTA" className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" />
                <input onChange={(e) => sset("important_entities", e.target.value)} placeholder="Important entities" className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" />
                <input onChange={(e) => sset("related_urls", e.target.value)} placeholder="Related existing URLs (optional)" className="bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" />
                <textarea onChange={(e) => sset("additional_context", e.target.value)} placeholder="Additional context (optional)" className="sm:col-span-2 bg-white/[0.03] border border-white/10 rounded-lg px-3 py-2 text-sm" rows={2} />
              </div>
            </Card>
          )}
          {err && <p className="text-rose-400 text-sm">{err}</p>}
          <button onClick={singlePage} className="btn-primary" data-testid="sp-create-btn"><PenLine className="h-4 w-4" /> Create Page Strategy</button>
        </div>
      )}
    </div>
  );
};

/* ----------------------------------------------------------------- result */
const TABS = [
  { id: "overview", label: "Overview" }, { id: "technical", label: "Technical SEO" },
  { id: "on_page", label: "On-Page SEO" }, { id: "content", label: "Content" },
  { id: "off_page", label: "Off-Page SEO" }, { id: "aeo", label: "AEO" }, { id: "geo", label: "GEO" },
  { id: "roadmap", label: "90-Day Roadmap" }, { id: "checklist", label: "Master Checklist" },
];

const Result = ({ id, onBack }) => {
  const [tab, setTab] = useState("overview");
  const [focusDim, setFocusDim] = useState(null);
  const [dl, setDl] = useState("");
  const { data, isLoading } = useQuery({
    queryKey: ["osq", "seo-strategy", id], queryFn: () => api.getSeoStrategyV2(id),
    refetchInterval: (q) => (q.state.data?.status === "GENERATING" ? 5000 : false),
  });
  if (isLoading) return <Loader2 className="h-6 w-6 animate-spin text-[#34E3A6]" />;
  const s = data?.strategy;
  if (data?.mode === "single_page") return <SinglePageResult id={id} data={data} onBack={onBack} />;
  const goTo = (t, dim) => { setTab(t); setFocusDim(dim || null); window.scrollTo({ top: 0, behavior: "smooth" }); };
  const doExport = async (fmt) => {
    setDl(fmt);
    try {
      const blob = await api.exportSeoStrategy(id, fmt);
      const u = window.URL.createObjectURL(blob); const a = document.createElement("a");
      a.href = u; a.download = `${(data?.name || "seo-strategy").replace(/[^a-z0-9]+/gi, "-")}.${fmt}`;
      document.body.appendChild(a); a.click(); a.remove(); window.URL.revokeObjectURL(u);
    } catch { /* noop */ } finally { setDl(""); }
  };

  return (
    <div data-testid="seo-result">
      <button onClick={onBack} className="text-sm osq-muted hover:text-white flex items-center gap-1 mb-3"><ArrowLeft className="h-4 w-4" /> All strategies</button>
      <div className="flex items-center gap-2 flex-wrap mb-4">
        <h1 className="text-2xl font-display font-extrabold">{data?.name}</h1>
        <Pill cls="text-slate-300 bg-white/5 border-white/10">{titleCase(s?.scope || data?.scope)}</Pill>
        <span className="text-xs osq-muted flex items-center gap-1"><Globe className="h-3 w-3" />{data?.website_domain}</span>
        {s && <ExportMenu onExport={doExport} dl={dl} />}
      </div>
      {data?.status === "GENERATING" && !s ? (
        <div className="osq-card rounded-2xl p-12 text-center" data-testid="seo-generating">
          <Loader2 className="h-8 w-8 animate-spin text-[#34E3A6] mx-auto mb-4" />
          <div className="max-w-md mx-auto">
            <div className="flex items-center justify-between mb-2 gap-3">
              <p className="font-semibold text-left">{labelFor(data?.mode, data?.progress_percent || 3)}</p>
              <span className="text-[#34E3A6] font-bold tabular-nums">{Math.round(data?.progress_percent || 3)}%</span>
            </div>
            <div className="h-2.5 w-full rounded-full bg-white/10 overflow-hidden"><div className="h-full rounded-full bg-[#34E3A6] transition-all duration-500" style={{ width: `${data?.progress_percent || 3}%` }} /></div>
          </div>
        </div>
      ) : !s ? <div className="osq-card rounded-2xl p-8 text-center osq-muted text-sm">This strategy has not been generated yet.</div> : (
        <>
          {data?.status === "GENERATING" && (
            <div className="rounded-xl border border-[#34E3A6]/30 bg-[#34E3A6]/[0.06] px-4 py-3 mb-4 flex items-center gap-3" data-testid="seo-regen-banner">
              <Loader2 className="h-4 w-4 animate-spin text-[#34E3A6]" />
              <span className="text-sm font-medium">Updating strategy</span>
              <span className="text-sm osq-muted">{labelFor(data?.mode, data?.progress_percent || 3)}</span>
              <span className="ml-auto text-[#34E3A6] font-bold text-sm tabular-nums">{Math.round(data?.progress_percent || 3)}%</span>
            </div>
          )}
          <div className="flex gap-1 overflow-x-auto border-b border-white/10 mb-5 -mx-1 px-1">
            {TABS.map((t) => (
              <button key={t.id} onClick={() => goTo(t.id)} className={cx("px-3 py-2 text-sm whitespace-nowrap border-b-2 -mb-px", tab === t.id ? "border-[#34E3A6] text-[#34E3A6]" : "border-transparent osq-muted hover:text-white")} data-testid={`tab-${t.id}`}>{t.label}</button>
            ))}
          </div>
          {tab === "overview" && <Overview s={s} avail={s.source_availability} goTo={goTo} creationSource={data?.creation_source} />}
          {["technical", "on_page", "content", "aeo", "geo"].includes(tab) && <DimensionTab s={s} tabId={tab} focusDim={focusDim} />}
          {tab === "off_page" && <OffPageTab s={s} />}
          {tab === "roadmap" && <RoadmapTab s={s} />}
          {tab === "checklist" && <ChecklistTab s={s} />}
        </>
      )}
    </div>
  );
};

const SP_TABS = [
  { id: "overview", label: "Overview" }, { id: "on_page", label: "On-Page" },
  { id: "content", label: "Content" }, { id: "aeo", label: "AEO" }, { id: "geo", label: "GEO" },
  { id: "technical", label: "Technical" }, { id: "internal_links", label: "Internal Links" },
  { id: "checklist", label: "Page Checklist" },
];
const SP_STATUS_CLS = { ...STATUS_CLS, REQUIRED_BEFORE_PUBLISH: "text-rose-300 bg-rose-500/12 border-rose-500/30",
  READY: "text-[#34E3A6] bg-[#34E3A6]/12 border-[#34E3A6]/30", NEEDS_DEFINITION: "text-amber-300 bg-amber-500/12 border-amber-500/30",
  LIMITED_COVERAGE: "text-slate-400 bg-white/5 border-white/10" };

const KV = ({ k, v }) => v ? <div className="mb-2"><p className="text-[11px] osq-muted uppercase tracking-wide">{k}</p><p className="text-sm mt-0.5">{v}</p></div> : null;
const List = ({ title, items }) => (items && items.length) ? (
  <div className="mb-3"><p className="text-xs font-semibold osq-muted uppercase tracking-wide mb-1">{title}</p>
    <ul className="space-y-1">{items.map((x, i) => <li key={i} className="text-sm flex gap-2"><span className="text-[#34E3A6]">-</span><span>{x}</span></li>)}</ul></div>
) : null;

const SinglePageResult = ({ id, data, onBack }) => {
  const [tab, setTab] = useState("overview");
  const [dl, setDl] = useState("");
  const s = data?.strategy;
  const doExport = async (fmt) => {
    setDl(fmt);
    try {
      const blob = await api.exportSeoStrategy(id, fmt);
      const u = window.URL.createObjectURL(blob); const a = document.createElement("a");
      a.href = u; a.download = `${(data?.name || "page-strategy").replace(/[^a-z0-9]/gi, "-")}.${fmt}`;
      document.body.appendChild(a); a.click(); a.remove(); window.URL.revokeObjectURL(u);
    } catch { /* ignore */ } finally { setDl(""); }
  };
  const ov = s?.overall || {};
  const ps = s?.page_summary || {};
  const planned = ov.planning_readiness;
  return (
    <div data-testid="single-page-result">
      <button onClick={onBack} className="text-sm osq-muted hover:text-white flex items-center gap-1 mb-3"><ArrowLeft className="h-4 w-4" /> Back</button>
      <div className="flex items-center gap-2 flex-wrap mb-4">
        <h1 className="text-2xl font-display font-extrabold">{data?.name}</h1>
        <Pill cls="text-sky-300 bg-sky-500/10 border-sky-500/30">Single Page</Pill>
        {data?.page_url && <span className="text-xs osq-muted flex items-center gap-1"><Globe className="h-3 w-3" />{short(data.page_url)}</span>}
        {s && <ExportMenu onExport={doExport} dl={dl} />}
      </div>
      {data?.status === "GENERATING" && !s ? (
        <div className="osq-card rounded-2xl p-12 text-center" data-testid="sp-generating">
          <Loader2 className="h-8 w-8 animate-spin text-[#34E3A6] mx-auto mb-4" />
          <div className="max-w-md mx-auto">
            <div className="flex items-center justify-between mb-2 gap-3">
              <p className="font-semibold text-left">{labelFor("single_page", data?.progress_percent || 3)}</p>
              <span className="text-[#34E3A6] font-bold tabular-nums" data-testid="sp-progress-pct">{Math.round(data?.progress_percent || 3)}%</span>
            </div>
            <div className="h-2.5 w-full rounded-full bg-white/10 overflow-hidden"><div className="h-full rounded-full bg-[#34E3A6] transition-all duration-500" style={{ width: `${data?.progress_percent || 3}%` }} data-testid="sp-progress-bar" /></div>
          </div>
        </div>
      ) : !s ? <div className="osq-card rounded-2xl p-8 text-center osq-muted text-sm">{data?.status === "FAILED" ? "We could not build this page strategy." : "This strategy has not been generated yet."}</div> : (
        <>
          <div className="flex gap-1 overflow-x-auto border-b border-white/10 mb-5 -mx-1 px-1">
            {SP_TABS.map((t) => (
              <button key={t.id} onClick={() => { setTab(t.id); window.scrollTo({ top: 0, behavior: "smooth" }); }} className={cx("px-3 py-2 text-sm whitespace-nowrap border-b-2 -mb-px", tab === t.id ? "border-[#34E3A6] text-[#34E3A6]" : "border-transparent osq-muted hover:text-white")} data-testid={`sp-tab-${t.id}`}>{t.label}</button>
            ))}
          </div>

          {tab === "overview" && (
            <div className="space-y-4" data-testid="sp-overview">
              <div className="osq-card rounded-2xl p-6 flex flex-col md:flex-row gap-6">
                <div className="shrink-0 flex flex-col items-center justify-center">
                  {planned ? (
                    <div className="h-28 w-28 rounded-full border-4 border-[#34E3A6]/40 flex flex-col items-center justify-center text-center"><MapIcon className="h-6 w-6 text-[#34E3A6]" /><p className="text-[10px] osq-muted mt-1 px-2">Planning Readiness</p></div>
                  ) : <ScoreDonut value={ov.page_score} status={ov.score_status} />}
                  <p className="text-xs mt-2 font-semibold" style={{ color: band(ov.page_score || 0).color }}>{ov.score_label}</p>
                  {!planned && ov.score_status && ov.score_status !== "ESTABLISHED" && <Pill cls="text-amber-300 bg-amber-500/12 border-amber-500/30 mt-1">{titleCase(ov.score_status)}</Pill>}
                </div>
                <div className="flex-1">
                  <p className="font-display font-bold mb-1">{planned ? "Page Planning Readiness" : "Page Search Readiness"}</p>
                  {ps.summary && <p className="text-sm mb-3">{ps.summary}</p>}
                  <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-x-6">
                    <KV k="Page type" v={ps.page_type} /><KV k="Page purpose" v={ps.page_purpose} />
                    <KV k="Primary topic" v={ps.primary_topic} /><KV k="Primary intent" v={ps.primary_intent} />
                    <KV k="Journey stage" v={ps.journey_stage} /><KV k="Business goal" v={ps.business_goal} />
                    <KV k="Conversion goal" v={ps.conversion_goal} />
                  </div>
                </div>
              </div>
              {(s.top_priorities || []).length > 0 && (
                <Card title="Top Priorities" testid="sp-priorities">
                  <div className="space-y-2">{s.top_priorities.map((tp, i) => (
                    <div key={i} className="flex items-start gap-2"><Pill cls={PRIORITY_CLS[tp.priority] || PRIORITY_CLS.LOW}>{tp.priority}</Pill><div><p className="text-sm font-medium">{tp.title}</p><p className="osq-muted text-xs">{tp.why}</p></div></div>
                  ))}</div>
                </Card>
              )}
              <div className="grid md:grid-cols-2 gap-4">
                <Card title="Quick Wins"><List title="" items={s.quick_wins} /></Card>
                <Card title="Strengths"><List title="" items={s.strengths} /></Card>
              </div>
              <Card title="Needs Attention"><List title="" items={s.needs_attention} /></Card>
              {(s.advanced_opportunities || []).length > 0 && (
                <Card title="Advanced Opportunities" right={<span className="text-[11px] osq-muted">Things standard audits often miss</span>} testid="sp-advanced">
                  <div className="space-y-3">{s.advanced_opportunities.map((ao, i) => (
                    <div key={i} className="rounded-xl border border-white/8 bg-white/[0.02] p-3">
                      <div className="flex items-center gap-2 mb-1"><Pill cls={PRIORITY_CLS[ao.priority] || PRIORITY_CLS.LOW}>{ao.priority}</Pill><p className="text-sm font-semibold">{ao.title}</p></div>
                      <p className="text-sm osq-muted">{ao.observation}</p>
                      <p className="text-xs mt-1"><b>Why missed:</b> {ao.why_easy_to_miss}</p>
                      <p className="text-xs"><b>Consequence:</b> {ao.strategic_consequence}</p>
                      <p className="text-xs mt-1 text-[#34E3A6]"><b>Action:</b> {ao.recommended_action}</p>
                    </div>
                  ))}</div>
                </Card>
              )}
              {(s.execution_plan || []).length > 0 && (
                <Card title="Execution Plan" testid="sp-execution">
                  <div className="space-y-2">{s.execution_plan.map((e, i) => (
                    <div key={i} className="flex items-start gap-2"><Pill cls="text-sky-300 bg-sky-500/10 border-sky-500/30">{titleCase(e.phase)}</Pill><div><p className="text-sm font-medium">{e.task} <span className="osq-muted text-xs">({e.owner_type}, {titleCase(e.effort)} effort)</span></p><p className="osq-muted text-xs">{e.reason}</p>{e.acceptance_criteria && <p className="text-[11px] mt-0.5"><b>Acceptance:</b> {e.acceptance_criteria}</p>}</div></div>
                  ))}</div>
                </Card>
              )}
            </div>
          )}

          {tab === "on_page" && (
            <div className="space-y-4" data-testid="sp-onpage">
              <Card title="Page Category Health">
                <div className="grid sm:grid-cols-2 gap-2">{(s.dimensions || []).map((d, i) => (
                  <div key={i} className="rounded-xl border border-white/8 bg-white/[0.02] p-3">
                    <div className="flex items-center justify-between"><p className="text-sm font-medium">{d.dimension}</p><Pill cls={SP_STATUS_CLS[d.rating] || "text-slate-300 bg-white/5 border-white/10"}>{titleCase(d.rating)}{d.score != null ? ` · ${d.score}` : ""}</Pill></div>
                    <p className="osq-muted text-xs mt-1">{d.why}</p>
                    {d.recommended_action && <p className="text-xs mt-1 text-[#34E3A6]">{d.recommended_action}</p>}
                  </div>
                ))}</div>
              </Card>
              <Card title="On-Page Strategy" testid="sp-onpage-detail">
                <KV k="Suggested URL" v={s.on_page?.suggested_url} />
                <KV k="Suggested meta title" v={s.on_page?.suggested_meta_title} /><KV k="Title strategy" v={s.on_page?.title_strategy} />
                <KV k="Suggested meta description" v={s.on_page?.suggested_meta_description} /><KV k="Meta description strategy" v={s.on_page?.meta_description_strategy} />
                <KV k="Suggested H1" v={s.on_page?.suggested_h1} /><KV k="H1 strategy" v={s.on_page?.h1_strategy} />
                <List title="Heading architecture" items={s.on_page?.heading_architecture} />
                <KV k="Intent alignment" v={s.on_page?.intent_alignment} /><KV k="Audience clarity" v={s.on_page?.audience_clarity} />
                <KV k="CTA alignment" v={s.on_page?.cta_alignment} /><KV k="Differentiation" v={s.on_page?.differentiation} />
                <KV k="Conversion alignment" v={s.on_page?.conversion_alignment} />
              </Card>
            </div>
          )}

          {tab === "content" && (
            <Card title="Content Strategy" testid="sp-content">
              <KV k="Content objective" v={s.content?.content_objective} /><KV k="Audience need" v={s.content?.audience_need} />
              <List title="Supporting topics" items={s.content?.supporting_topics} />
              <List title="Semantic concepts" items={s.content?.semantic_concepts} />
              {(s.content?.recommended_sections || []).length > 0 && (
                <div className="mb-3"><p className="text-xs font-semibold osq-muted uppercase tracking-wide mb-1">Recommended sections</p>
                  <div className="space-y-1">{s.content.recommended_sections.map((sec, i) => (
                    <div key={i} className="flex items-start gap-2 text-sm"><Pill cls="text-[#34E3A6] bg-[#34E3A6]/10 border-[#34E3A6]/30">{sec.action}</Pill><span><b>{sec.section}</b> — {sec.purpose}</span></div>
                  ))}</div></div>
              )}
              <List title="Questions to answer" items={s.content?.questions_to_answer} />
              <List title="Entities to cover" items={s.content?.entities_to_cover} />
              <List title="Trust requirements" items={s.content?.trust_requirements} />
              <List title="First-party opportunities" items={s.content?.first_party_opportunities} />
              <KV k="Differentiation" v={s.content?.differentiation} /><KV k="CTA guidance" v={s.content?.cta_guidance} />
            </Card>
          )}

          {tab === "aeo" && (
            <div className="space-y-3" data-testid="sp-aeo">
              {(s.aeo || []).length === 0 ? <Card><p className="osq-muted text-sm">No AEO opportunities identified for this page.</p></Card> :
                s.aeo.map((a, i) => (
                  <Card key={i}>
                    <div className="flex items-center gap-2 mb-1"><Pill cls={PRIORITY_CLS[a.priority] || PRIORITY_CLS.LOW}>{a.priority}</Pill><p className="text-sm font-semibold">{a.question}</p></div>
                    <KV k="Current state" v={a.current_state} /><KV k="Recommended answer approach" v={a.recommended_answer_approach} />
                    <KV k="Suggested placement" v={a.suggested_placement} /><KV k="Recommended format" v={a.recommended_format} />
                    <KV k="Why it matters" v={a.why_it_matters} />
                  </Card>
                ))}
            </div>
          )}

          {tab === "geo" && (
            <div className="space-y-3" data-testid="sp-geo">
              {(s.geo || []).length === 0 ? <Card><p className="osq-muted text-sm">No GEO signals identified for this page.</p></Card> :
                s.geo.map((g, i) => (
                  <Card key={i}>
                    <div className="flex items-center gap-2 mb-1"><Pill cls={PRIORITY_CLS[g.priority] || PRIORITY_CLS.LOW}>{g.priority}</Pill><p className="text-sm font-semibold">{g.signal}</p></div>
                    <KV k="Current state" v={g.current_state} /><KV k="Recommended improvement" v={g.recommended_improvement} />
                    <KV k="What stronger looks like" v={g.stronger_implementation} />
                  </Card>
                ))}
              {(s.structured_data || []).length > 0 && (
                <Card title="Structured Data">
                  {s.structured_data.map((sd, i) => (<div key={i} className="mb-2"><p className="text-sm font-medium">{sd.recommended_type}</p><p className="osq-muted text-xs">{sd.why_applicable}</p><p className="text-xs">Requires: {sd.required_content}</p></div>))}
                </Card>
              )}
            </div>
          )}

          {tab === "technical" && (
            <div className="space-y-3" data-testid="sp-technical">
              {(s.technical || []).length === 0 ? <Card><p className="osq-muted text-sm">No page-level technical items.</p></Card> :
                s.technical.map((t, i) => (
                  <Card key={i}><div className="flex items-center gap-2 mb-1"><Pill cls={PRIORITY_CLS[t.priority] || PRIORITY_CLS.LOW}>{t.priority}</Pill><p className="text-sm font-semibold">{t.signal}</p></div><KV k="State" v={t.state} /><KV k="Requirement" v={t.requirement} /></Card>
                ))}
            </div>
          )}

          {tab === "internal_links" && (
            <Card title="Internal Link Strategy" testid="sp-internal-links">
              {s.internal_links?.note && <p className="osq-muted text-xs mb-3">{s.internal_links.note}</p>}
              <p className="text-xs font-semibold osq-muted uppercase tracking-wide mb-1">Links in</p>
              {(s.internal_links?.links_in || []).length === 0 ? <p className="osq-muted text-sm mb-3">None proposed.</p> :
                <div className="space-y-1 mb-4">{s.internal_links.links_in.map((l, i) => (<div key={i} className="text-sm flex items-start gap-2"><Pill cls={PRIORITY_CLS[l.priority] || PRIORITY_CLS.LOW}>{l.priority}</Pill><span><b>{l.source}</b> ({l.relationship}){l.proposed ? " · proposed" : ""} — {l.why_natural}. Anchor: {l.anchor_direction}</span></div>))}</div>}
              <p className="text-xs font-semibold osq-muted uppercase tracking-wide mb-1">Links out</p>
              {(s.internal_links?.links_out || []).length === 0 ? <p className="osq-muted text-sm">None proposed.</p> :
                <div className="space-y-1">{s.internal_links.links_out.map((l, i) => (<div key={i} className="text-sm flex items-start gap-2"><Pill cls={PRIORITY_CLS[l.priority] || PRIORITY_CLS.LOW}>{l.priority}</Pill><span><b>{l.target}</b> ({l.relationship}){l.proposed ? " · proposed" : ""} — {l.why_natural}. Anchor: {l.anchor_direction}</span></div>))}</div>}
            </Card>
          )}

          {tab === "checklist" && (
            <Card title="Page Checklist" testid="sp-checklist">
              <div className="space-y-2">{(s.checklist || []).map((c, i) => (
                <div key={i} className="rounded-xl border border-white/8 bg-white/[0.02] p-3" data-testid="sp-checklist-item">
                  <div className="flex items-center gap-2 flex-wrap"><Pill cls={SP_STATUS_CLS[c.status] || "text-slate-300 bg-white/5 border-white/10"}>{titleCase(c.status)}</Pill><Pill>{c.group}</Pill>{c.priority && c.priority !== "NONE" && <Pill cls={PRIORITY_CLS[c.priority] || PRIORITY_CLS.LOW}>{c.priority}</Pill>}<p className="text-sm font-medium">{c.checkpoint}</p></div>
                  {c.what_we_found && <p className="osq-muted text-xs mt-1">{c.what_we_found}</p>}
                  {c.recommended_action && <p className="text-xs mt-1 text-[#34E3A6]">{c.recommended_action}</p>}
                  {c.acceptance_criteria && <p className="text-[11px] mt-0.5 osq-muted"><b>Acceptance:</b> {c.acceptance_criteria}</p>}
                </div>
              ))}</div>
            </Card>
          )}
        </>
      )}
    </div>
  );
};

const ExportMenu = ({ onExport, dl }) => {
  const [open, setOpen] = useState(false);
  return (
    <div className="ml-auto relative">
      <button onClick={() => setOpen((o) => !o)} className="text-xs px-3 py-1.5 rounded-lg border border-white/15 osq-muted hover:text-white hover:border-white/30 flex items-center gap-1.5" data-testid="export-menu-btn">
        {dl ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Download className="h-3.5 w-3.5" />} Export</button>
      {open && (
        <div className="absolute right-0 mt-1 w-40 rounded-lg border border-white/12 bg-[#0d1420] shadow-xl z-20 overflow-hidden" data-testid="export-dropdown">
          {[["pdf", "Download PDF"], ["csv", "Export CSV"], ["xlsx", "Export XLSX"]].map(([f, l]) => (
            <button key={f} onClick={() => { setOpen(false); onExport(f); }} className="w-full text-left px-3 py-2 text-sm hover:bg-white/5" data-testid={`export-${f}`}>{l}</button>
          ))}
        </div>
      )}
    </div>
  );
};

const Init = ({ it }) => (
  <details className="rounded-xl border border-white/8 bg-white/[0.02]" data-testid="initiative-row">
    <summary className="cursor-pointer p-3 flex items-center gap-2 flex-wrap list-none">
      <Pill cls={PRIORITY_CLS[it.priority]}>{it.priority}</Pill>
      {it.quick_win && <Pill cls="text-[#34E3A6] bg-[#34E3A6]/12 border-[#34E3A6]/30 flex items-center gap-1"><Zap className="h-3 w-3" /> Quick win</Pill>}
      <span className="font-medium text-sm flex-1 min-w-[160px]">{it.title}</span>
      <span className="osq-muted text-[11px]">{it.execution_type} · impact {titleCase(it.impact)} · effort {titleCase(it.effort)} · score {it.opportunity_score}</span>
      <ChevronRight className="h-4 w-4 osq-muted" />
    </summary>
    <div className="px-3 pb-3 text-xs osq-muted space-y-1.5">
      <p><b className="text-slate-300">Objective:</b> {it.objective}</p>
      <p><b className="text-slate-300">Why:</b> {it.rationale}</p>
      {it.what_we_found && <p><b className="text-slate-300">What we found:</b> {it.what_we_found}</p>}
      <p><b className="text-[#34E3A6]">First step:</b> {it.first_step}</p>
      <p><b className="text-slate-300">Expected outcome:</b> {it.expected_outcome}</p>
      <p><b className="text-slate-300">Acceptance:</b> {it.acceptance_criteria}</p>
      {it.target_pages?.length > 0 && <p><b className="text-slate-300">Target pages:</b> {it.target_pages.slice(0, 4).map(short).join(", ")}</p>}
      <div className="flex flex-wrap gap-1.5 pt-1">
        {it.supported_by_multiple && <Pill cls="text-[#34E3A6] bg-[#34E3A6]/10 border-[#34E3A6]/30 flex items-center gap-1"><Layers className="h-3 w-3" /> Supported by {it.reinforcement_count} analyses</Pill>}
        {(it.evidence_sources || []).map((e) => <Pill key={e}>{e}</Pill>)}
        <Pill>Verify: {titleCase(it.verification_method)}</Pill>
        <Pill>Owner: {it.owner_type}</Pill>
      </div>
    </div>
  </details>
);

const Overview = ({ s, avail, goTo, creationSource }) => {
  const es = s.executive_summary || {};
  const ov = s.overall || {};
  const byId = (ids) => (ids || []).map((i) => s.initiatives.find((x) => x.initiative_id === i)).filter(Boolean);
  return (
    <div className="space-y-6">
      <Card title="Strategy intelligence sources" testid="cr-sources">
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
          {Object.entries(avail || {}).map(([k, v]) => (
            <div key={k} className="rounded-lg border border-white/8 bg-white/[0.02] p-2.5">
              <p className="text-[11px] osq-muted">{titleCase(k)}</p>
              <p className={cx("text-xs font-medium", v.included ? "text-[#34E3A6]" : "text-slate-500")}>{v.included ? "Included" : "Not connected"}</p>
            </div>
          ))}
        </div>
      </Card>

      <Card title="Executive summary" testid="exec-summary">
        <div className="grid sm:grid-cols-2 gap-x-6 gap-y-3 text-sm">
          {[["Current position", "current_position"], ["Biggest constraint", "biggest_constraint"], ["Biggest opportunity", "biggest_opportunity"], ["Strategic focus", "strategic_focus"], ["First priority", "first_priority"], ["90-day outcome", "ninety_day_outcome"]].map(([l, k]) => (
            <div key={k}><p className="text-[11px] osq-muted uppercase tracking-wide">{l}</p><p className="mt-0.5">{es[k]}</p></div>
          ))}
        </div>
      </Card>

      <div className="osq-card rounded-2xl p-6 flex flex-col md:flex-row items-center gap-8" data-testid="search-presence">
        {ov.planning_readiness ? (
          <div className="shrink-0 h-32 w-32 rounded-full border-4 border-[#34E3A6]/40 flex flex-col items-center justify-center text-center">
            <MapIcon className="h-7 w-7 text-[#34E3A6]" />
            <p className="text-[11px] osq-muted mt-1 px-2">Planning Readiness</p>
          </div>
        ) : <ScoreDonut value={ov.search_presence_score} status={ov.score_status} />}
        <div className="flex-1 w-full">
          {ov.planning_readiness ? (
            <>
              <p className="font-display font-bold mb-1">Planning Readiness — <span className="text-[#34E3A6]">{ov.score_label}</span></p>
              <p className="osq-muted text-xs mb-2">This is a pre-launch plan built from your business context. Category readiness is shown as planned actions, not audit scores.</p>
            </>
          ) : (
          <>
          <p className="font-display font-bold mb-1 flex items-center gap-2 flex-wrap">
            <span>Search Presence — <span style={{ color: band(ov.search_presence_score || 0).color }}>{ov.score_label}</span></span>
            {ov.score_status && ov.score_status !== "ESTABLISHED" && (
              <Pill cls="text-amber-300 bg-amber-500/12 border-amber-500/30" >{ov.status_label || titleCase(ov.score_status)}</Pill>
            )}
          </p>
          {creationSource === "one_step" && (
            <p className="osq-muted text-xs mb-2" data-testid="one-step-provisional-note">Built in one step from a focused crawl of your site. Scores are <b className="text-amber-300">Provisional</b> and based on a bounded sample of pages. Run a full Website Audit for deeper, established coverage.</p>
          )}
          <p className="osq-muted text-xs mb-2">Analysis coverage {Math.round((ov.analysis_coverage || 0) * 100)}% · Confidence {ov.confidence}. Coverage and confidence are separate from the score.</p>
          </>
          )}
          {s.page_intel_summary?.pages_analyzed > 0 && (
            <div className="text-[11px] osq-muted mb-3 rounded-lg border border-white/8 bg-white/[0.02] px-3 py-2" data-testid="deep-analysis-note">
              <b className="text-slate-300">Deep analysis:</b> {s.page_intel_summary.pages_analyzed} priority pages analyzed
              {s.page_intel_summary.eligible_pages ? ` (${s.page_intel_summary.pages_analyzed} of ${s.page_intel_summary.eligible_pages} eligible pages deeply analyzed).` : "."}
              {s.page_intel_summary.dim_coverage?.aeo != null && ` AEO signal coverage ${Math.round(s.page_intel_summary.dim_coverage.aeo * 100)}% and GEO ${Math.round((s.page_intel_summary.dim_coverage.geo || 0) * 100)}% across analyzed priority pages.`}
              {!s.page_intel_summary.representative && " Category scores from deep analysis are shown as Provisional until more of the site is analyzed."}
            </div>
          )}
          <div className="grid grid-cols-2 md:grid-cols-3 gap-2" data-testid="score-cards">
            {(s.dimensions || []).map((d) => (
              <button key={d.dimension} onClick={() => goTo(d.tab, d.dimension)} className="text-left rounded-xl border border-white/8 bg-white/[0.02] p-3 hover:border-[#34E3A6]/40 transition" data-testid={`score-card-${d.dimension.replace(/[^a-z]/gi, "-").toLowerCase()}`}>
                <div className="flex items-center justify-between">
                  <span className="text-xs font-medium">{d.dimension}</span>
                  <span className="text-sm font-bold" style={{ color: d.score != null ? band(d.score).color : "#64748b" }}>{d.score != null ? d.score : "—"}</span>
                </div>
                <div className="mt-1.5 h-1 rounded-full bg-white/8 overflow-hidden"><div className="h-full rounded-full" style={{ width: `${d.score || 0}%`, background: d.score != null ? band(d.score).color : "#334155" }} /></div>
                <p className="text-[10px] osq-muted mt-1">{covLabel(d)}</p>
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="grid lg:grid-cols-2 gap-4">
        <Card title="Top 5 priorities" testid="top-priorities">
          <div className="space-y-2">{byId(s.top_priorities).map((it) => <Init key={it.initiative_id} it={it} />)}</div>
        </Card>
        <Card title="Quick wins" testid="quick-wins">
          {byId(s.quick_wins).length ? <div className="space-y-2">{byId(s.quick_wins).map((it) => <Init key={it.initiative_id} it={it} />)}</div> : <p className="osq-muted text-sm">No low-effort quick wins identified right now.</p>}
        </Card>
      </div>

      <Card title="Strategic pillars" testid="pillars">
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {(s.pillars || []).map((p, i) => (
            <div key={i} className="rounded-xl border border-white/8 bg-white/[0.02] p-3">
              <div className="flex items-center gap-2 mb-1"><Pill cls={PRIORITY_CLS[p.priority]}>{p.priority}</Pill><p className="font-medium text-sm">{p.name}</p></div>
              <p className="osq-muted text-xs">{p.objective}</p>
              <p className="osq-muted text-[11px] mt-1">Goal: {p.business_goal}</p>
            </div>
          ))}
        </div>
      </Card>

      {(s.deprioritize || []).length > 0 && (
        <Card title="Not recommended right now" testid="deprioritize">
          <div className="space-y-1.5">{s.deprioritize.map((d, i) => <p key={i} className="text-sm"><b className="text-slate-300">{d.item}</b> <span className="osq-muted">— {d.why_not_now}</span></p>)}</div>
        </Card>
      )}

      {(s.advanced_opportunities || []).length > 0 && (
        <Card title="Advanced opportunities" testid="advanced-opportunities" right={<span className="text-[11px] osq-muted ml-auto">Things standard audits often miss</span>}>
          <div className="space-y-2">{s.advanced_opportunities.map((ao) => (
            <details key={ao.advanced_id} className="rounded-xl border border-white/8 bg-white/[0.02]" data-testid="advanced-opp-row">
              <summary className="cursor-pointer list-none flex items-center gap-2 flex-wrap p-3">
                <Lightbulb className="h-4 w-4 text-[#34E3A6] shrink-0" />
                <Pill cls={PRIORITY_CLS[ao.priority]}>{ao.priority}</Pill>
                <span className="font-medium text-sm flex-1 min-w-[160px]">{ao.title}</span>
                <span className="osq-muted text-[11px]">{titleCase(ao.category)} · effort {titleCase(ao.effort)}</span>
                <ChevronRight className="h-4 w-4 osq-muted" />
              </summary>
              <div className="px-3 pb-3 text-xs osq-muted space-y-1.5">
                <p><b className="text-slate-300">Observation:</b> {ao.observation}</p>
                <p><b className="text-slate-300">Why it is easy to miss:</b> {ao.why_easy_to_miss}</p>
                <p><b className="text-slate-300">Strategic consequence:</b> {ao.strategic_consequence}</p>
                <p><b className="text-[#34E3A6]">Recommended action:</b> {ao.recommended_action}</p>
                <p><b className="text-[#34E3A6]">First step:</b> {ao.first_step}</p>
                {ao.affected_scope && <p><b className="text-slate-300">Affected:</b> {ao.affected_scope}</p>}
              </div>
            </details>
          ))}</div>
        </Card>
      )}

      <RoadmapTab s={s} preview />
      <Card title="Master checklist preview" testid="checklist-preview" right={<span className="text-[11px] osq-muted ml-auto">{Object.entries(s.checklist_counts || {}).map(([k, v]) => `${titleCase(k)} ${v}`).join(" · ")}</span>}>
        <p className="osq-muted text-sm">Open the Master Checklist tab for all {(s.checklist || []).length} checks with filters.</p>
      </Card>
    </div>
  );
};

const DimensionTab = ({ s, tabId, focusDim }) => {
  const dims = (s.dimensions || []).filter((d) => d.tab === tabId);
  const catName = { technical: "Technical", on_page: "On-Page", content: "Content", aeo: "AEO", geo: "GEO" }[tabId];
  const inits = (s.initiatives || []).filter((i) => i.category === catName);
  const checks = (s.checklist || []).filter((c) => c.category === catName);
  return (
    <div className="space-y-5" data-testid={`dim-tab-${tabId}`}>
      {dims.map((d) => (
        <div key={d.dimension} className={cx("osq-card rounded-2xl p-5", focusDim === d.dimension && "ring-1 ring-[#34E3A6]/50")} data-testid={`dimension-${d.dimension.replace(/[^a-z]/gi, "-").toLowerCase()}`}>
          <div className="flex items-center gap-3 flex-wrap mb-3">
            <h3 className="font-display font-bold">{d.dimension}</h3>
            {d.score != null && <span className="text-lg font-bold" style={{ color: band(d.score).color }}>{d.score}</span>}
            <Pill cls="text-slate-300 bg-white/5 border-white/10">{covLabel(d)}</Pill>
            <Pill>{d.status_label || titleCase(d.score_status || "")}</Pill>
            <span className="osq-muted text-[11px] ml-auto">Coverage {Math.round((d.coverage || 0) * 100)}% · Confidence {d.confidence_score}</span>
          </div>
          {d.check_summary?.applicable > 0 && (
            <p className="text-[11px] osq-muted mb-2" data-testid="why-this-score">
              <b className="text-slate-300">Why this score:</b> {d.check_summary.passed} of {d.check_summary.applicable} applicable checks passed
              {d.check_summary.needs_attention > 0 ? `, ${d.check_summary.needs_attention} need attention` : ""}
              {d.check_summary.high_priority > 0 ? `, ${d.check_summary.high_priority} high priority` : ""}
              {d.check_summary.external_data_required > 0 ? `, ${d.check_summary.external_data_required} need additional data` : ""}.
              {d.score === 100 ? " All applicable checks evaluated in this analysis passed; strategic opportunities are reported separately." : ""}
            </p>
          )}
          <p className="text-sm osq-muted mb-3">{d.why}</p>
          <div className="grid sm:grid-cols-2 gap-3">
            <div><p className="text-[11px] font-semibold text-[#34E3A6] uppercase tracking-wide mb-1">Strengths</p>
              <ul className="space-y-1">{(d.strengths || []).map((x, i) => <li key={i} className="text-xs osq-muted flex gap-1.5"><CheckCircle2 className="h-3.5 w-3.5 text-[#34E3A6] shrink-0 mt-0.5" />{x}</li>)}{!(d.strengths || []).length && <li className="text-xs osq-muted">—</li>}</ul></div>
            <div><p className="text-[11px] font-semibold text-amber-400 uppercase tracking-wide mb-1">Needs attention</p>
              <ul className="space-y-1">{(d.weaknesses || []).map((x, i) => <li key={i} className="text-xs osq-muted flex gap-1.5"><AlertTriangle className="h-3.5 w-3.5 text-amber-400 shrink-0 mt-0.5" />{x}</li>)}{!(d.weaknesses || []).length && <li className="text-xs osq-muted">—</li>}</ul></div>
          </div>
          {d.recommended_action && <p className="text-xs mt-3"><b className="text-slate-300">Recommended:</b> <span className="osq-muted">{d.recommended_action}</span></p>}
        </div>
      ))}
      {inits.length > 0 && <Card title="Initiatives"><div className="space-y-2">{inits.map((it) => <Init key={it.initiative_id} it={it} />)}</div></Card>}
      {checks.length > 0 && <Card title={`${catName} checklist`}><ChecklistTable rows={checks} /></Card>}
    </div>
  );
};

const OffPageTab = ({ s }) => {
  const op = s.off_page || {};
  const inits = (s.initiatives || []).filter((i) => i.category === "Off-Page");
  return (
    <div className="space-y-5" data-testid="dim-tab-off_page">
      <Card title="Off-page strategy readiness">
        <div className="flex items-center gap-2 mb-3"><Pill cls="text-violet-300 bg-violet-500/12 border-violet-500/30">{titleCase(op.readiness_state || "")}</Pill></div>
        <p className="osq-muted text-xs mb-3">OmniSearchIQ cannot see backlinks, referring domains, domain authority or link gaps — those require external data and are never fabricated.</p>
        <div className="grid sm:grid-cols-2 gap-3">
          <div><p className="text-[11px] font-semibold text-[#34E3A6] uppercase tracking-wide mb-1">Current trust / authority assets</p><ul className="space-y-1">{(op.current_assets || []).map((x, i) => <li key={i} className="text-xs osq-muted">· {x}</li>)}{!(op.current_assets || []).length && <li className="text-xs osq-muted">—</li>}</ul></div>
          <div><p className="text-[11px] font-semibold text-amber-400 uppercase tracking-wide mb-1">Missing linkable assets</p><ul className="space-y-1">{(op.missing_assets || []).map((x, i) => <li key={i} className="text-xs osq-muted">· {x}</li>)}{!(op.missing_assets || []).length && <li className="text-xs osq-muted">—</li>}</ul></div>
        </div>
      </Card>
      <Card title="Off-page opportunities">
        <div className="space-y-2">
          {(op.opportunities || []).map((o, i) => (
            <details key={i} className="rounded-xl border border-white/8 bg-white/[0.02]" data-testid="offpage-opp">
              <summary className="cursor-pointer p-3 flex items-center gap-2 flex-wrap list-none"><Pill cls={PRIORITY_CLS[o.priority]}>{o.priority}</Pill><span className="font-medium text-sm flex-1 min-w-[160px]">{o.opportunity}</span><span className="osq-muted text-[11px]">impact {titleCase(o.impact)} · effort {titleCase(o.effort)}</span><ChevronRight className="h-4 w-4 osq-muted" /></summary>
              <div className="px-3 pb-3 text-xs osq-muted space-y-1">
                <p><b className="text-slate-300">Why it fits:</b> {o.why_fits}</p>
                <p><b className="text-slate-300">Recommended asset:</b> {o.recommended_asset}</p>
                <p><b className="text-slate-300">Target:</b> {o.target_audience_type}</p>
                <p><b className="text-[#34E3A6]">First step:</b> {o.first_step}</p>
                <p><b className="text-slate-300">Expected outcome:</b> {o.expected_outcome}</p>
                <p><b className="text-slate-300">Verification:</b> {o.verification}</p>
              </div>
            </details>
          ))}
        </div>
      </Card>
      {inits.length > 0 && <Card title="Off-page initiatives"><div className="space-y-2">{inits.map((it) => <Init key={it.initiative_id} it={it} />)}</div></Card>}
      <Card title="External data required" testid="external-data">
        <p className="osq-muted text-sm">Backlink profile, referring domains, competitor link gap, anchor distribution and lost/new links require an external backlink data source. These will plug in later — OmniSearchIQ never invents them.</p>
      </Card>
    </div>
  );
};

const RoadmapTab = ({ s, preview }) => {
  const byId = (ids) => (ids || []).map((i) => s.initiatives.find((x) => x.initiative_id === i)).filter(Boolean);
  const cols = [["Days 1-30 · Foundation & quick wins", "days_1_30"], ["Days 31-60 · Build & implement", "days_31_60"], ["Days 61-90 · Authority & differentiation", "days_61_90"]];
  return (
    <div data-testid={preview ? "roadmap-preview" : "roadmap-tab"}>
      {preview && <p className="text-xs font-semibold osq-muted uppercase tracking-wide mb-3 flex items-center gap-2"><MapIcon className="h-4 w-4" /> 90-day roadmap preview</p>}
      <div className="grid md:grid-cols-3 gap-4">
        {cols.map(([title, key]) => (
          <div key={key} className="osq-card rounded-2xl p-4">
            <h3 className="font-display font-bold text-sm mb-3">{title}</h3>
            <div className="space-y-2">
              {byId(s.roadmap?.[key]).map((it) => (
                <div key={it.initiative_id} className="rounded-lg border border-white/8 bg-white/[0.02] p-2.5">
                  <div className="flex items-center gap-1.5 mb-0.5 flex-wrap"><Pill cls={PRIORITY_CLS[it.priority]}>{it.priority}</Pill>{it.quick_win && <Zap className="h-3 w-3 text-[#34E3A6]" />}</div>
                  <p className="text-xs font-medium">{it.title}</p>
                  <p className="osq-muted text-[10px] mt-0.5">{it.category} · {titleCase(it.impact)} impact · {titleCase(it.effort)} effort</p>
                </div>
              ))}
              {!byId(s.roadmap?.[key]).length && <p className="osq-muted text-xs">Nothing scheduled here.</p>}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

const ChecklistTable = ({ rows }) => (
  <div className="space-y-2">
    {rows.map((c) => (
      <details key={c.check_id} className="rounded-xl border border-white/8 bg-white/[0.02]" data-testid="checklist-row">
        <summary className="cursor-pointer p-3 flex items-center gap-2 flex-wrap list-none">
          <Pill cls={STATUS_CLS[c.status] || STATUS_CLS.NOT_APPLICABLE}>{titleCase(c.status)}</Pill>
          {c.priority && c.priority !== "NONE" && <Pill cls={PRIORITY_CLS[c.priority]}>{c.priority}</Pill>}
          <span className="font-medium text-sm flex-1 min-w-[160px]">{c.check}</span>
          <span className="osq-muted text-[11px]">{c.subcategory}</span>
          <ChevronRight className="h-4 w-4 osq-muted" />
        </summary>
        <div className="px-3 pb-3 text-xs osq-muted space-y-1">
          {c.what_we_found && <p><b className="text-slate-300">What we found:</b> {c.what_we_found}</p>}
          {c.evidence && <p><b className="text-slate-300">Supporting signals:</b> {c.evidence}</p>}
          {c.why_it_matters && <p><b className="text-slate-300">Why it matters:</b> {c.why_it_matters}</p>}
          {c.recommended_action && <p><b className="text-slate-300">Action:</b> {c.recommended_action}</p>}
          {c.first_step && <p><b className="text-[#34E3A6]">First step:</b> {c.first_step}</p>}
          {c.affected_pages?.length > 0 && <p><b className="text-slate-300">Affected:</b> {c.affected_pages.slice(0, 4).map(short).join(", ")}</p>}
          <p className="pt-0.5"><Pill>Impact {titleCase(c.impact)}</Pill> <Pill>Effort {titleCase(c.effort)}</Pill> <Pill>Verify: {c.verification}</Pill></p>
        </div>
      </details>
    ))}
  </div>
);

const FILTERS = ["All", "Critical", "High", "Quick Wins", "Needs Attention", "Passed", "External Data Required", "Technical", "On-Page", "Content", "Off-Page", "AEO", "GEO"];
const ChecklistTab = ({ s }) => {
  const [f, setF] = useState("All");
  const [q, setQ] = useState("");
  const rows = (s.checklist || []).filter((c) => {
    if (q && !`${c.check} ${c.subcategory} ${c.recommended_action}`.toLowerCase().includes(q.toLowerCase())) return false;
    if (f === "All") return true;
    if (f === "Critical") return c.priority === "CRITICAL";
    if (f === "High") return c.priority === "HIGH";
    if (f === "Quick Wins") return c.effort === "LOW" && ["HIGH", "CRITICAL"].includes(c.priority);
    if (f === "Needs Attention") return c.status === "NEEDS_ATTENTION" || c.status === "HIGH_PRIORITY";
    if (f === "Passed") return c.status === "PASSED";
    if (f === "External Data Required") return c.status === "EXTERNAL_DATA_REQUIRED";
    return c.category === f;
  });
  return (
    <div data-testid="checklist-tab">
      <div className="flex items-center gap-2 mb-3 flex-wrap">
        <div className="relative flex-1 min-w-[180px]"><Search className="h-4 w-4 osq-muted absolute left-2.5 top-2.5" /><input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search checks..." className="w-full bg-white/[0.03] border border-white/10 rounded-lg pl-8 pr-3 py-2 text-sm" data-testid="checklist-search" /></div>
      </div>
      <div className="flex gap-1.5 mb-4 flex-wrap">
        {FILTERS.map((x) => <button key={x} onClick={() => setF(x)} className={cx("text-[11px] px-2.5 py-1 rounded-full border", f === x ? "border-[#34E3A6] text-[#34E3A6] bg-[#34E3A6]/10" : "border-white/10 osq-muted hover:text-white")} data-testid={`filter-${x.replace(/\s+/g, "-").toLowerCase()}`}>{x}</button>)}
      </div>
      <p className="osq-muted text-xs mb-3">{rows.length} of {(s.checklist || []).length} checks</p>
      <ChecklistTable rows={rows} />
    </div>
  );
};
