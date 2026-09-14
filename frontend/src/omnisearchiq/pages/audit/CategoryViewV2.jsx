import React, { useState } from "react";
import { CheckCircle2, AlertTriangle, ChevronDown, Target, Compass } from "lucide-react";
import { OsqLoader, band } from "../../components/audit-ui";
import { V2_CAT, TAB_CATS, TAB_PRIMARY_CATS, SevBadge } from "../../components/v2-ui";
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

const RANGE = (s) =>
  s == null ? "" : s >= 90 ? "Mostly healthy — optimization opportunities remain."
    : s >= 80 ? "Strong, with several improvements available."
      : s >= 70 ? "Meaningful gaps are limiting performance."
        : s >= 60 ? "Multiple areas require attention."
          : s >= 40 ? "Major weaknesses are limiting search readiness."
            : "Critical deficiencies require action.";

const VERDICT_SEV = { POOR: "high", FAIL: "high", WEAK: "medium", WARNING: "medium", ADEQUATE: "low" };
const sc10 = (v) => (v == null ? "#64748b" : v >= 80 ? "#34E3A6" : v >= 70 ? "#22D3EE" : v >= 60 ? "#fbbf24" : "#fb7185");

const CategoryCard = ({ c, penalties, defaultOpen }) => {
  const [openCard, setOpenCard] = useState(defaultOpen);
  const [showPassed, setShowPassed] = useState(false);
  const b = band(c.score ?? 0);
  const cov = Math.round((c.analysis_coverage ?? 1) * 100);
  const strengths = c.strengths || [];
  const holding = c.holding_back || [];
  // fallback reasons from canonical primary penalties for this category
  const penReasons = (penalties || []).filter((p) => p.category === c.category);
  const insufficient = c.score == null;
  // core invariant: below 80 must expose at least one reason
  const reasons = holding.length ? holding
    : penReasons.map((p) => ({ name: p.name, verdict: p.verdict }));

  return (
    <div className="osq-card rounded-2xl overflow-hidden" data-testid={`cat-card-${c.category.toLowerCase().replace(/[^a-z]+/g, "-")}`}>
      <button onClick={() => setOpenCard((v) => !v)} aria-expanded={openCard}
        className="w-full text-left p-5 flex items-center gap-4 hover:bg-white/[0.02] transition-colors"
        data-testid={`cat-toggle-${c.category.toLowerCase().replace(/[^a-z]+/g, "-")}`}>
        <div className="flex flex-col items-center justify-center shrink-0 w-16">
          <span className="text-2xl font-display font-bold" style={{ color: insufficient ? "#64748b" : b.color }}>{insufficient ? "—" : c.score}</span>
          <span className="text-[10px] osq-muted">/ 100</span>
        </div>
        <div className="min-w-0 flex-1">
          <p className="font-display font-bold flex items-center gap-2">{c.category}
            {!insufficient && <span className="text-xs font-medium" style={{ color: b.color }}>{b.label}</span>}
          </p>
          <p className="text-xs osq-muted mt-0.5">{insufficient ? "Analysis pending for this area." : RANGE(c.score)}</p>
          <p className="text-[11px] osq-muted mt-1">Evaluated: {cov}%</p>
        </div>
        <ChevronDown className={`h-4 w-4 osq-muted shrink-0 transition-transform ${openCard ? "rotate-180" : ""}`} />
      </button>

      {openCard && (
        <div className="px-5 pb-5 pt-1 space-y-4 border-t border-white/6" data-testid={`cat-detail-${c.category.toLowerCase().replace(/[^a-z]+/g, "-")}`}>
          {c.why_this_score && <p className="text-xs osq-muted leading-relaxed pt-3">{c.why_this_score}</p>}

          {reasons.length > 0 && (
            <div>
              <p className="text-xs font-semibold flex items-center gap-2 mb-2"><AlertTriangle className="h-3.5 w-3.5 text-rose-400" /> What's holding it back</p>
              <div className="space-y-1.5">
                {reasons.slice(0, 6).map((h, i) => (
                  <div key={i} className="flex items-start gap-2 text-sm"><SevBadge severity={VERDICT_SEV[h.verdict] || "medium"} /><span className="min-w-0">{h.name}</span></div>
                ))}
              </div>
            </div>
          )}

          {c.top_priority && (
            <div className="rounded-xl bg-[#34E3A6]/[0.06] border border-[#34E3A6]/20 p-3">
              <p className="text-xs font-semibold flex items-center gap-2 text-[#34E3A6]"><Target className="h-3.5 w-3.5" /> Top priority</p>
              <p className="text-sm mt-1">{c.top_priority}</p>
            </div>
          )}

          {!reasons.length && !insufficient && c.score >= 80 && (
            <p className="text-sm osq-muted flex items-center gap-2"><CheckCircle2 className="h-4 w-4 text-[#34E3A6]" /> No significant issues detected in this area.</p>
          )}

          {strengths.length > 0 && (
            <div>
              <button onClick={() => setShowPassed((v) => !v)} className="text-xs font-semibold flex items-center gap-2 osq-muted hover:text-[#34E3A6]" data-testid="passed-checks-toggle">
                <CheckCircle2 className="h-3.5 w-3.5 text-[#34E3A6]" /> Passed Checks ({strengths.length})
                <ChevronDown className={`h-3 w-3 transition-transform ${showPassed ? "rotate-180" : ""}`} />
              </button>
              {showPassed && (
                <div className="mt-2 space-y-1" data-testid="passed-checks-list">
                  {strengths.map((s, i) => (
                    <div key={i} className="flex items-start gap-2 text-sm"><CheckCircle2 className="h-4 w-4 text-[#34E3A6] shrink-0 mt-0.5" /><span>{s}</span></div>
                  ))}
                </div>
              )}
            </div>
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
  const penalties = sc.primary_penalties || [];

  return (
    <div className="space-y-5" data-testid={`category-view-v2-${tab.toLowerCase().replace(/[^a-z]+/g, "-")}`}>
      <p className="osq-muted text-sm">{TAB_INTRO[tab]}</p>

      <div className="space-y-3" data-testid="v2-category-cards">
        {cards.map((c, i) => <CategoryCard key={c.category} c={c} penalties={penalties} defaultOpen={i === 0} />)}
      </div>

      {findings.length > 0 && (
        <div>
          <h3 className="text-base font-display font-bold mb-3 flex items-center gap-2"><Compass className="h-4 w-4 text-[#8B7DFF]" /> Prioritised actions in {tab}</h3>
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
