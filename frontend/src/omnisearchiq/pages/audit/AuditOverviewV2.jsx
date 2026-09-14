import React, { useState } from "react";
import {
  Flame, Sparkles, ChevronRight, ChevronDown, CheckCircle2, AlertTriangle,
  Zap, Compass, Info, ShieldCheck,
} from "lucide-react";
import { ScoreDonut, band, OsqLoader, AnalysisPrompt } from "../../components/audit-ui";
import { SevBadge } from "../../components/v2-ui";
import { useV2Scores } from "../../lib/osqQueries";
import { PriorityCard, PriorityDetail } from "./IssuesViewV2";

// ---- display helpers ----
const CONF_CLS = {
  High: "text-[#34E3A6] bg-[#34E3A6]/12 border-[#34E3A6]/30",
  Moderate: "text-amber-400 bg-amber-500/12 border-amber-500/30",
  Low: "text-sky-400 bg-sky-500/12 border-sky-500/30",
};
const CONF_HELP = {
  Low: "Contextual depth is still expanding across priority pages.",
  Moderate: "Contextual depth covers your priority pages and templates.",
  High: "Analysed across enough of your site to be highly reliable.",
};

const scoreColor = (v) =>
  v == null ? "#64748b" : v >= 80 ? "#34E3A6" : v >= 70 ? "#22D3EE" : v >= 60 ? "#fbbf24" : "#fb7185";

const bandLabel = (v) => (v == null ? "—" : band(v).label);

// verdict → severity for "holding back" ordering/badges
const VERDICT_SEV = { POOR: "high", FAIL: "high", WEAK: "medium", WARNING: "medium", ADEQUATE: "low" };

const HEALTH_GROUPS = [
  { label: "SEO Health", cats: ["On-Page SEO"], tab: "SEO" },
  { label: "Technical & Indexing", cats: ["Technical SEO"], tab: "Technical SEO" },
  { label: "Content & Topical Authority", cats: ["Content", "Topical Authority", "Semantic SEO"], tab: "Content" },
  { label: "Authority & Internal Links", cats: ["Internal Linking", "Entity Clarity", "Trust & Expertise"], tab: "Internal Links" },
  { label: "AEO", cats: ["AEO"], tab: "AEO" },
  { label: "GEO & AI Readiness", cats: ["GEO", "AI Readiness"], tab: "GEO & AI" },
];

const AuditOverviewV2 = ({ auditId, onTab }) => {
  const { data: sc, isLoading, isError } = useV2Scores(auditId);
  const [open, setOpen] = useState(null);
  const [whyOpen, setWhyOpen] = useState(false);

  if (isLoading) return <OsqLoader />;
  if (isError || !sc || sc.search_presence_score == null) return <AnalysisPrompt />;

  const sp = sc.search_presence_score;
  const b = band(sp);
  const cats = sc.categories || [];
  const catBy = Object.fromEntries(cats.map((c) => [c.category, c]));
  const conf = sc.analysis_confidence || sc.confidence || "Moderate";
  const why = sc.why_this_score || {};
  const priorities = (sc.priorities || []).slice(0, 5);
  const quickWins = (sc.quick_wins || []).slice(0, 4);
  const focus = (sc.todays_focus || []).slice(0, 4);

  // secondary metrics (real persisted counts)
  const issuesFound = (sc.primary_penalties || []).length;
  const highImpact = (sc.primary_penalties || []).filter((p) => (VERDICT_SEV[p.verdict] === "high")).length;
  const checksEvaluated = Math.round((sc.check_coverage || 0) * 100);

  // What's Working: real passed checkpoint names from the strongest categories
  const working = [];
  [...cats].sort((a, b2) => (b2.score || 0) - (a.score || 0)).forEach((c) => {
    (c.strengths || []).forEach((s) => { if (working.length < 5 && !working.includes(s)) working.push(s); });
  });

  // Holding back: top primary penalties
  const holding = [...(sc.primary_penalties || [])]
    .sort((a, b2) => (b2.impact || 0) - (a.impact || 0)).slice(0, 5);

  // Advanced opportunities: strategic supporting signals with a real verdict
  const advanced = (sc.supporting_signals || [])
    .filter((s) => ["WEAK", "POOR", "ADEQUATE", "STRONG"].includes(s.verdict))
    .slice(0, 6);

  return (
    <div className="space-y-6" data-testid="audit-overview-v2">
      {/* ---- Search Presence hero ---- */}
      <div className="osq-card rounded-2xl p-6 md:p-7 flex flex-col md:flex-row gap-7 items-center md:items-center relative overflow-hidden">
        <div className="pointer-events-none absolute top-0 right-0 h-56 w-56 rounded-full blur-3xl" style={{ background: `${b.color}22` }} />
        <ScoreDonut value={sp} size={158} />
        <div className="flex-1 min-w-0 w-full">
          <p className="osq-muted text-xs uppercase tracking-wide">Search Presence</p>
          <div className="flex items-end gap-3 mt-1 flex-wrap">
            <span className="text-3xl font-display font-bold" style={{ color: b.color }}>{b.label}</span>
            <span className={`inline-flex items-center gap-1 text-xs px-2.5 py-1 rounded-full border ${CONF_CLS[conf] || CONF_CLS.Moderate}`} data-testid="confidence-chip">
              <ShieldCheck className="h-3 w-3" /> Analysis Confidence: {conf}
            </span>
          </div>
          <p className="osq-muted text-xs mt-1.5 flex items-center gap-1"><Info className="h-3 w-3" /> {CONF_HELP[conf]}</p>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 mt-4" data-testid="hero-metrics">
            <Metric label="Pages Evaluated" value={sc.meaningful_pages ?? sc.total_pages} />
            <Metric label="Checks Completed" value={`${checksEvaluated}%`} />
            <Metric label="Issues Found" value={issuesFound} />
            <Metric label="High-Impact" value={highImpact} accent />
          </div>

          <button onClick={() => setWhyOpen((v) => !v)} data-testid="why-score-toggle"
            className="mt-3 text-xs osq-muted hover:text-[#34E3A6] inline-flex items-center gap-1">
            Why this score? <ChevronDown className={`h-3 w-3 transition-transform ${whyOpen ? "rotate-180" : ""}`} />
          </button>
          {whyOpen && (
            <div className="mt-2 grid sm:grid-cols-3 gap-3 text-xs" data-testid="why-score-panel">
              <WhyCol title="Strong" items={why.top_strengths} color="#34E3A6" />
              <WhyCol title="Holding back" items={why.top_constraints} color="#fb7185" />
              <div>
                <p className="font-semibold mb-1 text-[#22D3EE]">Top priority</p>
                <p className="osq-muted leading-snug">{(why.top_priorities || [])[0]?.action || "—"}</p>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* ---- Secondary coverage row ---- */}
      <div className="grid grid-cols-3 gap-3" data-testid="coverage-row">
        <MiniStat label="Site Coverage" value={`${Math.round((sc.site_coverage || 0) * 100)}%`} />
        <MiniStat label="Checks Evaluated" value={`${checksEvaluated}%`} />
        <MiniStat label="Deep Analysis" value={sc.contextual_depth || "—"} small />
      </div>

      {/* ---- Health group cards ---- */}
      <div>
        <h3 className="text-base font-display font-bold mb-3">Search Health</h3>
        <div className="grid grid-cols-2 lg:grid-cols-3 gap-3" data-testid="health-groups">
          {HEALTH_GROUPS.map((g) => {
            const vals = g.cats.map((c) => catBy[c]?.score).filter((v) => v != null);
            const val = vals.length ? Math.round(vals.reduce((a, x) => a + x, 0) / vals.length) : null;
            return (
              <button key={g.label} onClick={() => onTab(g.tab)} data-testid={`health-${g.label.toLowerCase().replace(/[^a-z]+/g, "-")}`}
                className="osq-card rounded-xl p-4 text-left hover:border-[#34E3A6]/40 border border-transparent transition-colors">
                <div className="flex items-start justify-between gap-2">
                  <p className="text-sm font-medium leading-tight">{g.label}</p>
                  <span className="text-lg font-display font-bold shrink-0" style={{ color: scoreColor(val) }}>{val ?? "—"}</span>
                </div>
                <div className="mt-2 h-1.5 rounded-full bg-white/8 overflow-hidden">
                  <div className="h-full rounded-full" style={{ width: `${val || 0}%`, background: scoreColor(val), transition: "width .8s ease" }} />
                </div>
                <p className="text-[11px] osq-muted mt-2 flex items-center justify-between">
                  <span>{bandLabel(val)}</span>
                  <span className="inline-flex items-center gap-0.5 group-hover:text-[#34E3A6]">View <ChevronRight className="h-3 w-3" /></span>
                </p>
              </button>
            );
          })}
        </div>
      </div>

      {/* ---- What's Working / Holding You Back ---- */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="osq-card rounded-2xl p-5" data-testid="whats-working">
          <h3 className="text-sm font-display font-bold flex items-center gap-2 mb-3"><CheckCircle2 className="h-4 w-4 text-[#34E3A6]" /> What's Working</h3>
          <div className="space-y-2">
            {working.length ? working.map((w, i) => (
              <div key={i} className="flex items-start gap-2 text-sm"><CheckCircle2 className="h-4 w-4 text-[#34E3A6] shrink-0 mt-0.5" /><span>{w}</span></div>
            )) : <p className="osq-muted text-sm">Strengths appear here as analysis deepens.</p>}
          </div>
        </div>
        <div className="osq-card rounded-2xl p-5" data-testid="holding-back">
          <h3 className="text-sm font-display font-bold flex items-center gap-2 mb-3"><AlertTriangle className="h-4 w-4 text-rose-400" /> What's Holding You Back</h3>
          <div className="space-y-2.5">
            {holding.length ? holding.map((h, i) => (
              <div key={i} className="flex items-start gap-2.5">
                <SevBadge severity={VERDICT_SEV[h.verdict] || "medium"} />
                <div className="min-w-0">
                  <p className="text-sm font-medium leading-tight">{h.name}</p>
                  <p className="text-[11px] osq-muted">{h.category}{h.affected_count ? ` · ${h.affected_count} pages` : ""}</p>
                </div>
              </div>
            )) : <p className="osq-muted text-sm">No major constraints detected.</p>}
          </div>
        </div>
      </div>

      {/* ---- Today's focus ---- */}
      {focus.length > 0 && (
        <Section icon={Flame} iconCls="text-rose-400" title="Today's Focus">
          <div className="grid grid-cols-1 gap-2" data-testid="v2-todays-focus">
            {focus.map((p, i) => <PriorityCard key={`${p.title}-${i}`} p={p} onOpen={setOpen} />)}
          </div>
        </Section>
      )}

      {/* ---- Top priorities ---- */}
      {priorities.length > 0 && (
        <Section icon={Sparkles} iconCls="text-[#34E3A6]" title="Top Priorities" action={() => onTab("Issues")}>
          <div className="grid grid-cols-1 gap-2" data-testid="v2-top-priorities">
            {priorities.map((p, i) => <PriorityCard key={`${p.title}-${i}`} p={p} onOpen={setOpen} />)}
          </div>
        </Section>
      )}

      {/* ---- Quick wins ---- */}
      {quickWins.length > 0 && (
        <Section icon={Zap} iconCls="text-amber-400" title="Quick Wins">
          <div className="grid grid-cols-1 gap-2" data-testid="v2-quick-wins">
            {quickWins.map((p, i) => <PriorityCard key={`qw-${p.title}-${i}`} p={p} onOpen={setOpen} />)}
          </div>
        </Section>
      )}

      {/* ---- Advanced opportunities ---- */}
      {advanced.length > 0 && (
        <Section icon={Compass} iconCls="text-[#8B7DFF]" title="Advanced Opportunities">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2" data-testid="v2-advanced-opportunities">
            {advanced.map((a, i) => (
              <div key={i} className="osq-card rounded-xl p-3.5 flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <p className="text-sm font-medium leading-tight">{a.name}</p>
                  <p className="text-[11px] osq-muted">{a.category}</p>
                </div>
                <span className="text-[10px] px-2 py-0.5 rounded-full bg-white/6 osq-muted shrink-0">{a.verdict}</span>
              </div>
            ))}
          </div>
        </Section>
      )}

      {/* ---- Category score snapshot (compact bars) ---- */}
      <div data-testid="category-snapshot">
        <h3 className="text-base font-display font-bold mb-3">Category Scores</h3>
        <div className="osq-card rounded-2xl p-5 grid grid-cols-1 sm:grid-cols-2 gap-x-8 gap-y-3">
          {cats.map((c) => (
            <button key={c.category} onClick={() => onTab(catTab(c.category))}
              className="flex items-center gap-3 text-left group" data-testid={`cat-bar-${c.category.toLowerCase().replace(/[^a-z]+/g, "-")}`}>
              <span className="text-xs w-32 shrink-0 truncate group-hover:text-[#34E3A6]">{c.category}</span>
              <div className="flex-1 h-1.5 rounded-full bg-white/8 overflow-hidden">
                <div className="h-full rounded-full" style={{ width: `${c.score || 0}%`, background: scoreColor(c.score), transition: "width .8s ease" }} />
              </div>
              <span className="text-xs font-display font-bold w-7 text-right shrink-0" style={{ color: scoreColor(c.score) }}>{c.score ?? "—"}</span>
            </button>
          ))}
        </div>
      </div>

      <PriorityDetail p={open} onClose={() => setOpen(null)} />
    </div>
  );
};

const catTab = (name) => {
  const M = {
    "On-Page SEO": "SEO", "Technical SEO": "Technical SEO", "Content": "Content",
    "Semantic SEO": "Content", "Topical Authority": "Content", "AEO": "AEO",
    "GEO": "GEO & AI", "AI Readiness": "GEO & AI", "Entity Clarity": "GEO & AI",
    "Trust & Expertise": "GEO & AI", "Internal Linking": "Internal Links", "Structured Data": "Schema",
  };
  return M[name] || "Issues";
};

const Metric = ({ label, value, accent }) => (
  <div className="rounded-lg bg-white/[0.04] px-3 py-2">
    <p className="osq-muted text-[10px] uppercase tracking-wide">{label}</p>
    <p className={`text-lg font-display font-bold ${accent ? "text-rose-400" : ""}`}>{value ?? "—"}</p>
  </div>
);

const MiniStat = ({ label, value, small }) => (
  <div className="osq-card rounded-xl px-4 py-3">
    <p className="osq-muted text-[10px] uppercase tracking-wide">{label}</p>
    <p className={`font-medium ${small ? "text-xs mt-1 leading-snug" : "text-lg font-display font-bold"}`}>{value}</p>
  </div>
);

const WhyCol = ({ title, items, color }) => (
  <div>
    <p className="font-semibold mb-1" style={{ color }}>{title}</p>
    <div className="space-y-0.5">
      {(items || []).slice(0, 3).map((it, i) => <p key={i} className="osq-muted leading-snug">{it}</p>)}
    </div>
  </div>
);

const Section = ({ icon: Icon, iconCls, title, action, children }) => (
  <div>
    <h3 className="text-base font-display font-bold flex items-center gap-2 mb-3">
      <Icon className={`h-4 w-4 ${iconCls}`} /> {title}
      {action && (
        <button onClick={action} className="ml-auto text-xs osq-muted hover:text-[#34E3A6] inline-flex items-center gap-1">
          View all <ChevronRight className="h-3 w-3" />
        </button>
      )}
    </h3>
    {children}
  </div>
);

export default AuditOverviewV2;
