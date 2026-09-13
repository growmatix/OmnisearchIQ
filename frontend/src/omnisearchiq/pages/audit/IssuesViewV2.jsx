import React, { useMemo, useState } from "react";
import { ExternalLink, Zap, Target, ChevronRight, ArrowUpRight } from "lucide-react";
import { OsqLoader, Drawer } from "../../components/audit-ui";
import { SevBadge, BandBadge, StatusChip } from "../../components/v2-ui";
import { StatusBadge } from "../../components/audit-ui";
import { useV2Scores } from "../../lib/osqQueries";

// A single deterministic V2 priority rendered as a unified issue card.
export const PriorityCard = ({ p, onOpen }) => (
  <button onClick={() => onOpen(p)} data-testid="v2-priority-card"
    className="osq-card rounded-xl p-4 text-left w-full hover:border-[#34E3A6]/40 border border-transparent transition-colors group">
    <div className="flex items-start justify-between gap-3">
      <div className="min-w-0">
        <p className="text-sm font-medium leading-snug">{p.title}</p>
        <p className="osq-muted text-xs mt-0.5">{p.category}{p.affected_pages != null ? ` · ${p.affected_pages} page(s) affected` : ""}</p>
      </div>
      <ChevronRight className="h-4 w-4 osq-muted shrink-0 group-hover:text-[#34E3A6]" />
    </div>
    <div className="flex flex-wrap items-center gap-1.5 mt-3">
      <StatusBadge status="open" />
      <SevBadge severity={p.severity} />
      <BandBadge band={p.priority_band} />
      <span className="text-[11px] px-2 py-0.5 rounded-full bg-white/6 osq-muted">Effort: {p.effort || "—"}</span>
      {p.impact_score != null && <span className="text-[11px] px-2 py-0.5 rounded-full bg-white/6 osq-muted">Impact {p.impact_score}</span>}
    </div>
    {p.why_prioritized && <p className="text-xs osq-muted mt-2 leading-snug">{p.why_prioritized}</p>}
  </button>
);

export const PriorityDetail = ({ p, onClose }) => (
  <Drawer open={!!p} onClose={onClose} title={p?.title || "Priority"}>
    {p && (
      <div className="space-y-4 text-sm" data-testid="v2-priority-detail">
        <div className="flex flex-wrap items-center gap-1.5">
          <StatusBadge status="open" />
          <SevBadge severity={p.severity} />
          <BandBadge band={p.priority_band} />
          <span className="text-[11px] px-2 py-0.5 rounded-full bg-white/6 osq-muted">Effort: {p.effort || "—"}</span>
        </div>

        <Block title="Why this matters">{p.why_prioritized || "—"}</Block>
        {p.recommended_action && <Block title="Recommended action" accent>{p.recommended_action}</Block>}
        {p.expected_improvement && <Block title="Expected improvement">{p.expected_improvement}</Block>}

        {p.affected_pages != null && (
          <div>
            <p className="text-xs font-semibold osq-muted mb-1.5">Affected pages ({p.affected_pages})</p>
            <div className="space-y-1">
              {(p.sample_pages || []).map((u) => (
                <a key={u} href={u} target="_blank" rel="noreferrer"
                  className="flex items-center gap-1 text-xs text-[#34E3A6] break-all hover:underline">
                  <ExternalLink className="h-3 w-3 shrink-0" />{u}
                </a>
              ))}
              {p.affected_pages > (p.sample_pages || []).length && (
                <p className="text-[11px] osq-muted">+ {p.affected_pages - (p.sample_pages || []).length} more page(s)</p>
              )}
            </div>
          </div>
        )}
      </div>
    )}
  </Drawer>
);

const Block = ({ title, children, accent }) => (
  <div className={`rounded-lg p-3 ${accent ? "bg-[#34E3A6]/8 border border-[#34E3A6]/20" : "border border-white/8"}`}>
    <p className="text-xs font-semibold osq-muted mb-1">{title}</p>
    <p className="leading-relaxed">{children}</p>
  </div>
);

const FILTERS = [
  { key: "all", label: "All" },
  { key: "quick", label: "Quick Wins", icon: Zap },
  { key: "critical", label: "Critical" },
  { key: "high", label: "High" },
  { key: "medium", label: "Medium" },
  { key: "strategic", label: "Strategic", icon: Target },
];

const IssuesViewV2 = ({ auditId }) => {
  const { data: sc, isLoading, isError } = useV2Scores(auditId);
  const [filter, setFilter] = useState("all");
  const [open, setOpen] = useState(null);

  const counts = useMemo(() => {
    const p = sc?.priorities || [];
    return {
      quick: (sc?.quick_wins || []).length,
      critical: p.filter((x) => x.severity === "critical").length,
      high: p.filter((x) => x.severity === "high").length,
      medium: p.filter((x) => x.severity === "medium").length,
      strategic: p.filter((x) => x.severity === "strategic").length,
    };
  }, [sc]);

  if (isLoading) return <OsqLoader />;
  if (isError || !sc) return <p className="osq-muted text-sm" data-testid="issues-v2-empty">Findings are not available for this audit yet.</p>;

  const list = filter === "quick" ? (sc.quick_wins || [])
    : filter === "all" ? (sc.priorities || [])
      : (sc.priorities || []).filter((p) => p.severity === filter);

  return (
    <div className="space-y-4" data-testid="issues-view-v2">
      <div className="flex flex-wrap gap-1.5">
        {FILTERS.map((f) => (
          <button key={f.key} onClick={() => setFilter(f.key)} data-testid={`v2-issue-filter-${f.key}`}
            className={`inline-flex items-center gap-1 text-xs px-3 py-1.5 rounded-full border transition-colors ${filter === f.key ? "border-[#34E3A6]/50 bg-[#34E3A6]/10 text-[#34E3A6]" : "border-white/10 osq-muted hover:text-white"}`}>
            {f.icon && <f.icon className="h-3 w-3" />}{f.label}{counts[f.key] != null ? ` (${counts[f.key]})` : ""}
          </button>
        ))}
      </div>

      <p className="osq-muted text-xs flex items-center gap-1">
        <ArrowUpRight className="h-3.5 w-3.5" />
        {sc.total_priority_groups || (sc.priorities || []).length} prioritised finding group(s), ranked by impact across your site.
      </p>

      <div className="grid grid-cols-1 gap-2" data-testid="v2-priority-list">
        {list.length === 0
          ? <p className="osq-muted text-sm py-6 text-center">No findings in this view.</p>
          : list.map((p, i) => <PriorityCard key={`${p.title}-${i}`} p={p} onOpen={setOpen} />)}
      </div>

      <PriorityDetail p={open} onClose={() => setOpen(null)} />
    </div>
  );
};

export default IssuesViewV2;
