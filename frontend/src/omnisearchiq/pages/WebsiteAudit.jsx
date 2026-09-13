import React, { useState } from "react";
import { useSearchParams, useNavigate } from "react-router-dom";
import { PlayCircle, RotateCw } from "lucide-react";
import AuditPage from "./AuditPage";
import AuditOverview from "./audit/AuditOverview";
import IssuesView from "./audit/IssuesView";
import PagesView from "./audit/PagesView";
import { SubNav, Tip } from "../components/ui";
import { PageHeader } from "../components/EmptyState";
import { useLatestAudit } from "../lib/useOsq";
import { OsqLoader } from "../components/audit-ui";

const TABS = ["Overview", "Issues", "Pages", "Crawl Details"];
const PARAM_TO_TAB = { issues: "Issues", pages: "Pages", crawl: "Crawl Details", overview: "Overview" };

const WebsiteAudit = () => {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const autostart = params.get("autostart") === "1";
  const paramTab = PARAM_TO_TAB[(params.get("tab") || "").toLowerCase()];
  const [tab, setTab] = useState(paramTab || (autostart ? "Crawl Details" : "Overview"));
  const { loading, site, audit } = useLatestAudit();

  if (loading) return <OsqLoader />;

  return (
    <div>
      <PageHeader
        title={<span className="flex items-center">Website Audit <Tip text="Analyze your site, then understand and prioritize the SEO, technical, content, AEO and GEO findings that matter most." /></span>}
        subtitle="Analyze → Understand → Prioritize → Fix"
        right={
          <button onClick={() => { navigate("/app/audit?autostart=1"); setTab("Crawl Details"); }}
            className="btn-primary text-sm" data-testid="audit-run-button">
            {audit ? <RotateCw className="h-4 w-4" /> : <PlayCircle className="h-4 w-4" />}
            {audit ? "Re-run Audit" : "Run Audit"}
          </button>
        }
      />
      <SubNav tabs={TABS} active={tab} onChange={setTab} />
      {tab === "Overview" && <AuditOverview audit={audit} onTab={setTab} />}
      {tab === "Issues" && <IssuesView audit={audit} />}
      {tab === "Pages" && <PagesView audit={audit} />}
      {tab === "Crawl Details" && <AuditPage />}
    </div>
  );
};

export default WebsiteAudit;
