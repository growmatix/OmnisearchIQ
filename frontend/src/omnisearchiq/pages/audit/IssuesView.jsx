import React, { useState } from "react";
import { OsqLoader } from "../../components/audit-ui";
import { IssueGroupTable, IssueGroupDetail } from "../../components/issues-ui";
import { useIssueGroups, useIssuesSummary } from "../../lib/osqQueries";

const SEVS = [
  { key: "all", label: "All" },
  { key: "Critical", label: "Critical", ck: "critical" },
  { key: "High", label: "High", ck: "high" },
  { key: "Medium", label: "Medium", ck: "medium" },
  { key: "Low", label: "Low", ck: "low" },
  { key: "Opportunity", label: "Opportunities", ck: "opportunity" },
];

const IssuesView = ({ auditId }) => {
  const [sev, setSev] = useState("all");
  const [showResolved, setShowResolved] = useState(false);
  const [open, setOpen] = useState(null);

  const params = { include_resolved: showResolved };
  if (sev !== "all") params.severity = sev;
  const { data: groups, isLoading } = useIssueGroups(auditId, params);
  const { data: summary } = useIssuesSummary(auditId);
  const bySev = summary?.by_severity || {};

  return (
    <div className="space-y-4" data-testid="issues-view">
      <div className="flex flex-wrap items-center gap-2 justify-between">
        <div className="flex flex-wrap gap-1.5">
          {SEVS.map((s) => (
            <button key={s.key} onClick={() => setSev(s.key)} data-testid={`sev-filter-${s.key.toLowerCase()}`}
              className={`text-xs px-3 py-1.5 rounded-full border transition-colors ${sev === s.key ? "border-[#00D5F4]/50 bg-[#00D5F4]/10 text-[#00D5F4]" : "border-white/10 osq-muted hover:text-white"}`}>
              {s.label}{s.ck != null && ` (${bySev[s.ck] ?? 0})`}
            </button>
          ))}
        </div>
        <label className="flex items-center gap-2 text-xs osq-muted cursor-pointer" data-testid="show-resolved-toggle">
          <input type="checkbox" checked={showResolved} onChange={(e) => setShowResolved(e.target.checked)} className="accent-[#00D5F4]" />
          Show fixed / ignored
        </label>
      </div>

      {isLoading ? <OsqLoader /> : (
        <>
          <p className="osq-muted text-xs">{groups?.length || 0} issue type(s){summary ? ` · ${summary.affected_pages} affected pages · ${summary.total_occurrences} findings` : ""}</p>
          <IssueGroupTable groups={groups || []} onOpen={setOpen} showTab />
        </>
      )}

      <IssueGroupDetail groupId={open} auditId={auditId} onClose={() => setOpen(null)} />
    </div>
  );
};

export default IssuesView;
