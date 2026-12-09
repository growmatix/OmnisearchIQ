import React from "react";
import { ShieldCheck, AlertTriangle, HelpCircle, Info } from "lucide-react";

// ---- V2 coverage-aware status meta ----
export const V2_STATUS = {
  ESTABLISHED: { label: "Established", cls: "text-[#00D5F4] bg-[#00D5F4]/12 border border-[#00D5F4]/30", icon: ShieldCheck,
    desc: "High-confidence — analysed across enough of your site to be reliable." },
  PROVISIONAL: { label: "Provisional", cls: "text-amber-400 bg-amber-500/12 border border-amber-500/30", icon: AlertTriangle,
    desc: "Based on partial coverage — treat this as indicative until more pages are analysed." },
  INSUFFICIENT_EVIDENCE: { label: "Insufficient evidence", cls: "text-slate-300 bg-slate-500/15 border border-slate-500/30", icon: HelpCircle,
    desc: "Not enough of your site has been analysed yet to score this reliably." },
  NOT_APPLICABLE: { label: "Not applicable", cls: "osq-muted bg-white/6 border border-white/10", icon: Info,
    desc: "This dimension does not apply to the analysed pages." },
};

export const StatusChip = ({ status, showIcon = true }) => {
  const m = V2_STATUS[status] || V2_STATUS.NOT_APPLICABLE;
  const Icon = m.icon;
  return (
    <span className={`inline-flex items-center gap-1 text-[11px] px-2 py-0.5 rounded-full ${m.cls}`} data-testid={`status-chip-${status}`}>
      {showIcon && <Icon className="h-3 w-3" />}{m.label}
    </span>
  );
};

export const StatusBanner = ({ status }) => {
  if (!status || status === "ESTABLISHED") return null;
  const m = V2_STATUS[status] || V2_STATUS.NOT_APPLICABLE;
  const Icon = m.icon;
  return (
    <div className={`flex items-start gap-2 rounded-lg px-3 py-2 text-xs ${m.cls}`} data-testid={`status-banner-${status}`}>
      <Icon className="h-4 w-4 shrink-0 mt-0.5" />
      <span><span className="font-semibold">{m.label}.</span> {m.desc}</span>
    </div>
  );
};

export const CoverageBar = ({ coverage, label }) => {
  const pct = Math.round((coverage || 0) * 100);
  return (
    <div data-testid="coverage-bar">
      <div className="flex items-center justify-between text-xs mb-1">
        <span className="osq-muted flex items-center gap-1"><Info className="h-3 w-3" /> Analysis coverage</span>
        <span className="font-medium">{pct}%{label ? ` · ${label}` : ""}</span>
      </div>
      <div className="h-1.5 rounded-full bg-white/8 overflow-hidden">
        <div className="h-full rounded-full bg-[#00D5F4]" style={{ width: `${pct}%`, transition: "width .8s ease" }} />
      </div>
    </div>
  );
};

// ---- Severity styling (V2 lowercase + strategic) ----
export const V2_SEV = {
  critical: { label: "Critical", cls: "text-rose-400 bg-rose-500/12 border border-rose-500/30" },
  high: { label: "High", cls: "text-orange-400 bg-orange-500/12 border border-orange-500/30" },
  medium: { label: "Medium", cls: "text-amber-400 bg-amber-500/12 border border-amber-500/30" },
  low: { label: "Low", cls: "text-sky-400 bg-sky-500/12 border border-sky-500/30" },
  strategic: { label: "Strategic", cls: "text-[#8256F5] bg-[#8256F5]/15 border border-[#8256F5]/30" },
};
export const SevBadge = ({ severity }) => {
  const m = V2_SEV[(severity || "").toLowerCase()] || V2_SEV.medium;
  return <span className={`text-[11px] px-2 py-0.5 rounded-full ${m.cls}`}>{m.label}</span>;
};

export const BAND_CLS = {
  Critical: "text-rose-400 bg-rose-500/12",
  High: "text-orange-400 bg-orange-500/12",
  Medium: "text-amber-400 bg-amber-500/12",
  Low: "text-sky-400 bg-sky-500/12",
};
export const BandBadge = ({ band }) => (
  <span className={`text-[11px] px-2 py-0.5 rounded-full ${BAND_CLS[band] || "osq-muted bg-white/6"}`}>{band || "—"}</span>
);

// ---- V2 category metadata: the 12 OmniSearchIQ dimensions → existing audit tab ----
export const V2_CAT = {
  "Technical SEO": { tab: "Technical SEO", tip: "Crawlability, status codes, redirects, canonicals and indexability." },
  "On-Page SEO": { tab: "SEO", tip: "Titles, meta descriptions, headings and intent alignment." },
  "Content": { tab: "Content", tip: "Depth, uniqueness and completeness of your page content." },
  "AEO": { tab: "AEO", tip: "How clearly pages answer questions for answer engines." },
  "GEO": { tab: "GEO & AI", tip: "How clearly brand, entities and facts read to generative AI systems." },
  "AI Readiness": { tab: "GEO & AI", tip: "How clearly your core purpose and services are stated for AI systems." },
  "Topical Authority": { tab: "Content", tip: "How completely and coherently you cover important subjects." },
  "Semantic SEO": { tab: "Content", tip: "Topic confidence, body alignment and semantic connectivity." },
  "Entity Clarity": { tab: "GEO & AI", tip: "Consistency and clarity of brand and entity signals across the site." },
  "Internal Linking": { tab: "Internal Links", tip: "Orphan pages, anchor quality and how well pages connect." },
  "Structured Data": { tab: "Schema", tip: "Schema coverage, validity and applicable opportunities." },
  "Trust & Expertise": { tab: "GEO & AI", tip: "Credibility, sourcing and expertise signals." },
};

// Overview display order (all 12 dimensions shown separately)
export const V2_CAT_ORDER = [
  "Technical SEO", "On-Page SEO", "Content", "AEO", "GEO", "AI Readiness",
  "Topical Authority", "Semantic SEO", "Entity Clarity", "Internal Linking",
  "Structured Data", "Trust & Expertise",
];

// Score cards shown (contextually) per audit tab — dimensions keep their identity.
export const TAB_CATS = {
  "SEO": ["On-Page SEO"],
  "Technical SEO": ["Technical SEO"],
  "Content": ["Content", "Semantic SEO", "Topical Authority", "Trust & Expertise"],
  "AEO": ["AEO"],
  "GEO & AI": ["GEO", "AI Readiness", "Entity Clarity", "Trust & Expertise"],
  "Internal Links": ["Internal Linking"],
  "Schema": ["Structured Data"],
};

// Priority/finding ownership per tab (single home per dimension → no duplicate findings).
export const TAB_PRIMARY_CATS = {
  "SEO": ["On-Page SEO"],
  "Technical SEO": ["Technical SEO"],
  "Content": ["Content", "Semantic SEO", "Topical Authority"],
  "AEO": ["AEO"],
  "GEO & AI": ["GEO", "AI Readiness", "Entity Clarity", "Trust & Expertise"],
  "Internal Links": ["Internal Linking"],
  "Schema": ["Structured Data"],
};

export const scoreColor = (v) =>
  v == null ? "#64748b"
    : v >= 85 ? "#00D5F4" : v >= 70 ? "#3D74F5" : v >= 50 ? "#fbbf24" : "#fb7185";

// A compact category score card (coverage-aware — hides the number when insufficient).
export const V2CategoryCard = ({ cat, tip, score, status, coverage, onClick, testid }) => {
  const hidden = status === "INSUFFICIENT_EVIDENCE" || status === "NOT_APPLICABLE";
  const color = scoreColor(hidden ? null : score);
  const Wrapper = onClick ? "button" : "div";
  return (
    <Wrapper onClick={onClick} data-testid={testid}
      className={`osq-card rounded-xl p-4 text-left w-full ${onClick ? "hover:border-[#00D5F4]/40 border border-transparent transition-colors group" : ""}`}>
      <div className="flex items-start justify-between gap-2">
        <p className="text-sm font-medium truncate">{cat}</p>
        <span className="text-sm font-display font-bold shrink-0" style={{ color }}>{hidden ? "—" : score}</span>
      </div>
      <div className="mt-2 h-1.5 rounded-full bg-white/8 overflow-hidden">
        <div className="h-full rounded-full" style={{ width: `${hidden ? 0 : (score || 0)}%`, background: color }} />
      </div>
      <div className="mt-2 flex items-center justify-between gap-2">
        <StatusChip status={status} />
        {coverage != null && <span className="text-[10px] osq-muted">{Math.round(coverage * 100)}% cov</span>}
      </div>
      {tip && <p className="text-[11px] osq-muted mt-1.5 leading-snug">{tip}</p>}
    </Wrapper>
  );
};
