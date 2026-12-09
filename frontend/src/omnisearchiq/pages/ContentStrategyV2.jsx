import React, { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import {
  Plus, Loader2, ArrowRight, ArrowLeft, Sparkles, Target, Layers, GitBranch,
  Route, Link2, HelpCircle, Globe, FileText, Trash2, ChevronDown, ChevronRight,
} from "lucide-react";
import { api } from "../lib/api";

const PRIORITY = {
  CRITICAL: "text-rose-400 bg-rose-500/12 border-rose-500/30",
  HIGH: "text-orange-400 bg-orange-500/12 border-orange-500/30",
  MEDIUM: "text-amber-400 bg-amber-500/12 border-amber-500/30",
  LOW: "text-sky-400 bg-sky-500/12 border-sky-500/30",
};
const cx = (...a) => a.filter(Boolean).join(" ");
const shortUrl = (u) => (u || "").replace(/^https?:\/\//, "").replace(/\/$/, "") || "—";
const ACTION_CLR = {
  CREATE: "text-[#8256F5] bg-[#8256F5]/12 border-[#8256F5]/30",
  IMPROVE: "text-sky-400 bg-sky-500/12 border-sky-500/30",
  EXPAND: "text-teal-300 bg-teal-500/12 border-teal-500/30",
  CONSOLIDATE: "text-amber-400 bg-amber-500/12 border-amber-500/30",
  DIFFERENTIATE: "text-orange-400 bg-orange-500/12 border-orange-500/30",
  REPOSITION: "text-orange-400 bg-orange-500/12 border-orange-500/30",
  KEEP: "text-[#7AA2FF] bg-[#3D74F5]/12 border-[#3D74F5]/30",
  REVIEW: "osq-muted bg-white/6 border-white/10",
};

const Pill = ({ children, cls }) => (
  <span className={cx("text-[10px] px-2 py-0.5 rounded-full border", cls || "osq-muted bg-white/6 border-white/10")}>{children}</span>
);
const Action = ({ a }) => a ? <Pill cls={ACTION_CLR[a] || ""}>{a}</Pill> : null;

const Section = ({ icon: Icon, title, count, children, testid }) => (
  <div className="osq-card rounded-2xl p-5" data-testid={testid}>
    <div className="flex items-center gap-2 mb-4">
      {Icon && <Icon className="h-4 w-4 text-[#7AA2FF]" />}
      <h3 className="font-display font-bold">{title}</h3>
      {count != null && <span className="text-xs osq-muted">({count})</span>}
    </div>
    {children}
  </div>
);

// ---------------- Landing / list ----------------
const Landing = ({ onCreate, onOpen }) => {
  const { data: list = [], isLoading } = useQuery({
    queryKey: ["osq", "content-strategies"], queryFn: () => api.listContentStrategies(),
  });
  return (
    <div className="space-y-6" data-testid="content-strategy-landing">
      <div className="flex flex-col md:flex-row md:items-end md:justify-between gap-4">
        <div>
          <h1 className="text-3xl md:text-4xl font-display font-extrabold">Content Strategy</h1>
          <p className="osq-muted mt-2 text-sm md:text-base">Turn Search Intelligence into a prioritized content plan.</p>
        </div>
        <button onClick={onCreate} className="btn-primary" data-testid="create-content-strategy-btn">
          <Plus className="h-4 w-4" /> Create Content Strategy
        </button>
      </div>
      {isLoading ? (
        <div className="flex justify-center py-16"><Loader2 className="h-6 w-6 animate-spin text-[#7AA2FF]" /></div>
      ) : list.length === 0 ? (
        <div className="osq-card rounded-2xl p-12 text-center">
          <Sparkles className="h-8 w-8 text-[#7AA2FF] mx-auto mb-3" />
          <p className="osq-muted text-sm">No strategies yet. Create your first evidence-driven content strategy.</p>
        </div>
      ) : (
        <div className="grid gap-3" data-testid="saved-strategies">
          {list.map((s) => (
            <button key={s.id} onClick={() => onOpen(s.id)} data-testid={`strategy-row-${s.id}`}
              className="osq-card rounded-xl p-4 text-left hover:border-[#3D74F5]/40 transition-colors flex items-center justify-between">
              <div>
                <p className="font-semibold">{s.name}</p>
                <div className="flex gap-2 mt-1.5 flex-wrap items-center">
                  <span className="text-xs osq-muted flex items-center gap-1" data-testid="strategy-website">
                    <Globe className="h-3 w-3" />{s.website_domain || "No website connected"}
                  </span>
                  <Pill cls="text-[#8256F5] bg-[#8256F5]/12 border-[#8256F5]/30">{s.mode === "existing" ? "Existing Website" : "New Product / Service"}</Pill>
                  <Pill>{s.scope}</Pill>
                  <Pill cls={s.generated ? "text-[#7AA2FF] bg-[#3D74F5]/12 border-[#3D74F5]/30" : ""}>{s.generated ? "Generated" : "Draft"}</Pill>
                </div>
              </div>
              <ChevronRight className="h-5 w-5 osq-muted" />
            </button>
          ))}
        </div>
      )}
    </div>
  );
};

// ---------------- Create wizard ----------------
const STEPS_A = ["Strategy Type", "Website", "Scope", "Business Context", "Keywords & Topics", "Review", "Generate"];
const STEPS_B = ["Strategy Type", "Website Context", "Business Context", "Keywords & Topics", "Scope", "Review", "Generate"];
const SCOPES_A = ["Entire Website", "Topic Cluster", "Product", "Service", "Location", "Selected Pages"];
const STATE_META = {
  ANALYSIS_COMPLETE: { cls: "text-[#7AA2FF] bg-[#3D74F5]/12 border-[#3D74F5]/30", label: "Analysis complete" },
  PARTIAL_ANALYSIS: { cls: "text-amber-400 bg-amber-500/12 border-amber-500/30", label: "Partial analysis" },
  ANALYSIS_IN_PROGRESS: { cls: "text-sky-400 bg-sky-500/12 border-sky-500/30", label: "Analysis in progress" },
  CRAWL_PENDING: { cls: "text-sky-400 bg-sky-500/12 border-sky-500/30", label: "Crawl pending" },
  ANALYSIS_FAILED: { cls: "text-rose-400 bg-rose-500/12 border-rose-500/30", label: "Analysis failed" },
  NEVER_AUDITED: { cls: "osq-muted bg-white/6 border-white/10", label: "Never analyzed" },
};
const usable = (w) => !!(w && w.has_intelligence);

const Field = ({ label, children, hint }) => (
  <label className="block">
    <span className="text-xs font-medium osq-muted">{label}</span>
    {hint && <span className="text-[10px] osq-muted ml-1">· {hint}</span>}
    <div className="mt-1">{children}</div>
  </label>
);
const inputCls = "w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-sm text-white placeholder:text-slate-500 focus:outline-none focus:border-[#3D74F5]/50";

const WebsiteStep = ({ mode, website, setWebsite, manualUrl, setManualUrl }) => {
  const { data: sites = [], isLoading } = useQuery({ queryKey: ["osq", "cs-websites"], queryFn: () => api.csWebsites() });
  const [checking, setChecking] = useState(false);
  const optional = mode !== "existing";
  const check = async () => {
    if (!manualUrl.trim()) return;
    setChecking(true);
    try { const r = await api.resolveWebsite({ url: manualUrl.trim() }); setWebsite(r); } finally { setChecking(false); }
  };
  const meta = website ? (STATE_META[website.state] || STATE_META.NEVER_AUDITED) : null;
  return (
    <div className="space-y-4" data-testid="wizard-step-website">
      {optional && (
        <p className="text-xs osq-muted">Optional — connect an existing analyzed website if you want OmniSearchIQ to show how the new offering fits into your current content architecture.</p>
      )}
      {optional && (
        <button onClick={() => { setWebsite(null); setManualUrl(""); }} data-testid="ws-no-website"
          className={cx("w-full text-left rounded-lg p-3 border text-sm", !website ? "border-[#3D74F5]/60 bg-[#3D74F5]/8" : "border-white/10 hover:border-white/20")}>
          No existing website — build purely from business context &amp; keywords
        </button>
      )}
      <div>
        <p className="text-xs font-medium osq-muted mb-1.5">{optional ? "Select an analyzed website" : "Website"}</p>
        {isLoading ? <Loader2 className="h-4 w-4 animate-spin text-[#7AA2FF]" /> : (
          <div className="grid gap-2" data-testid="ws-list">
            {sites.map((w) => (
              <button key={w.website_id} data-testid={`ws-option-${w.domain}`} onClick={() => { setWebsite({ ...w, found: true }); setManualUrl(""); }}
                className={cx("flex items-center justify-between rounded-lg p-3 border text-sm", website?.website_id === w.website_id ? "border-[#3D74F5]/60 bg-[#3D74F5]/8" : "border-white/10 hover:border-white/20")}>
                <div className="flex items-center gap-2"><Globe className="h-4 w-4 osq-muted" /><span className="font-medium">{w.domain}</span></div>
                <Pill cls={(STATE_META[w.state] || STATE_META.NEVER_AUDITED).cls}>{(STATE_META[w.state] || STATE_META.NEVER_AUDITED).label}</Pill>
              </button>
            ))}
            {!sites.length && <p className="osq-muted text-xs">No analyzed websites yet.</p>}
          </div>
        )}
      </div>
      <div>
        <p className="text-xs font-medium osq-muted mb-1.5">Or enter a website URL</p>
        <div className="flex gap-2">
          <input data-testid="ws-manual-url" className={inputCls} value={manualUrl} placeholder="Select or enter website URL"
            onChange={(e) => setManualUrl(e.target.value)} onKeyDown={(e) => e.key === "Enter" && check()} />
          <button onClick={check} disabled={checking || !manualUrl.trim()} className="btn-primary shrink-0 disabled:opacity-60" data-testid="ws-check-btn">
            {checking ? <Loader2 className="h-4 w-4 animate-spin" /> : "Check"}
          </button>
        </div>
      </div>
      {website && (
        <div className="rounded-xl border border-white/10 p-4" data-testid="ws-state">
          <div className="flex items-center gap-2"><span className="font-medium">{website.domain || manualUrl}</span>{meta && <Pill cls={meta.cls}>{meta.label}</Pill>}</div>
          {usable(website) ? (
            <p className="text-xs text-[#7AA2FF] mt-2">{website.state === "PARTIAL_ANALYSIS" ? "Enough intelligence to build a strategy — confidence may be limited." : "Ready — OmniSearchIQ will build an evidence-based strategy from this website."}</p>
          ) : website.state === "ANALYSIS_IN_PROGRESS" || website.state === "CRAWL_PENDING" ? (
            <div className="mt-2 space-y-2"><p className="text-xs osq-muted">Website analysis is still in progress.</p>
              <Link to="/app/audit" className="btn-primary inline-flex" data-testid="ws-view-audit">View Website Audit</Link></div>
          ) : website.state === "ANALYSIS_FAILED" ? (
            <div className="mt-2 space-y-2"><p className="text-xs text-rose-400">The last analysis failed for this website.</p>
              <Link to="/app/audit" className="btn-primary inline-flex" data-testid="ws-view-audit">View Website Audit</Link></div>
          ) : (
            <div className="mt-2 space-y-2" data-testid="ws-analysis-required">
              <p className="text-sm font-medium">Website analysis required</p>
              <p className="text-xs osq-muted">OmniSearchIQ needs to analyze this website before it can build an evidence-based Existing Website Content Strategy.</p>
              <div className="flex gap-2">
                <Link to="/app/audit" className="btn-primary inline-flex" data-testid="ws-run-audit">Run Website Audit</Link>
                <button onClick={() => { setWebsite(null); setManualUrl(""); }} className="text-xs osq-muted hover:text-white" data-testid="ws-choose-another">Choose Another Website</button>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

const Wizard = ({ onDone, onCancel }) => {
  const qc = useQueryClient();
  const [step, setStep] = useState(0);
  const [mode, setMode] = useState("existing");
  const [website, setWebsite] = useState(null);
  const [manualUrl, setManualUrl] = useState("");
  const [ctx, setCtx] = useState({ name: "", product_service_topic: "", description: "", target_audience: "", target_geography: "", primary_goal: "", conversion_goal: "", features: "", differentiators: "" });
  const [kw, setKw] = useState("");
  const [scope, setScope] = useState("Entire Website");
  const set = (k) => (e) => setCtx((c) => ({ ...c, [k]: e.target.value }));
  const steps = mode === "existing" ? STEPS_A : STEPS_B;
  const label = steps[step];

  const gen = useMutation({
    mutationFn: async () => {
      const created = await api.createContentStrategy({
        name: ctx.name || `${ctx.product_service_topic || "Untitled"} strategy`,
        mode: mode === "existing" ? "existing" : "new", scope,
        business_context: {
          product_service_topic: ctx.product_service_topic, description: ctx.description,
          target_audience: ctx.target_audience, target_geography: ctx.target_geography,
          primary_goal: ctx.primary_goal, conversion_goal: ctx.conversion_goal,
          features: ctx.features ? ctx.features.split(",").map((x) => x.trim()).filter(Boolean) : [],
          differentiators: ctx.differentiators,
        },
        keywords_raw: kw ? [kw] : [],
        website_id: website?.website_id || null,
        website_url: (!website?.website_id && website && manualUrl) ? manualUrl : null,
      });
      await api.generateContentStrategy(created.id);
      return created.id;
    },
    onSuccess: (id) => { qc.invalidateQueries({ queryKey: ["osq", "content-strategies"] }); onDone(id); },
  });

  // gate Next on the website step for Mode A (must be an analyzed website)
  const canNext = !(label === "Website" && !usable(website));
  const next = () => setStep((n) => Math.min(n + 1, steps.length - 1));
  const back = () => setStep((n) => Math.max(n - 1, 0));

  return (
    <div className="space-y-6" data-testid="content-strategy-wizard">
      <div className="flex items-center gap-2 flex-wrap">
        {steps.map((s, i) => (
          <div key={s} className={cx("text-xs px-2.5 py-1 rounded-full border", i === step ? "text-[#7AA2FF] border-[#3D74F5]/40 bg-[#3D74F5]/10" : i < step ? "osq-muted border-white/10" : "osq-muted border-white/5 opacity-60")}>
            {i + 1}. {s}
          </div>
        ))}
      </div>

      <div className="osq-card rounded-2xl p-6">
        {label === "Strategy Type" && (
          <div className="grid md:grid-cols-2 gap-4" data-testid="wizard-step-type">
            {[["existing", "Existing Website / Topic", "Build strategy from what OmniSearchIQ already understands about your site.", Globe],
              ["new_with_site", "New Product / Service / Topic", "Plan something new — even if it doesn\'t exist on your site yet.", Sparkles]].map(([val, title, desc, Icon]) => (
              <button key={val} onClick={() => { setMode(val); setStep(0); setWebsite(null); setManualUrl(""); setScope(val === "existing" ? "Entire Website" : "New Service"); }} data-testid={`wizard-mode-${val}`}
                className={cx("text-left rounded-xl p-5 border transition-colors", mode === val ? "border-[#3D74F5]/60 bg-[#3D74F5]/8" : "border-white/10 hover:border-white/20")}>
                <Icon className="h-5 w-5 text-[#7AA2FF] mb-2" />
                <p className="font-semibold">{title}</p>
                <p className="osq-muted text-xs mt-1">{desc}</p>
              </button>
            ))}
          </div>
        )}
        {(label === "Website" || label === "Website Context") && (
          <WebsiteStep mode={mode} website={website} setWebsite={setWebsite} manualUrl={manualUrl} setManualUrl={setManualUrl} />
        )}
        {label === "Business Context" && (
          <div className="grid md:grid-cols-2 gap-4" data-testid="wizard-step-context">
            <Field label="Strategy Name"><input data-testid="ctx-name" className={inputCls} value={ctx.name} onChange={set("name")} placeholder="e.g. Organic Content Growth" /></Field>
            <Field label="Product / Service / Topic"><input data-testid="ctx-topic" className={inputCls} value={ctx.product_service_topic} onChange={set("product_service_topic")} placeholder="e.g. Managed office space" /></Field>
            <Field label="Description"><input className={inputCls} value={ctx.description} onChange={set("description")} placeholder="What it is, briefly" /></Field>
            <Field label="Target Audience"><input className={inputCls} value={ctx.target_audience} onChange={set("target_audience")} placeholder="Who it\'s for" /></Field>
            <Field label="Target Geography"><input className={inputCls} value={ctx.target_geography} onChange={set("target_geography")} placeholder="e.g. India / Hyderabad" /></Field>
            <Field label="Primary Business Goal"><input className={inputCls} value={ctx.primary_goal} onChange={set("primary_goal")} placeholder="e.g. Qualified leads" /></Field>
            <Field label="Conversion Goal"><input className={inputCls} value={ctx.conversion_goal} onChange={set("conversion_goal")} placeholder="e.g. Request a proposal" /></Field>
            <Field label="Features" hint="comma-separated"><input className={inputCls} value={ctx.features} onChange={set("features")} placeholder="meeting rooms, IT infra" /></Field>
            <div className="md:col-span-2"><Field label="Differentiators / USPs"><input className={inputCls} value={ctx.differentiators} onChange={set("differentiators")} /></Field></div>
            <p className="md:col-span-2 text-[11px] osq-muted">You don\'t need to fill everything — OmniSearchIQ expands strategic understanding from whatever context you provide.</p>
          </div>
        )}
        {label === "Keywords & Topics" && (
          <div data-testid="wizard-step-keywords">
            <Field label="Keywords / Topics" hint="one per line, or comma-separated — paste from a spreadsheet is fine">
              <textarea data-testid="ctx-keywords" className={cx(inputCls, "h-40 font-mono")} value={kw} onChange={(e) => setKw(e.target.value)}
                placeholder={"managed office space Hyderabad\nfurnished office Hyderabad\nenterprise office space Hyderabad"} />
            </Field>
            <p className="text-[11px] osq-muted mt-2">OmniSearchIQ groups related keywords onto shared pages — it won\'t create one page per keyword.</p>
          </div>
        )}
        {label === "Scope" && (
          <div data-testid="wizard-step-scope">
            <Field label="Scope" hint={mode === "existing" ? `within ${website?.domain || "the selected website"}` : "for the new offering"}>
              <select data-testid="ctx-scope" className={inputCls} value={scope} onChange={(e) => setScope(e.target.value)}>
                {(mode === "existing" ? SCOPES_A : ["New Service", "Product", "Category", "Location", "Topic Cluster"]).map((s) => <option key={s} value={s} className="bg-[#0D1A33]">{s}</option>)}
              </select>
            </Field>
          </div>
        )}
        {label === "Review" && (
          <div className="space-y-2 text-sm" data-testid="wizard-step-review">
            <Row k="Type" v={mode === "existing" ? "Existing Website / Topic" : "New Product / Service / Topic"} />
            <Row k="Website" v={website ? (website.domain || manualUrl) : "No website connected"} />
            <Row k="Strategy Name" v={ctx.name || `${ctx.product_service_topic || "Untitled"} strategy`} />
            <Row k="Topic" v={ctx.product_service_topic || "—"} />
            <Row k="Geography" v={ctx.target_geography || "—"} />
            <Row k="Goal" v={ctx.primary_goal || "—"} />
            <Row k="Scope" v={scope} />
            <Row k="Keywords" v={kw ? `${kw.split(/[\n,;]+/).filter(Boolean).length} supplied` : "none"} />
          </div>
        )}
        {label === "Generate" && (
          <div className="text-center py-6" data-testid="wizard-step-generate">
            {gen.isPending ? (
              <div className="space-y-3">
                <Loader2 className="h-8 w-8 animate-spin text-[#7AA2FF] mx-auto" />
                <p className="osq-muted text-sm">OmniSearchIQ Intelligence is building your strategy… this can take up to a minute.</p>
              </div>
            ) : gen.isError ? (
              <div className="space-y-3">
                <p className="text-rose-400 text-sm">{gen.error?.response?.data?.detail === "WEBSITE_ANALYSIS_REQUIRED" ? "This website needs to be analyzed first. Run a Website Audit, then return here." : (gen.error?.response?.data?.detail || "Strategy generation is busy — please try again in a moment.")}</p>
                <button onClick={() => gen.mutate()} className="btn-primary mx-auto" data-testid="wizard-retry">Try again</button>
              </div>
            ) : (
              <div className="space-y-3">
                <Sparkles className="h-8 w-8 text-[#7AA2FF] mx-auto" />
                <p className="osq-muted text-sm">Ready. OmniSearchIQ will analyze your context, keywords{website ? " and your existing website intelligence" : ""} into a prioritized plan.</p>
                <button onClick={() => gen.mutate()} className="btn-primary mx-auto" data-testid="wizard-generate-btn">
                  <Sparkles className="h-4 w-4" /> Generate Strategy
                </button>
              </div>
            )}
          </div>
        )}
      </div>

      <div className="flex justify-between">
        <button onClick={step === 0 ? onCancel : back} className="text-sm osq-muted hover:text-white flex items-center gap-1" data-testid="wizard-back">
          <ArrowLeft className="h-4 w-4" /> {step === 0 ? "Cancel" : "Back"}
        </button>
        {label !== "Generate" && (
          <button onClick={next} disabled={!canNext} className="btn-primary disabled:opacity-50" data-testid="wizard-next">Next <ArrowRight className="h-4 w-4" /></button>
        )}
      </div>
    </div>
  );
};
const Row = ({ k, v }) => (
  <div className="flex justify-between border-b border-white/5 py-1.5"><span className="osq-muted">{k}</span><span className="font-medium text-right">{v}</span></div>
);

// ---------------- Result view ----------------
const OppCard = ({ o }) => {
  const [open, setOpen] = useState(false);
  return (
    <div className="rounded-xl border border-white/10 bg-white/[0.02] p-4" data-testid="opportunity-card">
      <div className="flex items-start justify-between gap-3">
        <div className="flex-1">
          <div className="flex items-center gap-2 flex-wrap">
            <Pill cls={PRIORITY[o.priority]}>{o.priority}</Pill>
            <Pill cls="text-[#7AA2FF] bg-[#3D74F5]/10 border-[#3D74F5]/30">Score {o.opportunity_score}</Pill>
            <Action a={o.action} />
            {o.is_blocking && <Pill cls="text-rose-400 bg-rose-500/12 border-rose-500/30">Blocking</Pill>}
            <Pill>{o.page_type}</Pill>
          </div>
          <p className="font-semibold mt-2">{o.title}</p>
          <p className="text-xs osq-muted mt-1">{o.target_intent} · {o.journey_stage}</p>
        </div>
        <button onClick={() => setOpen((v) => !v)} className="osq-muted shrink-0" data-testid="opportunity-expand">
          {open ? <ChevronDown className="h-4 w-4" /> : <ChevronRight className="h-4 w-4" />}
        </button>
      </div>
      {open && (
        <div className="mt-3 pt-3 border-t border-white/5 space-y-2 text-xs">
          <P k="Why this matters" v={o.why_it_exists} />
          <P k="Evidence" v={o.evidence} />
          {o.target_url && <P k="Target URL" v={shortUrl(o.target_url)} />}
          <L k="What to cover" items={o.what_to_cover} />
          <L k="Questions to answer" items={o.questions_to_answer} />
          <L k="Entities" items={o.entities_to_include} />
          {o.aeo_opportunity && <P k="AEO" v={o.aeo_opportunity} />}
          {o.geo_opportunity && <P k="GEO" v={o.geo_opportunity} />}
          <div className="rounded-lg bg-white/[0.03] p-2">
            <p className="osq-muted mb-1">Why this score:</p>
            <div className="flex flex-wrap gap-1.5">
              {Object.entries(o.score_components || {}).map(([k, v]) => (
                <span key={k} className="text-[10px] px-1.5 py-0.5 rounded bg-white/5 osq-muted">{k.replace(/_/g, " ")}: {v}</span>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
const P = ({ k, v }) => v ? <p><span className="osq-muted">{k}: </span><span className="text-slate-300">{v}</span></p> : null;
const L = ({ k, items }) => items && items.length ? (
  <div><span className="osq-muted">{k}:</span><ul className="list-disc ml-5 mt-0.5 text-slate-300">{items.map((x, i) => <li key={i}>{x}</li>)}</ul></div>
) : null;

const GAP_CLR = { "PAGE GAP": "#3D74F5", "JOURNEY GAP": "#8256F5", "AEO GAP": "#38bdf8", "GEO GAP": "#fb923c", "CLUSTER GAP": "#f472b6" };

const Result = ({ id, onBack }) => {
  const { data, isLoading } = useQuery({ queryKey: ["osq", "content-strategy", id], queryFn: () => api.getContentStrategy(id) });
  if (isLoading) return <div className="flex justify-center py-20"><Loader2 className="h-6 w-6 animate-spin text-[#7AA2FF]" /></div>;
  const st = data?.strategy;
  if (!st) return (
    <div className="osq-card rounded-2xl p-10 text-center">
      <p className="osq-muted text-sm">This strategy hasn't been generated yet.</p>
      <button onClick={onBack} className="btn-primary mx-auto mt-4">Back</button>
    </div>
  );
  return (
    <div className="space-y-5" data-testid="content-strategy-result">
      <button onClick={onBack} className="text-sm osq-muted hover:text-white flex items-center gap-1"><ArrowLeft className="h-4 w-4" /> All strategies</button>
      <div>
        <h1 className="text-2xl md:text-3xl font-display font-extrabold">{data.name}</h1>
        <div className="flex gap-2 mt-2 flex-wrap items-center">
          {data.website_domain && <span className="text-xs osq-muted flex items-center gap-1" data-testid="result-website"><Globe className="h-3 w-3" />{data.website_domain}</span>}
          <Pill cls="text-[#8256F5] bg-[#8256F5]/12 border-[#8256F5]/30">{data.mode === "existing" ? "Existing Website" : "New Product / Service"}</Pill>
          <Pill>{data.scope}</Pill>
          <Pill cls="text-[#7AA2FF] bg-[#3D74F5]/10 border-[#3D74F5]/30">Analysis confidence: {st.analysis_confidence}</Pill>
        </div>
      </div>

      <Section icon={Sparkles} title="Strategy Summary" testid="cs-summary">
        <p className="text-sm text-slate-300 leading-relaxed">{st.strategy_summary}</p>
        {st.current_coverage && <p className="text-xs osq-muted mt-3"><span className="font-medium">Current coverage: </span>{st.current_coverage}</p>}
      </Section>

      <Section icon={Target} title="Top Opportunities" count={st.opportunities?.length} testid="cs-opportunities">
        <div className="grid gap-3">{(st.opportunities || []).map((o, i) => <OppCard key={i} o={o} />)}</div>
      </Section>

      <div className="grid lg:grid-cols-2 gap-5">
        <Section icon={Layers} title="Topic Clusters" count={st.topic_clusters?.length} testid="cs-clusters">
          <div className="space-y-3">{(st.topic_clusters || []).map((c, i) => (
            <div key={i} className="rounded-lg border border-white/10 p-3">
              <p className="font-semibold text-sm">{c.cluster_name}</p>
              <p className="text-[11px] osq-muted mt-0.5">{c.cluster_purpose}</p>
              <p className="text-xs mt-2"><span className="osq-muted">Pillar: </span>{shortUrl(c.pillar_page)}</p>
              <p className="text-xs mt-1"><span className="osq-muted">Missing: </span><span className="text-slate-300">{c.missing_coverage}</span></p>
            </div>
          ))}</div>
        </Section>

        <Section icon={FileText} title="Content Gaps" count={st.content_gaps?.length} testid="cs-gaps">
          <div className="space-y-2">{(st.content_gaps || []).map((g, i) => (
            <div key={i} className="rounded-lg border border-white/10 p-3">
              <div className="flex items-center gap-2 flex-wrap">
                <Pill cls={PRIORITY[g.priority]}>{g.priority}</Pill>
                <span className="text-[10px] px-2 py-0.5 rounded-full border" style={{ color: GAP_CLR[g.gap_type] || "#94a3b8", borderColor: (GAP_CLR[g.gap_type] || "#94a3b8") + "55" }}>{g.gap_type}</span>
                <Action a={g.action} />
              </div>
              <p className="text-sm mt-2">{g.what_is_missing}</p>
              <p className="text-[11px] osq-muted mt-1">{g.why_it_matters}</p>
            </div>
          ))}</div>
        </Section>
      </div>

      <Section icon={GitBranch} title="Keyword → Page Map" count={st.keyword_to_page_map?.length} testid="cs-kwmap">
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead><tr className="osq-muted text-left border-b border-white/10">
              {["Page", "Primary Keyword", "Intent", "Journey", "Type", "Action", "Cluster"].map((h) => <th key={h} className="py-2 pr-3 font-medium">{h}</th>)}
            </tr></thead>
            <tbody>{(st.keyword_to_page_map || []).map((m, i) => (
              <tr key={i} className="border-b border-white/5" data-testid="kwmap-row">
                <td className="py-2 pr-3 font-medium">{m.recommended_page}</td>
                <td className="py-2 pr-3">{m.primary_keyword}</td>
                <td className="py-2 pr-3 osq-muted">{m.search_intent}</td>
                <td className="py-2 pr-3 osq-muted">{m.journey_stage}</td>
                <td className="py-2 pr-3">{m.page_type}</td>
                <td className="py-2 pr-3"><Action a={m.action} /></td>
                <td className="py-2 pr-3 osq-muted">{m.parent_cluster}</td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      </Section>

      <div className="grid lg:grid-cols-2 gap-5">
        <Section icon={Route} title="Search Journey" testid="cs-journey">
          <JLine label="Covered" items={st.search_journey?.current_coverage} cls="text-[#7AA2FF]" />
          <JLine label="Missing" items={st.search_journey?.missing_coverage} cls="text-rose-400" />
          <JLine label="Recommended" items={st.search_journey?.recommended_content} cls="text-slate-300" />
        </Section>
        <Section icon={GitBranch} title="Potential Overlaps" count={st.potential_overlaps?.length} testid="cs-overlaps">
          <div className="space-y-2">{(st.potential_overlaps || []).map((o, i) => (
            <div key={i} className="rounded-lg border border-white/10 p-3 text-xs">
              <p className="font-medium">{o.shared_topic} <Pill>{o.overlap_strength}</Pill> <Pill cls="text-amber-400 bg-amber-500/12 border-amber-500/30">{o.recommended_action}</Pill></p>
              <p className="osq-muted mt-1">{(o.pages || []).map(shortUrl).join("  ·  ")}</p>
              <p className="text-slate-300 mt-1">{o.evidence}</p>
            </div>
          ))}</div>
        </Section>
      </div>

      <Section icon={Link2} title="Internal Link Opportunities" count={st.internal_link_opportunities?.length} testid="cs-intlinks">
        <div className="space-y-2">{(st.internal_link_opportunities || []).map((l, i) => (
          <div key={i} className="rounded-lg border border-white/10 p-3 text-xs">
            <p><Pill cls={PRIORITY[l.priority?.toUpperCase()] || ""}>{l.priority}</Pill> <span className="font-medium">{shortUrl(l.source_page)}</span> <ArrowRight className="inline h-3 w-3" /> <span className="font-medium">{shortUrl(l.target_page)}</span></p>
            <p className="osq-muted mt-1">{l.relationship} — {l.why_it_matters}</p>
            {l.why_contextually_natural && <p className="text-slate-400 mt-0.5">Why natural: {l.why_contextually_natural}</p>}
          </div>
        ))}</div>
      </Section>

      <div className="grid lg:grid-cols-2 gap-5">
        <Section icon={HelpCircle} title="AEO Opportunities" count={st.aeo_opportunities?.length} testid="cs-aeo">
          <div className="space-y-2">{(st.aeo_opportunities || []).map((a, i) => (
            <div key={i} className="rounded-lg border border-white/10 p-3 text-xs">
              <p className="font-medium">{a.question}</p>
              <p className="osq-muted mt-1">Best page: {shortUrl(a.best_page)} · {a.answer_structure}</p>
            </div>
          ))}{!st.aeo_opportunities?.length && <p className="osq-muted text-xs">None surfaced for this scope.</p>}</div>
        </Section>
        <Section icon={Sparkles} title="GEO Opportunities" count={st.geo_opportunities?.length} testid="cs-geo">
          <div className="space-y-2">{(st.geo_opportunities || []).map((g, i) => (
            <div key={i} className="rounded-lg border border-white/10 p-3 text-xs">
              <p className="font-medium">{g.topic} — {g.geo_need}</p>
              <p className="osq-muted mt-1">{g.recommended_evidence}</p>
            </div>
          ))}{!st.geo_opportunities?.length && <p className="osq-muted text-xs">{st.geo_state === "INSUFFICIENT_EVIDENCE" ? "Insufficient evidence to assess GEO for this scope yet." : "No material GEO opportunity detected for this scope."}</p>}</div>
        </Section>
      </div>

      <Section icon={Route} title="30 / 60 / 90 Day Roadmap" testid="cs-roadmap">
        <div className="grid md:grid-cols-3 gap-4">
          {[["First 30 Days", st.roadmap?.first_30_days], ["Next 60 Days", st.roadmap?.next_60_days], ["Next 90 Days", st.roadmap?.next_90_days]].map(([label, items]) => (
            <div key={label}>
              <p className="text-xs font-semibold text-[#7AA2FF] mb-2">{label}</p>
              <div className="space-y-2">{(items || []).map((t, i) => (
                <div key={i} className="rounded-lg border border-white/10 p-2.5 text-xs">
                  <div className="flex items-center gap-1.5 mb-1"><Pill cls={PRIORITY[t.priority]}>{t.priority}</Pill><Pill>{t.owner_type}</Pill></div>
                  <p className="font-medium">{t.task}</p>
                  {t.dependency_type && t.dependency_type !== "None" && <p className="osq-muted mt-1">{t.dependency_type} dependency: {t.dependency}</p>}
                </div>
              ))}</div>
            </div>
          ))}
        </div>
      </Section>
    </div>
  );
};
const JLine = ({ label, items, cls }) => (
  <div className="mb-2"><span className={cx("text-xs font-medium", cls)}>{label}: </span><span className="text-xs osq-muted">{(items || []).join(", ") || "—"}</span></div>
);

// ---------------- Page shell ----------------
export default function ContentStrategyV2() {
  const [view, setView] = useState({ name: "list", id: null }); // list | wizard | result
  return (
    <div className="max-w-6xl mx-auto">
      {view.name === "list" && <Landing onCreate={() => setView({ name: "wizard" })} onOpen={(id) => setView({ name: "result", id })} />}
      {view.name === "wizard" && <Wizard onCancel={() => setView({ name: "list" })} onDone={(id) => setView({ name: "result", id })} />}
      {view.name === "result" && <Result id={view.id} onBack={() => setView({ name: "list" })} />}
    </div>
  );
}
