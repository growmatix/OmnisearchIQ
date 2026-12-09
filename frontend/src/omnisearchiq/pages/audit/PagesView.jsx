import React, { useMemo, useState } from "react";
import { Search, ExternalLink, FileText } from "lucide-react";
import { OsqLoader, HealthPill, PriorityBadge, SeverityBadge, Drawer, sevRank, sevKey } from "../../components/audit-ui";
import { useAuditPages, useIssueGroups } from "../../lib/osqQueries";

const PRIO_RANK = { "Fix First": 5, "High Impact": 4, "Strategic": 3, "Quick Win": 2, "Maintenance": 1 };
const TAB_DOT = ["SEO", "Content", "AEO", "GEO & AI"];

const Dot = ({ sev }) => {
  const c = !sev ? "bg-[#3D74F5]" : sevRank(sev) >= 4 ? "bg-rose-400" : sevRank(sev) >= 3 ? "bg-amber-400" : "bg-sky-400";
  return <span className={`inline-block h-2.5 w-2.5 rounded-full ${c}`} title={sev || "OK"} />;
};

const PagesView = ({ auditId, audit }) => {
  const { data: pages, isLoading } = useAuditPages(auditId);
  const { data: groups } = useIssueGroups(auditId, { with_occurrences: true });
  const [q, setQ] = useState("");
  const [limit, setLimit] = useState(50);
  const [sel, setSel] = useState(null);

  const topics = audit?.intelligence?.primary_topics || {};

  // url -> [{group meta, sev, tab}]
  const byUrl = useMemo(() => {
    const m = {};
    for (const g of groups || []) {
      for (const o of (g.occurrences || [])) {
        (m[o.url] = m[o.url] || []).push({ name: g.name, severity: g.severity, tab: g.tab, priority: g.priority, rule_id: g.rule_id, evidence: o.evidence });
      }
    }
    return m;
  }, [groups]);

  const rows = useMemo(() => {
    return (pages || []).map((p) => {
      const gs = byUrl[p.url] || [];
      const worst = gs.reduce((w, x) => (sevRank(x.severity) > sevRank(w) ? x.severity : w), null);
      const prio = gs.reduce((w, x) => ((PRIO_RANK[x.priority] || 0) > (PRIO_RANK[w] || 0) ? x.priority : w), null);
      const tabSev = {};
      for (const x of gs) {
        if (!tabSev[x.tab] || sevRank(x.severity) > sevRank(tabSev[x.tab])) tabSev[x.tab] = x.severity;
      }
      return { ...p, groups: gs, issueTypes: gs.length, worst, prio, tabSev, topic: topics[p.url]?.detected_primary_topic };
    }).filter((r) => !q || r.url.toLowerCase().includes(q.toLowerCase()) || (r.title || "").toLowerCase().includes(q.toLowerCase()))
      .sort((a, b) => sevRank(b.worst) - sevRank(a.worst));
  }, [pages, byUrl, q, topics]);

  if (isLoading) return <OsqLoader />;

  return (
    <div className="space-y-4" data-testid="pages-view">
      <div className="relative max-w-sm">
        <Search className="h-4 w-4 osq-muted absolute left-3 top-1/2 -translate-y-1/2" />
        <input value={q} onChange={(e) => { setQ(e.target.value); setLimit(50); }} placeholder="Search pages…" data-testid="pages-search"
          className="w-full pl-9 pr-3 py-2 text-sm rounded-lg bg-white/5 border border-white/10 focus:border-[#3D74F5]/40 outline-none" />
      </div>
      <p className="osq-muted text-xs">{rows.length} analysed page(s)</p>

      <div className="osq-card rounded-2xl overflow-x-auto">
        <table className="w-full text-sm min-w-[720px]">
          <thead>
            <tr className="text-[11px] uppercase tracking-wide osq-muted border-b border-white/8">
              <th className="text-left px-4 py-3">Page</th>
              <th className="px-3">HTTP</th><th className="px-3">Health</th>
              <th className="text-left px-3">Primary Topic</th>
              <th className="px-3">SEO</th><th className="px-3">Content</th><th className="px-3">AEO</th><th className="px-3">GEO</th>
              <th className="px-3">Issue Types</th><th className="px-3">Priority</th>
            </tr>
          </thead>
          <tbody>
            {rows.slice(0, limit).map((r) => (
              <tr key={r.id} onClick={() => setSel(r)} data-testid="page-row"
                className="border-b border-white/6 hover:bg-white/[0.03] cursor-pointer">
                <td className="px-4 py-3 max-w-[280px]">
                  <p className="font-medium truncate">{r.title || r.url}</p>
                  <p className="osq-muted text-xs truncate">{r.url}</p>
                </td>
                <td className="px-3 text-center"><span className={r.status_code >= 400 ? "text-rose-400" : r.status_code >= 300 ? "text-amber-400" : "text-[#7AA2FF]"}>{r.status_code}</span></td>
                <td className="px-3 text-center"><HealthPill worst={r.worst ? sevKey(r.worst) : "healthy"} /></td>
                <td className="px-3 max-w-[160px]"><span className="truncate block osq-muted text-xs capitalize">{r.topic || "—"}</span></td>
                {TAB_DOT.map((t) => <td key={t} className="px-3 text-center"><Dot sev={r.tabSev[t]} /></td>)}
                <td className="px-3 text-center font-medium">{r.issueTypes}</td>
                <td className="px-3 text-center">{r.prio ? <PriorityBadge priority={r.prio} /> : <span className="osq-muted text-xs">—</span>}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {rows.length > limit && (
        <button onClick={() => setLimit(limit + 50)} className="btn-secondary text-sm mx-auto" data-testid="pages-load-more">Show more</button>
      )}

      <Drawer open={!!sel} onClose={() => setSel(null)} title={sel?.title || sel?.url || "Page"}>
        {sel && (
          <div className="space-y-4">
            <a href={sel.url} target="_blank" rel="noreferrer" className="text-sm text-[#7AA2FF] inline-flex items-center gap-1 break-all">{sel.url}<ExternalLink className="h-3 w-3 shrink-0" /></a>
            <div className="grid grid-cols-3 gap-2 text-center">
              <Meta label="HTTP" value={sel.status_code} />
              <Meta label="Words" value={sel.word_count ?? "—"} />
              <Meta label="Indexable" value={sel.indexable === false ? "No" : "Yes"} />
            </div>
            {sel.topic && <div className="rounded-lg border border-white/8 p-3"><p className="text-xs osq-muted">Primary topic</p><p className="text-sm font-medium capitalize">{sel.topic}</p></div>}
            {topics[sel.url] && (() => {
              const m = topics[sel.url];
              return (
                <div className="rounded-lg border border-white/8 p-3 space-y-2" data-testid="page-knowledge-profile">
                  <p className="text-sm font-display font-bold">Knowledge profile</p>
                  <div className="flex flex-wrap gap-1.5 text-[11px]">
                    {m.content_type && <span className="px-2 py-0.5 rounded-full bg-white/8">{m.content_type}</span>}
                    {m.purpose && <span className="px-2 py-0.5 rounded-full bg-[#8256F5]/15 text-[#8256F5]">Purpose: {m.purpose}</span>}
                    {m.intent && <span className="px-2 py-0.5 rounded-full bg-white/8">Intent: {m.intent}</span>}
                    {m.confidence_level && <span className="px-2 py-0.5 rounded-full bg-white/8">Topic conf: {m.confidence_level}</span>}
                  </div>
                  <div className="grid grid-cols-3 gap-2 text-center pt-1">
                    <Meta label="Answer quality" value={m.aeo_answer_quality ? `${m.aeo_answer_quality}` : "—"} />
                    <Meta label="Unique value" value={m.unique_value ?? "—"} />
                    <Meta label="Q / answered" value={`${m.answered_count ?? 0}/${m.question_count ?? 0}`} />
                  </div>
                  {m.entities?.length > 0 && <p className="text-xs osq-muted"><span className="font-medium text-white">Entities:</span> {m.entities.slice(0, 6).join(", ")}</p>}
                  {m.claims?.length > 0 && <p className="text-xs osq-muted"><span className="font-medium text-white">Claims:</span> {m.first_party_claims || 0} first-party, {m.third_party_unsourced || 0} third-party unsourced</p>}
                  {m.secondary_topics?.length > 0 && <p className="text-xs osq-muted capitalize"><span className="font-medium text-white">Secondary:</span> {m.secondary_topics.slice(0, 3).join(" · ")}</p>}
                </div>
              );
            })()}
            <div>
              <p className="text-sm font-display font-bold mb-2 flex items-center gap-2"><FileText className="h-4 w-4 text-[#7AA2FF]" /> Issues on this page ({sel.issueTypes})</p>
              {sel.groups.length === 0 ? <p className="osq-muted text-sm">No issues detected — this page is healthy.</p> : (
                <div className="space-y-2">
                  {sel.groups.map((g, i) => (
                    <div key={i} className="rounded-lg border border-white/8 p-3 flex items-start justify-between gap-3">
                      <div className="min-w-0"><p className="text-sm font-medium">{g.name}</p><p className="osq-muted text-xs">{g.tab}</p></div>
                      <SeverityBadge severity={g.severity} />
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}
      </Drawer>
    </div>
  );
};

const Meta = ({ label, value }) => (
  <div className="rounded-lg border border-white/8 p-3"><p className="text-lg font-display font-bold">{value}</p><p className="text-[11px] osq-muted">{label}</p></div>
);

export default PagesView;
