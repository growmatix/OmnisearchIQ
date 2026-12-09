import React, { useMemo, useState } from "react";
import { Search, ExternalLink } from "lucide-react";
import { OsqLoader, Drawer } from "../../components/audit-ui";
import { StatusChip, scoreColor, SevBadge } from "../../components/v2-ui";
import { useV2PageScores } from "../../lib/osqQueries";

const ScoreCell = ({ score, status }) => {
  if (status === "INSUFFICIENT_EVIDENCE" || score == null)
    return <StatusChip status="INSUFFICIENT_EVIDENCE" showIcon={false} />;
  return <span className="font-display font-bold" style={{ color: scoreColor(score) }}>{score}</span>;
};

const PagesViewV2 = ({ auditId }) => {
  const { data: pages, isLoading, isError } = useV2PageScores(auditId);
  const [q, setQ] = useState("");
  const [limit, setLimit] = useState(50);
  const [sel, setSel] = useState(null);

  const rows = useMemo(() => {
    return (pages || [])
      .filter((p) => !q || (p.url || "").toLowerCase().includes(q.toLowerCase()) || (p.page_type || "").toLowerCase().includes(q.toLowerCase()))
      .sort((a, b) => (a.score ?? 999) - (b.score ?? 999));
  }, [pages, q]);

  if (isLoading) return <OsqLoader />;
  if (isError) return <p className="osq-muted text-sm" data-testid="pages-v2-empty">Page-level scores are not available for this audit yet.</p>;

  return (
    <div className="space-y-4" data-testid="pages-view-v2">
      <div className="relative max-w-sm">
        <Search className="h-4 w-4 osq-muted absolute left-3 top-1/2 -translate-y-1/2" />
        <input value={q} onChange={(e) => { setQ(e.target.value); setLimit(50); }} placeholder="Search pages…" data-testid="v2-pages-search"
          className="w-full pl-9 pr-3 py-2 text-sm rounded-lg bg-white/5 border border-white/10 focus:border-[#00D5F4]/40 outline-none" />
      </div>
      <p className="osq-muted text-xs">{rows.length} page(s) · sorted by weakest first</p>

      <div className="osq-card rounded-2xl overflow-x-auto">
        <table className="w-full text-sm min-w-[760px]">
          <thead>
            <tr className="text-[11px] uppercase tracking-wide osq-muted border-b border-white/8">
              <th className="text-left px-4 py-3">Page</th>
              <th className="px-3">Type</th>
              <th className="px-3">Score</th>
              <th className="px-3">Status</th>
              <th className="px-3">Coverage</th>
              <th className="text-left px-3">Weakest area</th>
            </tr>
          </thead>
          <tbody>
            {rows.slice(0, limit).map((r) => (
              <tr key={r.url} onClick={() => setSel(r)} data-testid="v2-page-row"
                className="border-b border-white/6 hover:bg-white/[0.03] cursor-pointer">
                <td className="px-4 py-3 max-w-[300px]"><span className="truncate block osq-muted text-xs">{r.url}</span></td>
                <td className="px-3 text-center text-xs">{r.page_type || "—"}</td>
                <td className="px-3 text-center"><ScoreCell score={r.score} status={r.score_status} /></td>
                <td className="px-3 text-center"><StatusChip status={r.score_status} showIcon={false} /></td>
                <td className="px-3 text-center text-xs">{Math.round((r.analysis_coverage || 0) * 100)}%</td>
                <td className="px-3 text-xs osq-muted">{r.weakest?.[0]?.dim || "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {rows.length > limit && (
        <button onClick={() => setLimit(limit + 50)} className="btn-secondary text-sm mx-auto" data-testid="v2-pages-load-more">Show more</button>
      )}

      <Drawer open={!!sel} onClose={() => setSel(null)} title={sel?.url || "Page"}>
        {sel && (
          <div className="space-y-4 text-sm" data-testid="v2-page-detail">
            <a href={sel.url} target="_blank" rel="noreferrer" className="text-sm text-[#00D5F4] inline-flex items-center gap-1 break-all">{sel.url}<ExternalLink className="h-3 w-3 shrink-0" /></a>
            <div className="grid grid-cols-3 gap-2 text-center">
              <Meta label="Score" value={sel.score_status === "INSUFFICIENT_EVIDENCE" || sel.score == null ? "—" : sel.score} />
              <Meta label="Coverage" value={`${Math.round((sel.analysis_coverage || 0) * 100)}%`} />
              <Meta label="Confidence" value={sel.confidence} />
            </div>
            <StatusChip status={sel.score_status} />

            {sel.dimensions && Object.keys(sel.dimensions).length > 0 && (
              <div>
                <p className="text-xs font-semibold osq-muted mb-1.5">Dimension scores</p>
                <div className="space-y-1.5">
                  {Object.entries(sel.dimensions).map(([dim, v]) => {
                    const pct = Math.round(v * 100);
                    return (
                      <div key={dim}>
                        <div className="flex items-center justify-between text-xs">
                          <span className="osq-muted">{dim}</span><span className="font-medium">{pct}</span>
                        </div>
                        <div className="h-1.5 rounded-full bg-white/8 overflow-hidden">
                          <div className="h-full rounded-full" style={{ width: `${pct}%`, background: scoreColor(pct) }} />
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}

            {(sel.top_issues || []).length > 0 && (
              <div>
                <p className="text-xs font-semibold osq-muted mb-1.5">Top issues on this page</p>
                <div className="space-y-2">
                  {sel.top_issues.map((it, i) => (
                    <div key={i} className="rounded-lg border border-white/8 p-3 flex items-start justify-between gap-3">
                      <div className="min-w-0"><p className="text-sm">{it.finding}</p><p className="osq-muted text-xs">{it.dimension}</p></div>
                      <SevBadge severity={it.severity} />
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </Drawer>
    </div>
  );
};

const Meta = ({ label, value }) => (
  <div className="rounded-lg border border-white/8 p-3"><p className="text-lg font-display font-bold">{value ?? "—"}</p><p className="text-[11px] osq-muted">{label}</p></div>
);

export default PagesViewV2;
