import React, { useEffect, useMemo, useState } from "react";
import { ChevronDown, ChevronRight, EyeOff, ExternalLink, Filter } from "lucide-react";
import { api } from "../../lib/api";
import {
  CATEGORY_META, SEV_META, sevKey, sevRank, SeverityBadge, PriorityBadge,
  StatusBadge, EvidenceList, AnalysisPrompt, OsqLoader,
} from "../../components/audit-ui";

const SEV_FILTERS = ["All", "Critical", "High", "Medium", "Low", "Opportunity"];

const IssueRow = ({ issue, onIgnore, ignoring }) => {
  const [open, setOpen] = useState(false);
  return (
    <div className="rounded-xl border border-white/10 overflow-hidden">
      <button onClick={() => setOpen((o) => !o)} className="w-full flex items-center gap-3 p-3 text-left hover:bg-white/[0.03]" data-testid="issue-row">
        {open ? <ChevronDown className="h-4 w-4 osq-muted shrink-0" /> : <ChevronRight className="h-4 w-4 osq-muted shrink-0" />}
        <SeverityBadge severity={issue.severity} />
        <span className="font-medium flex-1 min-w-0 truncate">{issue.name}</span>
        <PriorityBadge priority={issue.priority} />
        <StatusBadge status={issue.status} />
      </button>
      {open && (
        <div className="px-4 pb-4 pt-1 border-t border-white/10 text-sm space-y-3">
          <div className="flex items-center gap-2">
            <span className="osq-muted text-xs">Affected page:</span>
            <a href={issue.url} target="_blank" rel="noreferrer" className="text-[#22D3EE] hover:underline break-all flex items-center gap-1">
              {issue.url} <ExternalLink className="h-3 w-3 shrink-0" />
            </a>
          </div>
          <div>
            <span className="osq-muted text-xs">Evidence</span>
            <EvidenceList evidence={issue.evidence} />
            {(!issue.evidence || Object.keys(issue.evidence).length === 0) && <p className="osq-muted text-xs mt-1">No structured evidence recorded.</p>}
          </div>
          {issue.verification && (
            <div>
              <span className="osq-muted text-xs">How to verify the fix</span>
              <p className="mt-1">{issue.verification}</p>
            </div>
          )}
          <div className="flex items-center gap-3 text-xs osq-muted">
            <span>Rule: <b className="text-white">{issue.rule_id}</b></span>
            <span>Category: <b className="text-white">{CATEGORY_META[issue.category]?.label || issue.category}</b></span>
            {issue.occurrence_count > 1 && <span>Seen {issue.occurrence_count}×</span>}
          </div>
          {issue.status !== "ignored" && issue.status !== "fixed" && (
            <button onClick={() => onIgnore(issue.id)} disabled={ignoring}
              className="text-xs px-3 py-1.5 rounded-lg border border-white/10 osq-muted hover:text-white hover:border-white/30 transition-colors flex items-center gap-1.5 disabled:opacity-50"
              data-testid="ignore-issue-button">
              <EyeOff className="h-3.5 w-3.5" /> Ignore this issue
            </button>
          )}
        </div>
      )}
    </div>
  );
};

const IssuesView = ({ audit }) => {
  const [issues, setIssues] = useState(null);
  const [loading, setLoading] = useState(true);
  const [sev, setSev] = useState("All");
  const [showResolved, setShowResolved] = useState(false);
  const [expanded, setExpanded] = useState({});
  const [ignoring, setIgnoring] = useState(false);

  const load = async () => {
    if (!audit) { setLoading(false); return; }
    try { setIssues(await api.listAuditIssues(audit.id)); }
    catch (e) { setIssues([]); } finally { setLoading(false); }
  };
  useEffect(() => { load(); /* eslint-disable-next-line */ }, [audit]);

  const ignore = async (id) => {
    setIgnoring(true);
    try { await api.ignoreIssue(id); setIssues((prev) => prev.map((i) => (i.id === id ? { ...i, status: "ignored" } : i))); }
    catch (e) { /* noop */ } finally { setIgnoring(false); }
  };

  const filtered = useMemo(() => {
    if (!issues) return [];
    return issues.filter((i) => {
      const resolved = i.status === "fixed" || i.status === "ignored";
      if (!showResolved && resolved) return false;
      if (sev !== "All" && sevKey(i.severity) !== sev.toLowerCase()) return false;
      return true;
    });
  }, [issues, sev, showResolved]);

  const groups = useMemo(() => {
    const g = {};
    for (const i of filtered) (g[i.category] = g[i.category] || []).push(i);
    for (const k of Object.keys(g)) g[k].sort((a, b) => sevRank(b.severity) - sevRank(a.severity));
    return Object.entries(g).sort((a, b) => b[1].length - a[1].length);
  }, [filtered]);

  if (loading) return <OsqLoader />;
  if (!audit || !audit.analysis) return <AnalysisPrompt />;

  const total = filtered.length;

  return (
    <div className="space-y-4" data-testid="issues-view">
      <div className="flex flex-wrap items-center gap-2">
        <span className="flex items-center gap-1.5 text-sm osq-muted mr-1"><Filter className="h-4 w-4" /> Severity</span>
        {SEV_FILTERS.map((s) => (
          <button key={s} onClick={() => setSev(s)}
            className={`text-xs px-3 py-1.5 rounded-full border transition-colors ${sev === s ? "bg-[#34E3A6]/12 text-[#34E3A6] border-[#34E3A6]/30" : "border-white/10 osq-muted hover:text-white"}`}
            data-testid={`sev-filter-${s.toLowerCase()}`}>
            {s}
          </button>
        ))}
        <label className="ml-auto flex items-center gap-2 text-xs osq-muted cursor-pointer">
          <input type="checkbox" checked={showResolved} onChange={(e) => setShowResolved(e.target.checked)} className="accent-[#34E3A6]" data-testid="show-resolved-toggle" />
          Show fixed / ignored
        </label>
      </div>

      <p className="text-sm osq-muted">{total} finding{total === 1 ? "" : "s"} across {groups.length} categor{groups.length === 1 ? "y" : "ies"}.</p>

      {groups.length === 0 ? (
        <div className="osq-card rounded-2xl p-10 text-center osq-muted">No issues match your filters. 🎉</div>
      ) : groups.map(([cat, list]) => {
        const isOpen = expanded[cat] ?? true;
        return (
          <div key={cat} className="osq-card rounded-2xl overflow-hidden" data-testid={`issue-group-${cat}`}>
            <button onClick={() => setExpanded((e) => ({ ...e, [cat]: !isOpen }))} className="w-full flex items-center gap-3 px-5 py-4 hover:bg-white/[0.03]">
              {isOpen ? <ChevronDown className="h-4 w-4 osq-muted" /> : <ChevronRight className="h-4 w-4 osq-muted" />}
              <span className="font-display font-bold">{CATEGORY_META[cat]?.label || cat}</span>
              <span className="text-xs px-2 py-0.5 rounded-full bg-white/5 border border-white/10 osq-muted">{list.length}</span>
            </button>
            {isOpen && <div className="px-4 pb-4 space-y-2">{list.map((i) => <IssueRow key={i.id} issue={i} onIgnore={ignore} ignoring={ignoring} />)}</div>}
          </div>
        );
      })}
    </div>
  );
};

export default IssuesView;
