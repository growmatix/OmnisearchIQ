import React, { useEffect, useMemo, useState } from "react";
import { FileText, ExternalLink, CheckCircle2, XCircle, Search } from "lucide-react";
import { api } from "../../lib/api";
import {
  SEV_META, sevKey, sevRank, PRIO_META, HealthPill, PriorityBadge, SeverityBadge,
  Drawer, EvidenceList, AnalysisPrompt, OsqLoader, CATEGORY_META,
} from "../../components/audit-ui";

const PageDrawer = ({ pageId, url, topic, issues, onClose }) => {
  const [detail, setDetail] = useState(null);
  useEffect(() => {
    (async () => { try { setDetail(await api.getPage(pageId)); } catch (e) { setDetail(null); } })();
  }, [pageId]);
  const p = detail?.page;
  return (
    <Drawer open onClose={onClose} title={topic?.detected_primary_topic || p?.title || url}>
      <a href={url} target="_blank" rel="noreferrer" className="text-sm text-[#22D3EE] hover:underline break-all flex items-center gap-1 mb-5">
        {url} <ExternalLink className="h-3.5 w-3.5 shrink-0" />
      </a>
      {topic && (
        <div className="osq-card rounded-xl p-4 mb-4 grid grid-cols-2 gap-3 text-sm">
          <div><p className="osq-muted text-xs">Primary topic</p><p className="font-medium">{topic.detected_primary_topic}</p></div>
          <div><p className="osq-muted text-xs">Confidence</p><p className="font-medium">{topic.confidence}%</p></div>
          <div><p className="osq-muted text-xs">Search intent</p><p className="font-medium">{topic.intent}</p></div>
          <div><p className="osq-muted text-xs">Page type</p><p className="font-medium">{topic.content_type}</p></div>
          {topic.secondary_topics?.length > 0 && (
            <div className="col-span-2"><p className="osq-muted text-xs">Secondary topics</p><p className="font-medium">{topic.secondary_topics.join(", ")}</p></div>
          )}
        </div>
      )}
      {p && (
        <div className="osq-card rounded-xl p-4 mb-4 grid grid-cols-3 gap-3 text-sm">
          <div><p className="osq-muted text-xs">Words</p><p className="font-medium">{p.word_count ?? "—"}</p></div>
          <div><p className="osq-muted text-xs">Internal links</p><p className="font-medium">{p.internal_link_count ?? "—"}</p></div>
          <div><p className="osq-muted text-xs">Indexable</p><p className="font-medium">{p.indexable == null ? "—" : p.indexable ? "Yes" : "No"}</p></div>
          <div className="col-span-3"><p className="osq-muted text-xs">Title</p><p className="font-medium">{p.title || "—"}</p></div>
          <div className="col-span-3"><p className="osq-muted text-xs">Meta description</p><p>{p.meta_description || "—"}</p></div>
        </div>
      )}
      <p className="font-semibold mb-2">Issues on this page ({issues.length})</p>
      {issues.length === 0 ? <p className="osq-muted text-sm">No active issues found. 🎉</p> : (
        <div className="space-y-2">
          {issues.map((i) => (
            <div key={i.id} className="rounded-xl border border-white/10 p-3">
              <div className="flex items-center gap-2"><SeverityBadge severity={i.severity} /><span className="font-medium text-sm">{i.name}</span></div>
              <EvidenceList evidence={i.evidence} />
              {i.verification && <p className="text-xs osq-muted mt-1">Verify: {i.verification}</p>}
            </div>
          ))}
        </div>
      )}
    </Drawer>
  );
};

const PagesView = ({ audit }) => {
  const [pages, setPages] = useState(null);
  const [issues, setIssues] = useState([]);
  const [loading, setLoading] = useState(true);
  const [q, setQ] = useState("");
  const [sel, setSel] = useState(null);

  const topics = audit?.intelligence?.primary_topics || {};

  useEffect(() => {
    (async () => {
      if (!audit) { setLoading(false); return; }
      try {
        const [p, iss] = await Promise.all([api.listAuditPages(audit.id), api.listAuditIssues(audit.id)]);
        setPages(p || []); setIssues(iss || []);
      } catch (e) { setPages([]); } finally { setLoading(false); }
    })();
  }, [audit]);

  const issuesByUrl = useMemo(() => {
    const m = {};
    for (const i of issues) {
      if (i.status === "fixed" || i.status === "ignored") continue;
      (m[i.url] = m[i.url] || []).push(i);
    }
    return m;
  }, [issues]);

  const rows = useMemo(() => {
    if (!pages) return [];
    return pages.map((p) => {
      const pIssues = issuesByUrl[p.url] || [];
      let worst = "healthy", topPrio = null;
      for (const i of pIssues) {
        if (sevRank(i.severity) > sevRank(worst === "healthy" ? "" : worst)) worst = sevKey(i.severity);
        if (!topPrio || (PRIO_META[i.priority]?.rank || 0) > (PRIO_META[topPrio]?.rank || 0)) topPrio = i.priority;
      }
      return { page: p, topic: topics[p.url], issues: pIssues, worst, priority: topPrio };
    }).filter((r) => !q || r.page.url.toLowerCase().includes(q.toLowerCase()) || (r.topic?.detected_primary_topic || "").toLowerCase().includes(q.toLowerCase()))
      .sort((a, b) => b.issues.length - a.issues.length);
  }, [pages, issuesByUrl, topics, q]);

  if (loading) return <OsqLoader />;
  if (!audit || !audit.analysis) return <AnalysisPrompt />;
  if ((pages || []).length === 0) return <div className="osq-card rounded-2xl p-10 text-center osq-muted">No analyzed pages found for this audit.</div>;

  return (
    <div className="space-y-4" data-testid="pages-view">
      <div className="relative max-w-sm">
        <Search className="h-4 w-4 osq-muted absolute left-3 top-1/2 -translate-y-1/2" />
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search pages or topics…"
          className="w-full pl-9 pr-3 py-2 rounded-xl osq-card border border-white/10 text-sm focus:border-[#34E3A6]/50 outline-none" data-testid="pages-search" />
      </div>
      <div className="osq-card rounded-2xl overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left osq-muted border-b" style={{ borderColor: "var(--osq-border)" }}>
                <th className="px-4 py-3 font-medium">Page</th>
                <th className="px-4 py-3 font-medium">Health</th>
                <th className="px-4 py-3 font-medium">Primary Topic</th>
                <th className="px-4 py-3 font-medium">Words</th>
                <th className="px-4 py-3 font-medium">Index</th>
                <th className="px-4 py-3 font-medium">Issues</th>
                <th className="px-4 py-3 font-medium">Priority</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.page.id} onClick={() => setSel(r)} className="border-b hover:bg-white/[0.03] cursor-pointer" style={{ borderColor: "var(--osq-border)" }} data-testid="page-row">
                  <td className="px-4 py-3 max-w-xs">
                    <p className="font-medium truncate" title={r.page.title || r.page.url}>{r.page.title || "(untitled)"}</p>
                    <p className="osq-muted text-xs truncate" title={r.page.url}>{r.page.url}</p>
                  </td>
                  <td className="px-4 py-3"><HealthPill worst={r.worst} /></td>
                  <td className="px-4 py-3 max-w-[160px]"><span className="truncate block">{r.topic?.detected_primary_topic || "—"}</span></td>
                  <td className="px-4 py-3">{r.page.word_count ?? "—"}</td>
                  <td className="px-4 py-3">{r.page.indexable == null ? "—" : r.page.indexable ? <CheckCircle2 className="h-4 w-4 text-[#34E3A6]" /> : <XCircle className="h-4 w-4 text-rose-400" />}</td>
                  <td className="px-4 py-3">{r.issues.length}</td>
                  <td className="px-4 py-3">{r.priority ? <PriorityBadge priority={r.priority} /> : <span className="osq-muted text-xs">—</span>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {sel && <PageDrawer pageId={sel.page.id} url={sel.page.url} topic={sel.topic} issues={sel.issues} onClose={() => setSel(null)} />}
    </div>
  );
};

export default PagesView;
