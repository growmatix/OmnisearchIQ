import React from "react";
import { useNavigate } from "react-router-dom";
import { X, Gauge, PlayCircle, Loader2 } from "lucide-react";
import { Tip } from "./ui";
import { EmptyState } from "./EmptyState";

// ---- Category metadata (13 deterministic categories) ----
export const CATEGORY_META = {
  technical: { label: "Technical Health", tip: "Crawlability, status codes, redirects, canonicals and indexability." },
  on_page: { label: "On-Page SEO", tip: "Titles, meta descriptions, headings and intent alignment." },
  content: { label: "Content Quality", tip: "Depth, uniqueness and completeness of your page content." },
  internal_linking: { label: "Internal Linking", tip: "Orphan pages, anchor quality and how well pages connect." },
  structured_data: { label: "Structured Data", tip: "Schema coverage, validity and missing opportunities." },
  trust: { label: "Trust & Expertise", tip: "About / contact presence and credibility signals." },
  images: { label: "Images", tip: "Alt text coverage and image accessibility." },
  aeo: { label: "Answer Engine (AEO)", tip: "How clearly pages answer questions for answer-driven search." },
  geo: { label: "Generative (GEO)", tip: "How clearly brand, entities and facts read to AI search systems." },
  ai_readiness: { label: "AI Readiness", tip: "How clearly your core purpose and services are stated." },
  topical_authority: { label: "Topical Authority", tip: "How completely and coherently you cover important subjects." },
  semantic_seo: { label: "Semantic SEO", tip: "Topic confidence, body alignment and semantic connectivity." },
  entity_clarity: { label: "Entity Clarity", tip: "Consistency of brand and entity signals across the site." },
};
export const CATEGORY_ORDER = [
  "technical", "on_page", "content", "internal_linking", "structured_data", "trust", "images",
  "aeo", "geo", "ai_readiness", "topical_authority", "semantic_seo", "entity_clarity",
];

// ---- Severity / priority / status meta (case-insensitive) ----
export const SEV_META = {
  critical: { label: "Critical", cls: "bg-rose-500/12 text-rose-400 border border-rose-500/30", rank: 5 },
  high: { label: "High", cls: "bg-orange-500/12 text-orange-400 border border-orange-500/30", rank: 4 },
  medium: { label: "Medium", cls: "bg-amber-500/12 text-amber-400 border border-amber-500/30", rank: 3 },
  low: { label: "Low", cls: "bg-sky-500/12 text-sky-400 border border-sky-500/30", rank: 2 },
  opportunity: { label: "Opportunity", cls: "bg-[#8256F5]/15 text-[#8256F5] border border-[#8256F5]/30", rank: 1 },
};
export const sevKey = (s) => (s || "").toLowerCase();
export const sevRank = (s) => (SEV_META[sevKey(s)] || { rank: 0 }).rank;

export const PRIO_META = {
  "Fix First": { cls: "bg-rose-500/12 text-rose-400", rank: 5 },
  "High Impact": { cls: "bg-orange-500/12 text-orange-400", rank: 4 },
  "Strategic": { cls: "bg-amber-500/12 text-amber-400", rank: 3 },
  "Quick Win": { cls: "bg-[#3D74F5]/12 text-[#7AA2FF]", rank: 2 },
  "Maintenance": { cls: "bg-slate-500/15 osq-muted", rank: 1 },
};

const STATUS_META = {
  new: { label: "New", cls: "bg-emerald-500/12 text-emerald-400" },
  open: { label: "Open", cls: "bg-amber-500/12 text-amber-400" },
  recurring: { label: "Recurring", cls: "bg-rose-500/12 text-rose-400" },
  fixed: { label: "Fixed", cls: "bg-[#3D74F5]/12 text-[#7AA2FF]" },
  improved: { label: "Improved", cls: "bg-cyan-500/12 text-cyan-300" },
  ignored: { label: "Ignored", cls: "bg-slate-500/15 osq-muted" },
};

export const SeverityBadge = ({ severity }) => {
  const m = SEV_META[sevKey(severity)] || SEV_META.low;
  return <span className={`text-xs px-2.5 py-0.5 rounded-full ${m.cls}`}>{m.label}</span>;
};

export const PriorityBadge = ({ priority }) => {
  const m = PRIO_META[priority] || PRIO_META.Maintenance;
  return <span className={`text-xs px-2.5 py-0.5 rounded-full ${m.cls}`}>{priority || "—"}</span>;
};

export const StatusBadge = ({ status }) => {
  const m = STATUS_META[status] || STATUS_META.open;
  return <span className={`text-xs px-2 py-0.5 rounded-full ${m.cls}`}>{m.label}</span>;
};

// ---- Score helpers ----
export const band = (v) =>
  v >= 90 ? { label: "Exceptional", color: "#7AA2FF" }
    : v >= 80 ? { label: "Strong", color: "#7AA2FF" }
      : v >= 70 ? { label: "Good", color: "#00D5F4" }
        : v >= 60 ? { label: "Needs Improvement", color: "#fbbf24" }
          : v >= 40 ? { label: "Weak", color: "#fb7185" }
            : { label: "Critical", color: "#fb7185" };

export const ScoreDonut = ({ value, size = 144, status }) => {
  const C = 2 * Math.PI * 52;
  const na = value == null;
  const b = band(value ?? 0);
  const color = na ? "#64748b" : b.color;
  const pct = Math.max(0, Math.min(100, value ?? 0));
  const offset = C - (pct / 100) * C;
  return (
    <div className="relative shrink-0" style={{ height: size, width: size }} data-testid="score-donut">
      <svg viewBox="0 0 120 120" className="h-full w-full -rotate-90">
        <circle cx="60" cy="60" r="52" fill="none" stroke="var(--osq-border)" strokeWidth="10" />
        {!na && (
          <circle cx="60" cy="60" r="52" fill="none" stroke={color} strokeWidth="10"
            strokeDasharray={C} strokeDashoffset={offset} strokeLinecap="round"
            style={{ transition: "stroke-dashoffset .8s ease" }} />
        )}
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-3xl font-display font-bold" style={{ color }}>{na ? "N/A" : value}</span>
        <span className="text-[10px] osq-muted">{na ? (status === "not_analyzed" ? "Not analysed" : "No data") : "/ 100"}</span>
      </div>
    </div>
  );
};

export const ScoreBar = ({ label, value, tip }) => {
  const b = band(value ?? 0);
  return (
    <div className="osq-card rounded-xl p-4">
      <div className="flex items-center justify-between gap-2">
        <p className="text-sm font-medium flex items-center min-w-0"><span className="truncate">{label}</span>{tip && <Tip text={tip} />}</p>
        <span className="text-sm font-display font-bold shrink-0" style={{ color: value != null ? b.color : undefined }}>
          {value != null ? value : "—"}
        </span>
      </div>
      <div className="mt-2 h-1.5 rounded-full bg-white/8 overflow-hidden">
        <div className="h-full rounded-full" style={{ width: `${value || 0}%`, background: b.color, transition: "width .8s ease" }} />
      </div>
    </div>
  );
};

export const HealthPill = ({ worst }) => {
  const map = {
    critical: { l: "Critical", c: "bg-rose-500/12 text-rose-400" },
    high: { l: "Needs Work", c: "bg-orange-500/12 text-orange-400" },
    medium: { l: "Fair", c: "bg-amber-500/12 text-amber-400" },
    low: { l: "Minor", c: "bg-sky-500/12 text-sky-400" },
    opportunity: { l: "Minor", c: "bg-sky-500/12 text-sky-400" },
    healthy: { l: "Healthy", c: "bg-[#3D74F5]/12 text-[#7AA2FF]" },
  };
  const m = map[worst || "healthy"] || map.healthy;
  return <span className={`text-xs px-2.5 py-0.5 rounded-full ${m.c}`}>{m.l}</span>;
};

// ---- Right slide-over drawer ----
export const Drawer = ({ open, onClose, title, children }) => {
  React.useEffect(() => {
    if (!open) return undefined;
    const onKey = (e) => { if (e.key === "Escape") onClose(); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex justify-end" data-testid="detail-drawer">
      <div className="absolute inset-0 bg-black/60" onClick={onClose} />
      <div className="relative w-full max-w-xl osq-surface h-full overflow-y-auto p-6">
        <div className="flex items-start justify-between gap-4 mb-5">
          <h3 className="text-lg font-display font-bold pr-4 break-words">{title}</h3>
          <button onClick={onClose} className="osq-muted hover:text-white shrink-0" aria-label="Close" data-testid="drawer-close">
            <X className="h-5 w-5" />
          </button>
        </div>
        {children}
      </div>
    </div>
  );
};

// ---- "Run an audit first" gate ----
export const AnalysisPrompt = ({ title, description }) => {
  const navigate = useNavigate();
  return (
    <EmptyState
      icon={Gauge}
      title={title || "Run an audit to unlock this"}
      description={description || "Your real Search Presence Score, findings and recommendations appear here only after a real crawl and analysis. Nothing is simulated."}
      action={
        <button className="btn-primary mt-6 justify-center" onClick={() => navigate("/app/audit?autostart=1")} data-testid="prompt-run-audit">
          <PlayCircle className="h-4 w-4" /> Run Website Audit
        </button>
      }
    />
  );
};

export const OsqLoader = () => (
  <div className="flex items-center justify-center py-20"><Loader2 className="h-6 w-6 animate-spin text-[#7AA2FF]" /></div>
);

// Render an evidence object as readable key/value lines.
export const EvidenceList = ({ evidence }) => {
  if (!evidence || Object.keys(evidence).length === 0) return null;
  return (
    <div className="mt-2 space-y-1">
      {Object.entries(evidence).map(([k, v]) => (
        <div key={k} className="flex gap-2 text-xs">
          <span className="osq-muted capitalize shrink-0">{k.replace(/_/g, " ")}:</span>
          <span className="break-all">{Array.isArray(v) ? v.join(", ") : typeof v === "object" ? JSON.stringify(v) : String(v)}</span>
        </div>
      ))}
    </div>
  );
};
