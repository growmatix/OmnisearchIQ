import React, { useState } from "react";
import { AlertTriangle, Zap, Lightbulb, Flame, ChevronRight, Info } from "lucide-react";
import { ScoreDonut, band, OsqLoader, AnalysisPrompt, CATEGORY_META } from "../../components/audit-ui";
import { IssueGroupTable, IssueGroupDetail } from "../../components/issues-ui";
import { useScoreSummary, useIssuesSummary } from "../../lib/osqQueries";

const AuditOverview = ({ auditId, analyzed, onTab }) => {
  const { data: sum, isLoading: l1 } = useScoreSummary(auditId);
  const { data: iss, isLoading: l2 } = useIssuesSummary(auditId);
  const [open, setOpen] = useState(null);

  if (!analyzed) return <AnalysisPrompt />;
  if (l1 || l2) return <OsqLoader />;
  if (!sum || sum.search_presence_score == null) return <AnalysisPrompt />;

  const sp = sum.search_presence_score;
  const b = band(sp);
  const cards = sum.category_scorecards || {};
  const sev = iss?.by_severity || {};

  const attn = [
    { key: "critical", label: "Critical", n: sev.critical || 0, icon: Flame, cls: "text-rose-400" },
    { key: "high", label: "High Priority", n: sev.high || 0, icon: AlertTriangle, cls: "text-orange-400" },
    { key: "medium", label: "Medium", n: sev.medium || 0, icon: Zap, cls: "text-amber-400" },
    { key: "opportunity", label: "Opportunities", n: sev.opportunity || 0, icon: Lightbulb, cls: "text-[#8256F5]" },
  ];

  return (
    <div className="space-y-6" data-testid="audit-overview">
      {/* Search Presence + coverage */}
      <div className="osq-card rounded-2xl p-6 flex flex-col md:flex-row gap-6 items-center md:items-start">
        <ScoreDonut value={sp} size={148} />
        <div className="flex-1 min-w-0">
          <h2 className="text-lg font-display font-bold flex items-center gap-2">Search Presence Score
            <span className="text-sm font-medium" style={{ color: b.color }}>{b.label}</span></h2>
          <p className="osq-muted text-sm mt-1">A deterministic assessment across 13 categories, derived entirely from your real crawl.</p>
          <div className="flex flex-wrap gap-2 mt-3">
            <Pill label="Pages analysed" value={sum.eligible_pages} />
            <Pill label="Issue groups" value={iss?.total_groups ?? 0} />
            <Pill label="Findings" value={iss?.total_occurrences ?? 0} />
            <Pill label="Confidence" value={sum.confidence} />
          </div>
          <div className="mt-4">
            <div className="flex items-center justify-between text-xs mb-1">
              <span className="osq-muted flex items-center gap-1"><Info className="h-3 w-3" /> Analysis coverage</span>
              <span className="font-medium">{sum.analysis_coverage}% · {sum.eligible_pages} of {sum.targeted_pages} eligible pages</span>
            </div>
            <div className="h-1.5 rounded-full bg-white/8 overflow-hidden">
              <div className="h-full rounded-full bg-[#00D5F4]" style={{ width: `${sum.analysis_coverage}%` }} />
            </div>
            {sum.provisional && <p className="text-[11px] text-amber-400 mt-1">Provisional — coverage is partial, so treat this score as indicative.</p>}
          </div>
        </div>
      </div>

      {/* What needs your attention (grouped counts) */}
      <div>
        <h3 className="text-base font-display font-bold flex items-center gap-2 mb-3"><AlertTriangle className="h-4 w-4 text-amber-400" /> What Needs Your Attention</h3>
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3" data-testid="needs-attention">
          {attn.map((a) => (
            <button key={a.key} onClick={() => onTab("Issues")}
              className="osq-card rounded-xl p-4 text-left hover:border-[#00D5F4]/40 border border-transparent transition-colors">
              <a.icon className={`h-4 w-4 ${a.cls}`} />
              <p className="text-2xl font-display font-bold mt-2">{a.n}</p>
              <p className="osq-muted text-xs">{a.label} <span className="opacity-60">issue types</span></p>
            </button>
          ))}
        </div>
      </div>

      {/* Health categories — clickable → category tab */}
      <div>
        <h3 className="text-base font-display font-bold mb-3">Health Categories</h3>
        <div className="grid grid-cols-2 lg:grid-cols-3 gap-3" data-testid="health-categories">
          {Object.entries(cards).map(([key, c]) => {
            const cb = band(c.score ?? 0);
            const na = c.score == null;
            return (
              <button key={key} onClick={() => onTab(c.tab)} data-testid={`health-card-${key}`}
                className="osq-card rounded-xl p-4 text-left hover:border-[#00D5F4]/40 border border-transparent transition-colors group">
                <div className="flex items-center justify-between gap-2">
                  <p className="text-sm font-medium truncate">{CATEGORY_META[key]?.label || c.label}</p>
                  <span className="text-sm font-display font-bold shrink-0" style={{ color: na ? "#64748b" : cb.color }}>{na ? "N/A" : c.score}</span>
                </div>
                <div className="mt-2 h-1.5 rounded-full bg-white/8 overflow-hidden">
                  <div className="h-full rounded-full" style={{ width: `${c.score || 0}%`, background: na ? "#64748b" : cb.color }} />
                </div>
                <p className="text-[11px] osq-muted mt-2 flex items-center gap-1 group-hover:text-[#00D5F4]">
                  {c.failed_rules > 0 ? `${c.failed_rules} issue type(s)` : (na ? "Not analysed" : "No issues")} <ChevronRight className="h-3 w-3" /> View Analysis
                </p>
              </button>
            );
          })}
        </div>
      </div>

      {/* Fix these first — grouped top issues */}
      <div>
        <h3 className="text-base font-display font-bold flex items-center gap-2 mb-3"><Flame className="h-4 w-4 text-rose-400" /> Fix These First</h3>
        <div data-testid="fix-these-first">
          <IssueGroupTable groups={iss?.top_issues || []} onOpen={setOpen} showTab />
        </div>
      </div>

      <IssueGroupDetail groupId={open} auditId={auditId} onClose={() => setOpen(null)} />
    </div>
  );
};

const Pill = ({ label, value }) => (
  <span className="text-xs px-2.5 py-1 rounded-full bg-white/6"><span className="osq-muted">{label}:</span> <span className="font-medium">{value}</span></span>
);

export default AuditOverview;
