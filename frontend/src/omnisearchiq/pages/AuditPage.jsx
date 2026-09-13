import React, { useEffect, useRef, useState, useCallback } from "react";
import { useSearchParams } from "react-router-dom";
import {
  Search, PlayCircle, Loader2, CheckCircle2, XCircle, AlertTriangle, Globe,
  FileSearch, Map, Link2, Layers, ChevronRight, Clock,
} from "lucide-react";
import { api } from "../lib/api";
import { PageHeader, EmptyState } from "../components/EmptyState";

const STAGES = [
  { key: "preparing", label: "Preparing website" },
  { key: "reading_robots", label: "Reading robots.txt" },
  { key: "reading_sitemap", label: "Reading sitemap" },
  { key: "discovering", label: "Discovering URLs" },
  { key: "crawling", label: "Crawling pages" },
  { key: "processing", label: "Processing page data" },
  { key: "completed", label: "Finalizing crawl" },
];
const ACTIVE = ["queued", "preparing", "reading_robots", "reading_sitemap", "discovering", "crawling", "processing", "running"];

const StatCard = ({ label, value, accent }) => (
  <div className="osq-card rounded-xl p-4">
    <p className="text-2xl font-display font-bold" style={accent ? { color: accent } : {}}>{value ?? 0}</p>
    <p className="text-xs osq-muted mt-1">{label}</p>
  </div>
);

const StatusPill = ({ code, excluded, failed }) => {
  if (failed) return <span className="text-xs px-2 py-0.5 rounded-full bg-rose-500/12 text-rose-400">Failed</span>;
  if (excluded) return <span className="text-xs px-2 py-0.5 rounded-full bg-slate-500/15 osq-muted">Excluded</span>;
  if (code == null) return <span className="text-xs px-2 py-0.5 rounded-full bg-slate-500/15 osq-muted">—</span>;
  const ok = code >= 200 && code < 300;
  const redir = code >= 300 && code < 400;
  const cls = ok ? "bg-[#34E3A6]/12 text-[#34E3A6]" : redir ? "bg-amber-500/12 text-amber-400" : "bg-rose-500/12 text-rose-400";
  return <span className={`text-xs px-2 py-0.5 rounded-full ${cls}`}>{code}</span>;
};

const LiveStages = ({ phase }) => {
  const activeIdx = STAGES.findIndex((s) => s.key === phase);
  return (
    <div className="space-y-2">
      {STAGES.map((s, i) => {
        const done = activeIdx > i || phase === "completed";
        const current = s.key === phase || (phase === "queued" && i === 0);
        return (
          <div key={s.key} className="flex items-center gap-3">
            <span className={`flex h-6 w-6 items-center justify-center rounded-full text-xs ${done ? "bg-[#34E3A6] text-[#04120C]" : current ? "bg-[#34E3A6]/20 text-[#34E3A6]" : "bg-white/5 osq-muted"}`}>
              {done ? <CheckCircle2 className="h-4 w-4" /> : current ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : i + 1}
            </span>
            <span className={`text-sm ${current ? "text-[#34E3A6] font-medium" : done ? "" : "osq-muted"}`}>{s.label}</span>
          </div>
        );
      })}
    </div>
  );
};

const AuditPage = () => {
  const [params] = useSearchParams();
  const [website, setWebsite] = useState(null);
  const [job, setJob] = useState(null);
  const [audit, setAudit] = useState(null);
  const [pages, setPages] = useState([]);
  const [loading, setLoading] = useState(true);
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState("");
  const pollRef = useRef(null);
  const autoStarted = useRef(false);

  const isActive = job && ACTIVE.includes(job.status);

  const loadResults = useCallback(async (auditId) => {
    try {
      const [a, p] = await Promise.all([api.getAudit(auditId), api.listAuditPages(auditId)]);
      setAudit(a);
      setPages(p);
    } catch (e) { /* ignore */ }
  }, []);

  const poll = useCallback((jobId) => {
    clearInterval(pollRef.current);
    pollRef.current = setInterval(async () => {
      try {
        const j = await api.getJob(jobId);
        setJob(j);
        if (!ACTIVE.includes(j.status)) {
          clearInterval(pollRef.current);
          if (j.audit_id) loadResults(j.audit_id);
        }
      } catch (e) { clearInterval(pollRef.current); }
    }, 2000);
  }, [loadResults]);

  const startCrawl = useCallback(async (wid) => {
    setStarting(true); setError(""); setPages([]); setAudit(null);
    try {
      const j = await api.startCrawl(wid);
      setJob(j);
      poll(j.id);
    } catch (e) {
      setError(e?.response?.data?.detail || "Could not start crawl.");
    } finally { setStarting(false); }
  }, [poll]);

  useEffect(() => {
    (async () => {
      try {
        const ws = await api.listWebsites();
        if (!ws || ws.length === 0) { setLoading(false); return; }
        const site = ws[0];
        setWebsite(site);
        const jobs = await api.listWebsiteJobs(site.id);
        if (jobs && jobs.length) {
          const latest = jobs[0];
          setJob(latest);
          if (ACTIVE.includes(latest.status)) poll(latest.id);
          else if (latest.audit_id) loadResults(latest.audit_id);
        }
        if (params.get("autostart") === "1" && !autoStarted.current && (!jobs || !jobs.length || !ACTIVE.includes(jobs[0].status))) {
          autoStarted.current = true;
          startCrawl(site.id);
        }
      } catch (e) { setError("Failed to load."); }
      finally { setLoading(false); }
    })();
    return () => clearInterval(pollRef.current);
  }, [params, poll, loadResults, startCrawl]);

  if (loading) return <div className="flex items-center justify-center py-20"><Loader2 className="h-6 w-6 animate-spin text-[#34E3A6]" /></div>;
  if (!website) return <PageHeader title="Audit" subtitle="Add a website first" />;

  const restricted = audit && (audit.access_restricted || audit.status === "access_restricted");
  const completed = job && job.status === "completed" && audit;
  const duration = audit?.started_wall && audit?.finished_at
    ? Math.max(1, Math.round((new Date(audit.finished_at) - new Date(audit.started_wall)) / 1000)) + "s" : "—";

  return (
    <div>
      <PageHeader title="Audit" subtitle="Analyze → Understand → Prioritize"
        right={<button onClick={() => startCrawl(website.id)} disabled={starting || isActive}
          className="btn-primary text-sm disabled:opacity-60" data-testid="start-crawl-button">
          {starting || isActive ? <Loader2 className="h-4 w-4 animate-spin" /> : <PlayCircle className="h-4 w-4" />}
          {isActive ? "Crawling…" : "Start / Re-run crawl"}
        </button>} />

      <div className="osq-card rounded-2xl p-5 mb-6 flex items-center gap-4">
        <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#34E3A6]/12 text-[#34E3A6]"><Globe className="h-5 w-5" /></span>
        <div className="min-w-0"><p className="font-semibold truncate">{website.business_name}</p><p className="osq-muted text-sm truncate">{website.url}</p></div>
      </div>

      {error && <div className="rounded-xl p-4 mb-6 border border-rose-500/40 bg-rose-500/10 text-rose-300 text-sm">{error}</div>}

      {/* LIVE PROGRESS */}
      {job && isActive && (
        <div className="osq-card rounded-2xl p-6 mb-6" data-testid="job-status-panel">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
            <LiveStages phase={job.status} />
            <div className="flex gap-6">
              <div className="text-center"><p className="text-3xl font-display font-bold gradient-text">{job.pages_discovered ?? 0}</p><p className="text-xs osq-muted">Discovered</p></div>
              <div className="text-center"><p className="text-3xl font-display font-bold gradient-text">{job.pages_crawled ?? 0}</p><p className="text-xs osq-muted">Crawled</p></div>
            </div>
          </div>
          {/* indeterminate bar (exact % is unknowable until discovery completes) */}
          <div className="mt-5 h-1.5 rounded-full bg-white/8 overflow-hidden">
            <div className="h-full w-1/3 bg-gradient-to-r from-transparent via-[#34E3A6] to-transparent animate-marquee" />
          </div>
        </div>
      )}

      {job && job.status === "failed" && (
        <div className="rounded-2xl p-5 mb-6 border border-rose-500/40 bg-rose-500/10" data-testid="job-failed">
          <p className="font-semibold text-rose-400 flex items-center gap-2"><XCircle className="h-5 w-5" /> Crawl failed</p>
          <p className="text-sm osq-muted mt-2">{job.error || "The crawl could not be completed."}</p>
        </div>
      )}

      {restricted && (
        <div className="rounded-2xl p-5 mb-6 border border-amber-500/40 bg-amber-500/10" data-testid="access-restricted-banner">
          <p className="font-semibold text-amber-400 flex items-center gap-2"><AlertTriangle className="h-5 w-5" /> Access Restricted — HTTP {audit.restriction_status || 403}</p>
          <p className="text-sm osq-muted mt-2">{audit.restriction_message}</p>
          <div className="flex flex-wrap gap-4 mt-3 text-xs osq-muted">
            <span>Discovered before restriction: <b className="text-amber-400">{audit.urls_discovered ?? 0}</b></span>
            <span>robots.txt: <b>{audit.robots_found ? "found" : "not found"}</b></span>
            <span>sitemap: <b>{audit.sitemap_found ? "available" : "not available"}</b></span>
          </div>
        </div>
      )}

      {/* POST-CRAWL SUMMARY + STATS */}
      {completed && !restricted && (
        <>
          <div className="rounded-2xl p-4 mb-6 border border-[#34E3A6]/30 bg-[#34E3A6]/[0.06] text-sm flex items-center gap-2" data-testid="crawl-complete-note">
            <CheckCircle2 className="h-5 w-5 text-[#34E3A6]" />
            <span>Crawl completed successfully. Search Intelligence scoring and issue analysis will be enabled by the next analysis phase.</span>
          </div>

          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-4">
            <StatCard label="URLs Discovered" value={audit.urls_discovered} accent="#34E3A6" />
            <StatCard label="Eligible" value={audit.urls_eligible} />
            <StatCard label="Crawled" value={audit.urls_crawled} accent="#22D3EE" />
            <StatCard label="HTML Pages" value={audit.html_pages} />
            <StatCard label="Excluded" value={audit.urls_excluded} />
            <StatCard label="Failed" value={audit.urls_failed} accent={audit.urls_failed ? "#fb7185" : undefined} />
            <StatCard label="Remaining (limit)" value={audit.remaining_due_to_limit} accent={audit.remaining_due_to_limit ? "#fbbf24" : undefined} />
            <StatCard label="Max Depth" value={audit.max_depth_reached} />
          </div>

          <div className="osq-card rounded-2xl p-5 mb-6 grid sm:grid-cols-2 lg:grid-cols-4 gap-4 text-sm">
            <div><p className="osq-muted text-xs">Audit ID</p><p className="font-mono text-xs truncate">{audit.id}</p></div>
            <div><p className="osq-muted text-xs">Crawl Date</p><p>{new Date(audit.finished_at || Date.now()).toLocaleString()}</p></div>
            <div><p className="osq-muted text-xs flex items-center gap-1"><Clock className="h-3 w-3" /> Duration</p><p>{duration}</p></div>
            <div><p className="osq-muted text-xs">Page Limit</p><p>{audit.page_limit}</p></div>
            <div><p className="osq-muted text-xs">robots.txt</p><p>{audit.robots_found ? "Found" : "Not found"}</p></div>
            <div><p className="osq-muted text-xs">Sitemap</p><p>{audit.sitemap_found ? "Available" : "Not available"}</p></div>
            <div><p className="osq-muted text-xs">Sequence</p><p>#{audit.sequence}</p></div>
          </div>

          {audit.exclusion_reasons && Object.keys(audit.exclusion_reasons).length > 0 && (
            <div className="osq-card rounded-2xl p-5 mb-6">
              <p className="font-semibold mb-3 flex items-center gap-2"><Layers className="h-4 w-4 text-[#34E3A6]" /> Exclusion reasons</p>
              <div className="flex flex-wrap gap-2">
                {Object.entries(audit.exclusion_reasons).map(([r, n]) => (
                  <span key={r} className="text-xs px-3 py-1 rounded-full bg-white/5 border border-white/10">{r}: <b>{n}</b></span>
                ))}
              </div>
            </div>
          )}
        </>
      )}

      {/* CRAWLED PAGES VERIFICATION TABLE */}
      {pages.length > 0 && (
        <div className="osq-card rounded-2xl overflow-hidden" data-testid="crawled-pages-table">
          <div className="px-5 py-4 border-b flex items-center gap-2" style={{ borderColor: "var(--osq-border)" }}>
            <FileSearch className="h-4 w-4 text-[#34E3A6]" /><p className="font-semibold">Crawled Pages ({pages.length})</p>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead><tr className="text-left osq-muted border-b" style={{ borderColor: "var(--osq-border)" }}>
                <th className="px-4 py-3 font-medium">URL</th>
                <th className="px-4 py-3 font-medium">Status</th>
                <th className="px-4 py-3 font-medium">Depth</th>
                <th className="px-4 py-3 font-medium">Title</th>
                <th className="px-4 py-3 font-medium">Words</th>
                <th className="px-4 py-3 font-medium">Links</th>
                <th className="px-4 py-3 font-medium">Index</th>
                <th className="px-4 py-3 font-medium">Schema</th>
              </tr></thead>
              <tbody>
                {pages.slice(0, 500).map((p) => (
                  <tr key={p.id} className="border-b hover:bg-white/[0.03]" style={{ borderColor: "var(--osq-border)" }}>
                    <td className="px-4 py-3 max-w-xs"><span className="truncate block" title={p.url}>{p.url}{p.exclusion_reason ? ` · ${p.exclusion_reason}` : ""}</span></td>
                    <td className="px-4 py-3"><StatusPill code={p.status_code} excluded={p.excluded} failed={p.failed} /></td>
                    <td className="px-4 py-3">{p.depth}</td>
                    <td className="px-4 py-3 max-w-[180px]"><span className="truncate block osq-muted" title={p.title || ""}>{p.title || "—"}</span></td>
                    <td className="px-4 py-3">{p.word_count ?? "—"}</td>
                    <td className="px-4 py-3">{p.internal_link_count ?? "—"}</td>
                    <td className="px-4 py-3">{p.indexable == null ? "—" : p.indexable ? <CheckCircle2 className="h-4 w-4 text-[#34E3A6]" /> : <XCircle className="h-4 w-4 text-rose-400" />}</td>
                    <td className="px-4 py-3">{p.has_structured_data == null ? "—" : p.has_structured_data ? <CheckCircle2 className="h-4 w-4 text-[#34E3A6]" /> : "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {!job && !isActive && pages.length === 0 && (
        <EmptyState icon={Search} title="No crawl yet"
          description="Start a crawl to discover and analyze your website's pages. Scores and issues arrive in the next phase — this step verifies exactly what was crawled." />
      )}
    </div>
  );
};

export default AuditPage;
