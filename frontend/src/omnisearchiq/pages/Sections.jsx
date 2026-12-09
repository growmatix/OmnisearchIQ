import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Search, Brain, Target, FileText, Users, TrendingUp, Download, Globe,
  Gauge, Loader2, PlayCircle, Lock,
} from "lucide-react";
import { api } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { EmptyState, PageHeader } from "../components/EmptyState";

const useWebsites = () => {
  const [state, setState] = useState({ loading: true, websites: [] });
  useEffect(() => {
    api.listWebsites().then((ws) => setState({ loading: false, websites: ws || [] }))
      .catch(() => setState({ loading: false, websites: [] }));
  }, []);
  return state;
};

const Loading = () => (
  <div className="flex items-center justify-center py-20"><Loader2 className="h-6 w-6 animate-spin text-[#7AA2FF]" /></div>
);

export const Overview = () => {
  const { user } = useAuth();
  const navigate = useNavigate();
  const { loading, websites } = useWebsites();

  useEffect(() => {
    if (!loading && websites.length === 0) navigate("/app/onboarding", { replace: true });
  }, [loading, websites, navigate]);

  if (loading) return <Loading />;
  if (websites.length === 0) return <Loading />;
  const site = websites[0];

  return (
    <div>
      <PageHeader title={`Welcome, ${user?.name?.split(" ")[0] || ""}`} subtitle="Your Search Intelligence workspace" />
      <div className="osq-card rounded-2xl p-6 mb-6 flex items-center gap-4">
        <span className="flex h-12 w-12 items-center justify-center rounded-xl bg-[#3D74F5]/12 border border-[#3D74F5]/25"><Globe className="h-6 w-6 text-[#7AA2FF]" /></span>
        <div className="min-w-0">
          <p className="font-display font-bold text-lg truncate">{site.business_name}</p>
          <p className="osq-muted text-sm truncate">{site.url}</p>
        </div>
        <span className="ml-auto text-xs px-3 py-1 rounded-full bg-[#3D74F5]/12 text-[#7AA2FF] border border-[#3D74F5]/25">{user?.access_tier === "full" ? "Full Access" : "Free"}</span>
      </div>

      <EmptyState
        icon={Gauge}
        title="No audit yet"
        description="Run your first audit to reveal your real Search Presence Score, category scores, findings and recommendations. Nothing here is simulated — scores appear only after a real crawl."
        action={
          <button className="btn-primary mt-6 justify-center" onClick={() => navigate("/app/audit")} data-testid="overview-run-audit">
            <PlayCircle className="h-4 w-4" /> Go to Audit
          </button>
        }
      />

      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4 mt-6">
        {[
          { icon: Search, label: "Audit", to: "/app/audit" },
          { icon: Brain, label: "Intelligence", to: "/app/intelligence" },
          { icon: Target, label: "Strategy", to: "/app/strategy" },
          { icon: FileText, label: "Content", to: "/app/content" },
          { icon: Users, label: "Competitors", to: "/app/competitors" },
          { icon: TrendingUp, label: "Progress", to: "/app/progress" },
        ].map(({ icon: I, label, to }) => (
          <button key={label} onClick={() => navigate(to)} className="osq-card rounded-2xl p-5 text-left hover:border-[#3D74F5]/40 transition-colors">
            <I className="h-5 w-5 text-[#7AA2FF]" />
            <p className="mt-3 font-semibold">{label}</p>
            <p className="osq-muted text-sm">Locked until first audit</p>
          </button>
        ))}
      </div>
    </div>
  );
};

const Simple = ({ title, subtitle, icon, description, locked }) => (
  <div>
    <PageHeader title={title} subtitle={subtitle} />
    <EmptyState icon={icon} title={`${title} will appear here`} description={description} locked={locked} />
  </div>
);

export const Audit = () => (
  <Simple title="Audit" subtitle="Analyze → Understand → Prioritize" icon={Search}
    description="Your crawl-based audit engine arrives in the next phase. Once live, you'll start a real crawl of your website and see deterministic scores and findings here." />
);
export const Intelligence = () => (
  <Simple title="Intelligence" subtitle="Topics, entities, semantic & topical authority" icon={Brain} locked
    description="Primary topic detection, entities, semantic SEO and topical authority are computed from real crawl data — available after your first audit." />
);
export const Strategy = () => (
  <Simple title="Strategy" subtitle="Generate My SEO Strategy" icon={Target} locked
    description="Your SEO and content strategy plus a 90-day roadmap are generated from real audit findings — available after your first audit." />
);
export const Content = () => (
  <Simple title="Content" subtitle="Inventory, gaps, clusters & topic map" icon={FileText} locked
    description="Content inventory, topic/question gaps, clusters and the topic map appear after your first audit." />
);
export const Competitors = () => (
  <Simple title="Competitors" subtitle="Up to 3 domains · structure-only comparison" icon={Users} locked
    description="Competitor analysis compares public crawl-derived structure only — never traffic, rankings or backlinks. Available after your first audit." />
);
export const Progress = () => (
  <Simple title="Progress" subtitle="Re-audit → Verify → Improve" icon={TrendingUp} locked
    description="Immutable audit history and fix verification (Open → Fixed → Recurring) appear after you have more than one audit." />
);
export const Reports = () => (
  <Simple title="Reports" subtitle="PDF · CSV · XLSX exports" icon={Download} locked
    description="Exportable reports are generated from real audit data — available after your first audit." />
);

export const Account = () => {
  const { user } = useAuth();
  const { loading, websites } = useWebsites();
  return (
    <div>
      <PageHeader title="Account" subtitle="Your profile & website" />
      <div className="grid md:grid-cols-2 gap-4">
        <div className="osq-card rounded-2xl p-6">
          <p className="text-sm osq-muted">Name</p><p className="font-medium">{user?.name}</p>
          <p className="text-sm osq-muted mt-4">Email</p><p className="font-medium">{user?.email}</p>
          <p className="text-sm osq-muted mt-4">Access tier</p>
          <p className="font-medium capitalize">{user?.access_tier}{user?.role === "admin" ? " · Admin" : ""}</p>
        </div>
        <div className="osq-card rounded-2xl p-6">
          <p className="text-sm osq-muted mb-2">Primary website</p>
          {loading ? <Loader2 className="h-5 w-5 animate-spin text-[#7AA2FF]" /> : websites[0] ? (
            <><p className="font-medium">{websites[0].business_name}</p><p className="osq-muted text-sm">{websites[0].url}</p></>
          ) : <p className="osq-muted text-sm">No website added yet.</p>}
        </div>
      </div>
    </div>
  );
};
