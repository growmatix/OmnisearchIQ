import React, { useState, useEffect, useCallback } from "react";
import { useSearchParams } from "react-router-dom";
import { PlayCircle, RefreshCw, Loader2 } from "lucide-react";
import { toast } from "sonner";
import { PageHeader } from "../components/EmptyState";
import { AnalysisPrompt, OsqLoader } from "../components/audit-ui";
import { useResolvedAudit } from "../lib/osqQueries";
import { api } from "../lib/api";
import AuditOverview from "./audit/AuditOverview";
import IssuesView from "./audit/IssuesView";
import CategoryView from "./audit/CategoryView";
import PagesView from "./audit/PagesView";
import AuditOverviewV2 from "./audit/AuditOverviewV2";
import IssuesViewV2 from "./audit/IssuesViewV2";
import CategoryViewV2 from "./audit/CategoryViewV2";
import PagesViewV2 from "./audit/PagesViewV2";
import AuditPage from "./AuditPage";

const TABS = ["Overview", "Issues", "SEO", "Technical SEO", "Content",
  "AEO", "GEO & AI", "Internal Links", "Schema", "Pages", "Crawl Details"];
const CATEGORY_TABS = ["SEO", "Technical SEO", "Content", "AEO", "GEO & AI", "Internal Links", "Schema"];

const WebsiteAudit = () => {
  const [params] = useSearchParams();
  const autostart = params.get("autostart") === "1";
  const initial = params.get("tab");
  const [tab, setTab] = useState(
    autostart ? "Crawl Details" : (TABS.includes(initial) ? initial : "Overview"));
  const { loading, site, audit } = useResolvedAudit();
  const auditId = audit?.id;
  const isV2 = audit && String(audit.audit_engine_version) === "2.0";
  const analyzed = isV2 ? true : (audit && (audit.analyzed || audit.analysis));
  const [status, setStatus] = useState(null);
  const [starting, setStarting] = useState(false);

  const poll = useCallback(async () => {
    if (!site?.id) return;
    try { setStatus(await api.websiteAuditStatus(site.id)); } catch (e) { /* ignore */ }
  }, [site?.id]);

  useEffect(() => {
    if (!site?.id) return;
    poll();
    const running = status?.state === "RUNNING";
    const iv = setInterval(poll, running ? 2500 : 15000);
    return () => clearInterval(iv);
  }, [site?.id, poll, status?.state]);

  const handleRerun = async () => {
    if (!site?.id || starting) return;
    setStarting(true);
    try {
      const r = await api.startV2Crawl(site.id, "MANUAL");
      if (r?.already_running) toast.info("An audit is already in progress for this website.");
      else toast.success("Website audit started. You'll see live progress here.");
      setTab("Crawl Details");
      poll();
    } catch (e) {
      toast.error(e?.response?.data?.detail || "Could not start the audit. Please try again shortly.");
    } finally { setStarting(false); }
  };

  const running = status?.state === "RUNNING";

  return (
    <div className="space-y-6" data-testid="website-audit-page">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div className="flex items-center gap-2 flex-wrap">
          <PageHeader title="Website Audit" subtitle="Analyze → Understand → Prioritize → Fix" />
        </div>
        {analyzed && (
          <button onClick={handleRerun} disabled={starting || running} data-testid="rerun-audit-button"
            className="inline-flex items-center gap-2 shrink-0 rounded-xl border border-[#3D74F5]/40 bg-[#3D74F5]/10 px-4 py-2 text-sm font-semibold text-[#7AA2FF] hover:bg-[#3D74F5]/20 focus:outline-none focus:ring-2 focus:ring-[#3D74F5]/50 transition-colors disabled:opacity-60 disabled:cursor-not-allowed">
            {running ? <Loader2 className="h-4 w-4 animate-spin" /> : <RefreshCw className="h-4 w-4" />}
            {running ? "Audit in Progress" : "Re-run Audit"}
          </button>
        )}
      </div>

      {running && (
        <div className="osq-card rounded-2xl p-4" data-testid="audit-progress-banner">
          <div className="flex items-center justify-between text-sm mb-2">
            <span className="font-semibold flex items-center gap-2"><Loader2 className="h-4 w-4 animate-spin text-[#7AA2FF]" /> {status.stage || "Working"}</span>
            <span className="osq-muted">{status.progress_percent || 0}%</span>
          </div>
          <div className="h-2 rounded-full bg-white/8 overflow-hidden">
            <div className="h-full bg-[#3D74F5] transition-all duration-500" style={{ width: `${Math.max(3, status.progress_percent || 0)}%` }} />
          </div>
          {(status.pages_discovered > 0) && (
            <p className="text-xs osq-muted mt-2">{status.pages_completed || 0} of {status.pages_discovered} discovered pages processed</p>
          )}
        </div>
      )}

      <div className="flex gap-1 overflow-x-auto border-b border-white/8 pb-px -mx-1 px-1" data-testid="audit-subnav">
        {TABS.map((t) => (
          <button key={t} onClick={() => setTab(t)} data-testid={`audit-tab-${t.toLowerCase().replace(/[^a-z]+/g, "-")}`}
            className={`whitespace-nowrap px-3.5 py-2 rounded-lg text-sm font-medium transition-colors ${tab === t ? "text-[#7AA2FF] bg-[#3D74F5]/10" : "osq-muted hover:text-white hover:bg-white/5"}`}>
            {t}
          </button>
        ))}
      </div>

      {loading ? <OsqLoader />
        : !site ? <AnalysisPrompt title="Add your website to begin" description="Start an audit to unlock your Search Presence Score and findings." />
          : (
            <>
              {isV2 ? (
                <>
                  {tab === "Overview" && <AuditOverviewV2 auditId={auditId} onTab={setTab} />}
                  {tab === "Issues" && <IssuesViewV2 auditId={auditId} />}
                  {CATEGORY_TABS.includes(tab) && <CategoryViewV2 tab={tab} auditId={auditId} />}
                  {tab === "Pages" && <PagesViewV2 auditId={auditId} />}
                  {tab === "Crawl Details" && <AuditPage />}
                </>
              ) : (
                <>
                  {tab === "Overview" && <AuditOverview auditId={auditId} analyzed={analyzed} onTab={setTab} />}
                  {tab === "Issues" && (analyzed ? <IssuesView auditId={auditId} /> : <AnalysisPrompt />)}
                  {CATEGORY_TABS.includes(tab) &&
                    (analyzed ? <CategoryView tab={tab} auditId={auditId} /> : <AnalysisPrompt />)}
                  {tab === "Pages" && (analyzed ? <PagesView auditId={auditId} audit={audit} /> : <AnalysisPrompt />)}
                  {tab === "Crawl Details" && <AuditPage />}
                </>
              )}
            </>
          )}
    </div>
  );
};

export default WebsiteAudit;
