import React, { useState } from "react";
import {
  CheckCircle2, ChevronDown, Target, Compass, Wrench, TrendingUp,
  Sparkles, Eye, ShieldCheck, Layers,
} from "lucide-react";
import { OsqLoader, band } from "../../components/audit-ui";
import { TAB_CATS, TAB_PRIMARY_CATS } from "../../components/v2-ui";
import { useV2Scores } from "../../lib/osqQueries";
import { PriorityCard, PriorityDetail } from "./IssuesViewV2";

const TAB_INTRO = {
  "SEO": "Titles, meta descriptions, headings, indexability and how well each page signals its topic and intent.",
  "Technical SEO": "Crawlability, HTTP status, redirects, canonicals, indexability and URL architecture.",
  "Content": "Depth, uniqueness, structure, topical authority and semantic strength of your content.",
  "AEO": "How clearly your pages give direct answers, definitions and question coverage for answer engines.",
  "GEO & AI": "How clearly your brand, entities, evidence and purpose read to generative AI systems. This reflects your content only — not measured visibility on any external AI platform.",
  "Internal Links": "Orphan pages, broken internal links, anchor quality and how well important pages are connected.",
  "Schema": "Detected structured data, validity, entity alignment and applicable schema opportunities.",
};

const REC_STYLE = {
  FIX: { color: "#fb7185", icon: Wrench, label: "Fix" },
  IMPROVE: { color: "#fbbf24", icon: TrendingUp, label: "Improve" },
  OPTIMIZE: { color: "#8256F5", icon: Sparkles, label: "Optimize" },
  ADVANCED: { color: "#8256F5", icon: Compass, label: "Advanced" },
  MAINTAIN: { color: "#00D5F4", icon: ShieldCheck, label: "Maintain" },
  MONITOR: { color: "#94a3b8", icon: Eye, label: "Monitor" },
};

const RANGE = (s) =>
  s == null ? "" : s >= 90 ? "Mostly healthy — optimization opportunities remain."
    : s >= 80 ? "Strong, with several improvements available."
      : s >= 70 ? "Meaningful gaps are limiting performance."
        : s >= 60 ? "Multiple areas require attention."
          : s >= 40 ? "Major weaknesses are limiting search readiness."
            : "Critical deficiencies require action.";

const RecRow = ({ r }) => {
  const st = REC_STYLE[r.type] || REC_STYLE.MONITOR;
  const Icon = st.icon;
  return (
    <div className="rounded-xl border border-white/6 bg-white/[0.02] p-3" data-testid={`rec-${r.type.toLowerCase()}`}>
      <div className="flex items-center gap-2 flex-wrap">
        <span className="inline-flex items-center gap-1 text-[10px] font-bold uppercase tracking-wide px-2 py-0.5 rounded-full"
          style={{ color: st.color, background: `${st.color}1a` }}><Icon className="h-3 w-3" /> {st.label}</span>
        <span className="text-sm font-medium">{r.title}</span>
        {r.priority && <span className="text-[10px] osq-muted ml-auto">{r.priority}</span>}
      </div>
      {r.action && <p className="text-sm mt-1.5">{r.action}</p>}
      {r.expected_effect && <p className="text-xs text-[#00D5F4]/80 mt-1">→ {r.expected_effect}</p>}
      {r.affected_pages > 0 && <p className="text-[11px] osq-muted mt-1">{r.affected_pages} affected page{r.affected_pages > 1 ? "s" : ""}</p>}
    </div>
  );
};

const CheckList = ({ title, items, icon: Icon, color, testid }) => {
  const [open, setOpen] = useState(false);
  if (!items || !items.length) return null;
  return (
    <div>
      <button onClick={() => setOpen((v) => !v)} className="text-xs font-semibold flex items-center gap-2 osq-muted hover:text-white" data-testid={testid}>
        <Icon className="h-3.5 w-3.5" style={{ color }} /> {title} ({items.length})
        <ChevronDown className={`h-3 w-3 transition-transform ${open ? "rotate-180" : ""}`} />
      </button>
      {open && (
        <div className="mt-2 space-y-2">
          {items.map((it, i) => (
            <div key={i} className="text-sm border-l-2 pl-3" style={{ borderColor: `${color}55` }}>
              <div className="flex items-center gap-2"><span className="font-medium">{it.title}</span>
                {it.status && <span className="text-[10px] osq-muted">{it.status}</span>}</div>
              {it.why && <p className="text-xs osq-muted mt-0.5">{it.why}</p>}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

const CategoryCard = ({ c, defaultOpen }) => {
  const [openCard, setOpenCard] = useState(defaultOpen);
  const [showPassed, setShowPassed] = useState(false);
  const intel = c.intelligence || {};
  const b = band(c.score ?? 0);
  const cov = Math.round((c.analysis_coverage ?? 1) * 100);
  const insufficient = c.score == null;
  const counts = intel.counts || {};
  const key = c.category.toLowerCase().replace(/[^a-z]+/g, "-");

  return (
    <div className="osq-card rounded-2xl overflow-hidden" data-testid={`cat-card-${key}`}>
      <button onClick={() => setOpenCard((v) => !v)} aria-expanded={openCard}
        className="w-full text-left p-5 flex items-center gap-4 hover:bg-white/[0.02] transition-colors"
        data-testid={`cat-toggle-${key}`}>
        <div className="flex flex-col items-center justify-center shrink-0 w-16">
          <span className="text-2xl font-display font-bold" style={{ color: insufficient ? "#64748b" : b.color }}>{insufficient ? "—" : c.score}</span>
          <span className="text-[10px] osq-muted">/ 100</span>
        </div>
        <div className="min-w-0 flex-1">
          <p className="font-display font-bold flex items-center gap-2 flex-wrap">{c.category}
            {!insufficient && <span className="text-xs font-medium" style={{ color: b.color }}>{b.label}</span>}
          </p>
          <p className="text-xs osq-muted mt-0.5">{intel.summary || (insufficient ? "Analysis pending for this area." : RANGE(c.score))}</p>
          <div className="flex items-center gap-3 mt-1 text-[11px] osq-muted flex-wrap">
            <span>Evaluated: {cov}%</span>
            {counts.needs_attention > 0 && <span className="text-rose-300">{counts.needs_attention} Needs Attention</span>}
            {counts.opportunities > 0 && <span className="text-cyan-300">{counts.opportunities} Opportunities</span>}
            {counts.passed > 0 && <span className="text-[#00D5F4]">{counts.passed} Passed</span>}
          </div>
        </div>
        <ChevronDown className={`h-4 w-4 osq-muted shrink-0 transition-transform ${openCard ? "rotate-180" : ""}`} />
      </button>

      {openCard && (
        <div className="px-5 pb-5 pt-1 space-y-4 border-t border-white/6" data-testid={`cat-detail-${key}`}>
          {intel.why_this_score && (
            <div className="pt-3">
              <p className="text-xs font-semibold osq-muted mb-1">Why this score</p>
              <p className="text-xs osq-muted leading-relaxed">{intel.why_this_score}</p>
            </div>
          )}

          {(intel.recommendations || []).length > 0 && (
            <div>
              <p className="text-xs font-semibold flex items-center gap-2 mb-2"><Target className="h-3.5 w-3.5 text-[#00D5F4]" /> Recommended Actions</p>
              <div className="space-y-2" data-testid={`recs-${key}`}>
                {intel.recommendations.map((r, i) => <RecRow key={i} r={r} />)}
              </div>
            </div>
          )}

          <div className="space-y-3">
            <CheckList title="Foundational Checks" items={intel.foundational_checks} icon={Layers} color="#8256F5" testid={`foundational-${key}`} />
            <CheckList title="Quality & Optimization" items={intel.quality_checks} icon={TrendingUp} color="#fbbf24" testid={`quality-${key}`} />
            <CheckList title="Advanced Opportunities" items={intel.advanced_opportunities} icon={Compass} color="#8256F5" testid={`advanced-${key}`} />
          </div>

          {(intel.passed_checks || []).length > 0 && (
            <div>
              <button onClick={() => setShowPassed((v) => !v)} className="text-xs font-semibold flex items-center gap-2 osq-muted hover:text-[#00D5F4]" data-testid={`passed-checks-toggle-${key}`}>
                <CheckCircle2 className="h-3.5 w-3.5 text-[#00D5F4]" /> Passed Checks ({intel.passed_checks.length})
                <ChevronDown className={`h-3 w-3 transition-transform ${showPassed ? "rotate-180" : ""}`} />
              </button>
              {showPassed && (
                <div className="mt-2 space-y-1" data-testid={`passed-checks-list-${key}`}>
                  {intel.passed_checks.map((s, i) => (
                    <div key={i} className="flex items-start gap-2 text-sm"><CheckCircle2 className="h-4 w-4 text-[#00D5F4] shrink-0 mt-0.5" /><span>{s}</span></div>
                  ))}
                </div>
              )}
            </div>
          )}

          {(intel.monitoring_points || []).length > 0 && (
            <div>
              <p className="text-xs font-semibold flex items-center gap-2 mb-1.5"><Eye className="h-3.5 w-3.5 osq-muted" /> What to Monitor</p>
              <div className="space-y-1">
                {intel.monitoring_points.map((m, i) => (
                  <div key={i} className="flex items-start gap-2 text-xs osq-muted"><span className="mt-1 h-1 w-1 rounded-full bg-slate-500 shrink-0" />{m}</div>
                ))}
              </div>
            </div>
          )}

          {!insufficient && !(intel.recommendations || []).length && (
            <p className="text-sm osq-muted flex items-center gap-2"><CheckCircle2 className="h-4 w-4 text-[#00D5F4]" /> No significant issues detected in this area.</p>
          )}
        </div>
      )}
    </div>
  );
};

const CategoryViewV2 = ({ tab, auditId }) => {
  const { data: sc, isLoading, isError } = useV2Scores(auditId);
  const [open, setOpen] = useState(null);

  if (isLoading) return <OsqLoader />;
  if (isError || !sc) return <p className="osq-muted text-sm">Analysis is not available for this audit yet.</p>;

  const cats = sc.categories || [];
  const wanted = TAB_CATS[tab] || [];
  const cards = wanted.map((name) => cats.find((c) => c.category === name)).filter(Boolean)
    .sort((a, b) => (b.weight || 0) - (a.weight || 0));
  const primaryCats = TAB_PRIMARY_CATS[tab] || [];
  const findings = (sc.priorities || []).filter((p) => primaryCats.includes(p.category));

  return (
    <div className="space-y-5" data-testid={`category-view-v2-${tab.toLowerCase().replace(/[^a-z]+/g, "-")}`}>
      <p className="osq-muted text-sm">{TAB_INTRO[tab]}</p>

      <div className="space-y-3" data-testid="v2-category-cards">
        {cards.map((c, i) => <CategoryCard key={c.category} c={c} defaultOpen={i === 0} />)}
      </div>

      {findings.length > 0 && (
        <div>
          <h3 className="text-base font-display font-bold mb-3 flex items-center gap-2"><Compass className="h-4 w-4 text-[#8256F5]" /> Prioritised actions in {tab}</h3>
          <div className="grid grid-cols-1 gap-2" data-testid="v2-category-findings">
            {findings.map((p, i) => <PriorityCard key={`${p.title}-${i}`} p={p} onOpen={setOpen} />)}
          </div>
        </div>
      )}

      <PriorityDetail p={open} onClose={() => setOpen(null)} />
    </div>
  );
};

export default CategoryViewV2;
