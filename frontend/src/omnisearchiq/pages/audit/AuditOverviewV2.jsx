import React, { useState } from "react";
import { Flame, Layers, GitBranch, Route, Link2, ChevronRight, Sparkles } from "lucide-react";
import { ScoreDonut, band, OsqLoader, AnalysisPrompt } from "../../components/audit-ui";
import { StatusBanner, StatusChip, CoverageBar, V2CategoryCard, V2_CAT, V2_CAT_ORDER, SevBadge, BandBadge } from "../../components/v2-ui";
import { useV2Scores, useV2SiteIntel } from "../../lib/osqQueries";
import { PriorityCard, PriorityDetail } from "./IssuesViewV2";

const OWNERSHIP_CLS = {
  Strong: "text-[#34E3A6] bg-[#34E3A6]/12",
  Developing: "text-amber-400 bg-amber-500/12",
  Weak: "text-orange-400 bg-orange-500/12",
  Fragmented: "text-rose-400 bg-rose-500/12",
};

const AuditOverviewV2 = ({ auditId, onTab }) => {
  const { data: sc, isLoading, isError } = useV2Scores(auditId);
  const { data: si } = useV2SiteIntel(auditId);
  const [open, setOpen] = useState(null);

  if (isLoading) return <OsqLoader />;
  if (isError || !sc) return <AnalysisPrompt />;

  const insufficient = sc.score_status === "INSUFFICIENT_EVIDENCE";
  const sp = insufficient ? null : sc.search_presence_score;
  const b = band(sp ?? 0);
  const cats = sc.categories || [];
  const focus = sc.todays_focus || [];
  const priorities = (sc.priorities || []).slice(0, 5);

  return (
    <div className="space-y-6" data-testid="audit-overview-v2">
      {/* Search Presence Score + coverage-aware status */}
      <div className="osq-card rounded-2xl p-6 flex flex-col md:flex-row gap-6 items-center md:items-start">
        <ScoreDonut value={sp} size={148} />
        <div className="flex-1 min-w-0 w-full">
          <h2 className="text-lg font-display font-bold flex items-center gap-2 flex-wrap">
            Search Presence Score
            {!insufficient && <span className="text-sm font-medium" style={{ color: b.color }}>{sc.score_label}</span>}
            <StatusChip status={sc.score_status} />
          </h2>
          <p className="osq-muted text-sm mt-1">
            OmniSearchIQ Intelligence assessment across 12 dimensions, derived entirely from your real crawl.
          </p>
          <div className="flex flex-wrap gap-2 mt-3">
            <Pill label="Pages analysed" value={sc.pages_ai_analyzed} />
            <Pill label="Meaningful pages" value={sc.meaningful_pages} />
            <Pill label="Priority groups" value={sc.total_priority_groups} />
            <Pill label="Confidence" value={sc.confidence} />
          </div>
          <div className="mt-4 space-y-2">
            <CoverageBar coverage={sc.analysis_coverage} label={`${sc.pages_ai_analyzed} of ${sc.meaningful_pages} meaningful pages deeply analysed`} />
            <StatusBanner status={sc.score_status} />
            {insufficient && (
              <p className="text-xs osq-muted" data-testid="overall-insufficient-note">
                Your overall score is hidden until more of your site has been deeply analysed.
              </p>
            )}
          </div>
        </div>
      </div>

      {/* Today's focus */}
      {focus.length > 0 && (
        <div>
          <h3 className="text-base font-display font-bold flex items-center gap-2 mb-3"><Flame className="h-4 w-4 text-rose-400" /> Today's Focus</h3>
          <div className="grid grid-cols-1 gap-2" data-testid="v2-todays-focus">
            {focus.map((p, i) => <PriorityCard key={`${p.title}-${i}`} p={p} onOpen={setOpen} />)}
          </div>
        </div>
      )}

      {/* 12 dimensions */}
      <div>
        <h3 className="text-base font-display font-bold mb-3">The 12 OmniSearchIQ Dimensions</h3>
        <div className="grid grid-cols-2 lg:grid-cols-3 gap-3" data-testid="v2-dimension-cards">
          {V2_CAT_ORDER.map((name) => {
            const c = cats.find((x) => x.category === name);
            if (!c) return null;
            return (
              <V2CategoryCard key={name} cat={name} tip={V2_CAT[name]?.tip}
                score={c.score} status={c.score_status} coverage={c.analysis_coverage}
                testid={`v2-dim-card-${name.toLowerCase().replace(/[^a-z]+/g, "-")}`}
                onClick={() => onTab(V2_CAT[name]?.tab || "Issues")} />
            );
          })}
        </div>
      </div>

      {/* Top priorities */}
      {priorities.length > 0 && (
        <div>
          <h3 className="text-base font-display font-bold flex items-center gap-2 mb-3">
            <Sparkles className="h-4 w-4 text-[#34E3A6]" /> Top Priorities
            <button onClick={() => onTab("Issues")} className="ml-auto text-xs osq-muted hover:text-[#34E3A6] inline-flex items-center gap-1">
              View all <ChevronRight className="h-3 w-3" />
            </button>
          </h3>
          <div className="grid grid-cols-1 gap-2" data-testid="v2-top-priorities">
            {priorities.map((p, i) => <PriorityCard key={`${p.title}-${i}`} p={p} onOpen={setOpen} />)}
          </div>
        </div>
      )}

      {/* Site intelligence summary (lightweight) */}
      {si && (
        <div data-testid="v2-site-intelligence">
          <h3 className="text-base font-display font-bold mb-3">Site Intelligence</h3>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-3">
            <SiCard title="Topic Clusters" icon={Layers} count={(si.clusters || []).length}>
              {(si.clusters || []).slice(0, 4).map((c, i) => (
                <div key={i} className="flex items-center justify-between gap-2 text-xs">
                  <span className="truncate">{c.name || c.primary_topic}</span>
                  <span className={`shrink-0 px-2 py-0.5 rounded-full ${OWNERSHIP_CLS[c.topic_ownership] || "osq-muted bg-white/6"}`}>{c.topic_ownership || "—"}</span>
                </div>
              ))}
            </SiCard>
            <SiCard title="Search Journey Gaps" icon={Route} count={(si.topic_gaps || []).length}>
              {(si.topic_gaps || []).slice(0, 3).map((g, i) => (
                <p key={i} className="text-xs osq-muted truncate">• {g.gap}</p>
              ))}
            </SiCard>
            <SiCard title="Potential Topic / Intent Overlaps" icon={GitBranch} count={(si.potential_overlaps || []).length}>
              {(si.potential_overlaps || []).slice(0, 2).map((o, i) => (
                <p key={i} className="text-xs osq-muted line-clamp-2">• {o.overlap_reason}</p>
              ))}
            </SiCard>
            <SiCard title="Internal Authority Opportunities" icon={Link2} count={(si.internal_authority_opportunities || []).length}>
              {(si.internal_authority_opportunities || []).slice(0, 3).map((o, i) => (
                <p key={i} className="text-xs osq-muted truncate">• {o.suggested_anchor_concept || o.why_useful}</p>
              ))}
            </SiCard>
          </div>
        </div>
      )}

      <PriorityDetail p={open} onClose={() => setOpen(null)} />
    </div>
  );
};

const Pill = ({ label, value }) => (
  <span className="text-xs px-2.5 py-1 rounded-full bg-white/6"><span className="osq-muted">{label}:</span> <span className="font-medium">{value ?? "—"}</span></span>
);

const SiCard = ({ title, icon: Icon, count, children }) => (
  <div className="osq-card rounded-xl p-4">
    <div className="flex items-center justify-between gap-2 mb-2">
      <p className="text-sm font-medium flex items-center gap-2"><Icon className="h-4 w-4 text-[#8B7DFF]" /> {title}</p>
      <span className="text-xs osq-muted">{count}</span>
    </div>
    <div className="space-y-1.5">{children}</div>
  </div>
);

export default AuditOverviewV2;
