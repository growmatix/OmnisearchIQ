import React, { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { PlayCircle, RefreshCw } from "lucide-react";
import { PageHeader } from "../components/EmptyState";
import { AnalysisPrompt, OsqLoader } from "../components/audit-ui";
import { useResolvedAudit } from "../lib/osqQueries";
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

  return (
    <div className="space-y-6" data-testid="website-audit-page">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div className="flex items-center gap-2 flex-wrap">
          <PageHeader title="Website Audit" subtitle="Analyze → Understand → Prioritize → Fix" />
        </div>
        {analyzed && (
          <button onClick={() => setTab("Crawl Details")} data-testid="rerun-audit-button"
            className="inline-flex items-center gap-2 shrink-0 rounded-xl border border-[#34E3A6]/40 bg-[#34E3A6]/10 px-4 py-2 text-sm font-semibold text-[#34E3A6] hover:bg-[#34E3A6]/20 focus:outline-none focus:ring-2 focus:ring-[#34E3A6]/50 transition-colors">
            <RefreshCw className="h-4 w-4" /> Re-run Audit
          </button>
        )}
      </div>

      <div className="flex gap-1 overflow-x-auto border-b border-white/8 pb-px -mx-1 px-1" data-testid="audit-subnav">
        {TABS.map((t) => (
          <button key={t} onClick={() => setTab(t)} data-testid={`audit-tab-${t.toLowerCase().replace(/[^a-z]+/g, "-")}`}
            className={`whitespace-nowrap px-3.5 py-2 rounded-lg text-sm font-medium transition-colors ${tab === t ? "text-[#34E3A6] bg-[#34E3A6]/10" : "osq-muted hover:text-white hover:bg-white/5"}`}>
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
