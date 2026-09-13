import React, { useState, useEffect } from "react";
import { FileText, Users, Target, TrendingUp, Download, User as UserIcon, Info } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";
import { api } from "../lib/api";
import { PageHeader } from "../components/EmptyState";
import { SubNav, FutureState, Tip } from "../components/ui";

const useTabs = (tabs) => {
  const [tab, setTab] = useState(tabs[0]);
  return [tab, setTab];
};

export const ContentStrategy = () => {
  const TABS = ["Overview", "Content Gaps", "Topic Map", "Topic Opportunities", "Question Opportunities", "Existing Content", "Content Plan"];
  const [tab, setTab] = useTabs(TABS);
  return (
    <div>
      <PageHeader title={<span className="flex items-center"><FileText className="h-6 w-6 text-[#34E3A6] mr-2" /> Content Strategy</span>}
        subtitle="Discover what to improve and what to create"
        right={<button className="btn-primary text-sm opacity-60 cursor-not-allowed" title="Available after your website audit" disabled>Generate My Content Strategy</button>} />
      <SubNav tabs={TABS} active={tab} onChange={setTab} />
      <FutureState title={`${tab} will appear here`}
        description="Your content strategy is generated from real audit findings — strong/weak/missing topics, pages to improve or create, pillar and question opportunities. Run a Website Audit first." />
    </div>
  );
};

export const CompetitorResearch = () => {
  const TABS = ["Overview", "Competitor Comparison", "Content Gaps", "Topic Gaps", "AEO/GEO Gaps"];
  const [tab, setTab] = useTabs(TABS);
  return (
    <div>
      <PageHeader title={<span className="flex items-center"><Users className="h-6 w-6 text-[#34E3A6] mr-2" /> Competitor Research</span>}
        subtitle="Compare your website with competitors" />
      <div className="rounded-xl p-3 mb-4 border border-white/10 bg-white/[0.03] text-xs osq-muted flex items-start gap-2">
        <Info className="h-4 w-4 mt-0.5 shrink-0 text-[#22D3EE]" />
        V1 compares crawlable public website content, topic coverage and structure only. It never uses competitor analytics, traffic estimates, rankings, backlinks or search volumes.
      </div>
      <SubNav tabs={TABS} active={tab} onChange={setTab} />
      <FutureState title={`${tab} will appear here`}
        description="Add up to 3 competitor domains and OmniSearchIQ compares public crawl-derived topic, content, AEO/GEO, entity and schema structure. Available after your first audit." />
    </div>
  );
};

export const SEOStrategy = () => {
  const TABS = ["Strategy Overview", "Today's Priorities", "90-Day Roadmap"];
  const [tab, setTab] = useTabs(TABS);
  return (
    <div>
      <PageHeader title={<span className="flex items-center"><Target className="h-6 w-6 text-[#34E3A6] mr-2" /> SEO Strategy</span>}
        subtitle="Get your prioritized growth plan"
        right={<button className="btn-primary text-sm opacity-60 cursor-not-allowed" title="Available after your website audit" disabled>Generate My SEO Strategy</button>} />
      <SubNav tabs={TABS} active={tab} onChange={setTab} />
      <FutureState title={`${tab} will appear here`}
        description="Your SEO strategy — executive summary, priorities, quick wins and a practical 90-day roadmap — is derived entirely from your real audit findings." />
    </div>
  );
};

export const ProgressView = () => (
  <div>
    <PageHeader title={<span className="flex items-center"><TrendingUp className="h-6 w-6 text-[#34E3A6] mr-2" /> Progress</span>}
      subtitle="See what improved between audits" />
    <FutureState title="Progress will appear after your second audit"
      description="Once you have more than one audit, you'll see Search Presence and health-category changes, issues Fixed / New / Recurring, and an immutable audit-history timeline. No history is fabricated." />
  </div>
);

export const ReportsView = () => (
  <div>
    <PageHeader title={<span className="flex items-center"><Download className="h-6 w-6 text-[#34E3A6] mr-2" /> Reports</span>}
      subtitle="Download and share your analysis" />
    <FutureState title="Reports unlock after your first audit"
      description="Full Website Audit, Executive Summary, SEO Strategy, Content Strategy, Progress and Issue exports (PDF / CSV / XLSX) will be generated from real audit data." />
  </div>
);

export const AccountView = () => {
  const { user, logout } = useAuth();
  const { mode, setMode } = useTheme();
  const [site, setSite] = useState(null);
  useEffect(() => { api.listWebsites().then((w) => setSite((w || [])[0])).catch(() => {}); }, []);
  return (
    <div>
      <PageHeader title={<span className="flex items-center"><UserIcon className="h-6 w-6 text-[#34E3A6] mr-2" /> Account</span>} subtitle="Profile, website, subscription & preferences" />
      <div className="grid md:grid-cols-2 gap-4">
        <div className="osq-card rounded-2xl p-6">
          <p className="font-semibold mb-3">Account</p>
          <p className="text-sm osq-muted">Name</p><p className="font-medium">{user?.name}</p>
          <p className="text-sm osq-muted mt-3">Email</p><p className="font-medium">{user?.email}</p>
        </div>
        <div className="osq-card rounded-2xl p-6">
          <p className="font-semibold mb-3">Website Settings</p>
          {site ? (<><p className="font-medium">{site.business_name}</p><p className="osq-muted text-sm">{site.url}</p>
            <p className="text-sm osq-muted mt-3">Industry</p><p>{site.industry || "—"}</p></>) : <p className="osq-muted text-sm">No website yet.</p>}
        </div>
        <div className="osq-card rounded-2xl p-6">
          <p className="font-semibold mb-3">Subscription</p>
          <p className="text-sm">Current plan: <b className="capitalize text-[#34E3A6]">{user?.access_tier === "full" ? "Full Access" : "Free"}</b></p>
          <p className="osq-muted text-xs mt-2">Plan management and billing arrive in a later phase.</p>
        </div>
        <div className="osq-card rounded-2xl p-6">
          <p className="font-semibold mb-3">Theme</p>
          <div className="flex gap-2">
            {["light", "dark", "system"].map((m) => (
              <button key={m} onClick={() => setMode(m)} className={`px-4 py-2 rounded-lg text-sm capitalize transition-colors ${mode === m ? "bg-[#34E3A6] text-[#04120C]" : "osq-card osq-muted hover:text-[#34E3A6]"}`}>{m}</button>
            ))}
          </div>
          <button onClick={logout} className="mt-6 text-sm text-red-400 hover:text-red-300">Log out</button>
        </div>
      </div>
    </div>
  );
};
