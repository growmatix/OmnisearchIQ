import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Globe, PlayCircle, Gauge, AlertTriangle, Search, FileText, Target, Users,
  TrendingUp, ArrowRight, X, Sparkles, ShieldQuestion,
} from "lucide-react";
import { api } from "../lib/api";
import { useAuth } from "../context/AuthContext";
import { PageHeader } from "../components/EmptyState";
import { Tip } from "../components/ui";

const HEALTH = [
  { label: "SEO Health", tip: "How well your pages are optimised for traditional search engines." },
  { label: "Technical Health", tip: "Crawlability, status codes, redirects, canonicals and indexability." },
  { label: "Content Health", tip: "Depth, uniqueness and intent-match of your page content." },
  { label: "AEO Readiness", tip: "How clearly your content answers questions for answer-driven search." },
  { label: "GEO & AI Readiness", tip: "How clearly your brand, entities and facts read to AI search systems." },
  { label: "Topical Authority", tip: "How completely and coherently your site covers important subjects." },
];

const QUICK = [
  { label: "Run Website Audit", icon: Search, to: "/app/audit?autostart=1" },
  { label: "View Website Issues", icon: AlertTriangle, to: "/app/audit" },
  { label: "Generate SEO Strategy", icon: Target, to: "/app/seo-strategy" },
  { label: "Build Content Strategy", icon: FileText, to: "/app/content-strategy" },
  { label: "Research Competitors", icon: Users, to: "/app/competitors" },
  { label: "View Progress", icon: TrendingUp, to: "/app/progress" },
];

const Dashboard = () => {
  const navigate = useNavigate();
  const { user } = useAuth();
  const [site, setSite] = useState(null);
  const [audit, setAudit] = useState(null);
  const [scores, setScores] = useState(null);
  const [attn, setAttn] = useState(null);
  const [priorities, setPriorities] = useState(null);
  const [loading, setLoading] = useState(true);
  const [hint, setHint] = useState(!localStorage.getItem("osq_dismiss_welcome"));

  useEffect(() => {
    (async () => {
      try {
        const ws = await api.listWebsites();
        if (!ws || ws.length === 0) { navigate("/app/onboarding", { replace: true }); return; }
        setSite(ws[0]);
        const audits = await api.listWebsiteAudits(ws[0].id);
        if (audits && audits.length) {
          const a = audits[0];
          setAudit(a);
          try {
            const sc = await api.getAuditScores(a.id);
            if (sc && sc.search_presence_score != null) setScores(sc);
            const iss = await api.listAuditIssues(a.id);
            const sev = (i) => (i.severity || "").toLowerCase();
            const act = (iss || []).filter((i) => !["fixed", "ignored"].includes(i.status));
            setAttn({
              critical: act.filter((i) => sev(i) === "critical").length,
              high: act.filter((i) => sev(i) === "high").length,
              quick: act.filter((i) => i.priority === "Quick Win").length,
              opportunities: act.filter((i) => sev(i) === "opportunity").length,
            });
            try {
              const f = await api.todaysFocus(a.id);
              setPriorities(f?.todays_focus || []);
            } catch (e) { /* ignore */ }
          } catch (e) { /* analysis may be pending */ }
        }
      } catch (e) { /* ignore */ } finally { setLoading(false); }
    })();
  }, [navigate]);

  const dismiss = () => { localStorage.setItem("osq_dismiss_welcome", "1"); setHint(false); };

  if (loading) return <div className="flex items-center justify-center py-20"><div className="h-6 w-6 rounded-full border-2 border-[#34E3A6] border-t-transparent animate-spin" /></div>;
  if (!site) return null;

  const lastAudit = audit ? new Date(audit.finished_at || audit.created_at).toLocaleDateString() : "Never";
  const status = audit ? (audit.status === "complete" ? "Completed" : audit.status === "access_restricted" ? "Access restricted" : audit.status) : "Not started";

  return (
    <div>
      {hint && (
        <div className="rounded-2xl p-4 mb-6 border border-[#34E3A6]/30 bg-[#34E3A6]/[0.06] flex items-start gap-3" data-testid="welcome-hint">
          <Sparkles className="h-5 w-5 text-[#34E3A6] shrink-0 mt-0.5" />
          <div className="flex-1">
            <p className="font-semibold">Your website analysis starts here.</p>
            <p className="osq-muted text-sm mt-1">Run a Website Audit, then head to What Needs Your Attention, SEO Strategy, Content Strategy and Progress as your data builds up.</p>
          </div>
          <button onClick={dismiss} className="osq-muted hover:text-white" aria-label="Dismiss"><X className="h-4 w-4" /></button>
        </div>
      )}

      {/* Header */}
      <div className="osq-card rounded-2xl p-6 mb-6 flex flex-col md:flex-row md:items-center gap-4">
        <span className="flex h-12 w-12 items-center justify-center rounded-xl bg-[#34E3A6]/12 text-[#34E3A6]"><Globe className="h-6 w-6" /></span>
        <div className="min-w-0 flex-1">
          <p className="font-display font-bold text-lg truncate">{site.business_name}</p>
          <p className="osq-muted text-sm truncate">{site.url}</p>
        </div>
        <div className="flex items-center gap-6 text-sm">
          <div><p className="osq-muted text-xs">Last Audit</p><p className="font-medium">{lastAudit}</p></div>
          <div><p className="osq-muted text-xs">Status</p><p className="font-medium">{status}</p></div>
          <button className="btn-primary text-sm" onClick={() => navigate("/app/audit?autostart=1")} data-testid="dashboard-run-audit">
            <PlayCircle className="h-4 w-4" /> Run Website Audit
          </button>
        </div>
      </div>

      {/* Search Presence Score (empty until Phase 3) */}
      <div className="osq-card rounded-2xl p-8 mb-6 flex flex-col md:flex-row items-center gap-8">
        <div className="relative h-36 w-36 shrink-0">
          <svg viewBox="0 0 120 120" className="h-full w-full -rotate-90">
            <circle cx="60" cy="60" r="52" fill="none" stroke="var(--osq-border)" strokeWidth="10" />
            <circle cx="60" cy="60" r="52" fill="none" stroke="#34E3A6" strokeWidth="10" strokeDasharray="12 340" strokeLinecap="round" opacity="0.4" />
          </svg>
          <div className="absolute inset-0 flex flex-col items-center justify-center">
            {scores ? (<><span className="text-3xl font-display font-bold gradient-text">{scores.search_presence_score}</span><span className="text-[10px] osq-muted">/ 100</span></>) : <Gauge className="h-8 w-8 osq-muted" />}
          </div>
        </div>
        <div>
          <h2 className="text-xl font-display font-bold flex items-center">Search Presence Score <Tip text="OmniSearchIQ's proprietary 0-100 measure combining SEO, technical, content, AEO, GEO and topical-authority readiness." /></h2>
          {scores ? (
            <p className="osq-muted mt-2 max-w-md">Status: <span className="text-[#34E3A6] font-semibold">{scores.search_presence_score >= 85 ? "Excellent" : scores.search_presence_score >= 70 ? "Strong" : scores.search_presence_score >= 50 ? "Needs Improvement" : "Weak"}</span> — a proprietary assessment across SEO, technical health, content, AEO, GEO and related signals.</p>
          ) : (
            <p className="osq-muted mt-2 max-w-md">Complete an analysis to unlock your Search Presence Score. It will summarise how ready your website is for traditional search, answer engines and AI-driven discovery.</p>
          )}
        </div>
      </div>

      {/* Health categories */}
      <h2 className="text-lg font-display font-bold mb-3">Health Categories</h2>
      <div className="grid grid-cols-2 md:grid-cols-3 gap-4 mb-8">
        {HEALTH.map((h) => {
          const KEYMAP = { "SEO Health": "on_page", "Technical Health": "technical", "Content Health": "content", "AEO Readiness": "aeo", "GEO & AI Readiness": "geo", "Topical Authority": "topical_authority" };
          const val = scores && scores.category_scores ? scores.category_scores[KEYMAP[h.label]] : null;
          return (
          <div key={h.label} className="osq-card rounded-2xl p-5">
            <p className="font-semibold flex items-center">{h.label}<Tip text={h.tip} /></p>
            {val != null ? (
              <p className="mt-2 text-2xl font-display font-bold gradient-text">{val}<span className="text-xs osq-muted font-normal"> / 100</span></p>
            ) : (
              <p className="osq-muted text-xs mt-2">Analyzed after your audit</p>
            )}
          </div>
        );})}
      </div>

      <div className="grid lg:grid-cols-2 gap-6 mb-8">
        <div className="osq-card rounded-2xl p-6">
          <h2 className="text-lg font-display font-bold flex items-center gap-2"><AlertTriangle className="h-5 w-5 text-amber-400" /> What Needs Your Attention</h2>
          {attn ? (
            <div className="grid grid-cols-2 gap-3 mt-4">
              {[["Critical", attn.critical, "critical"], ["High Priority", attn.high, "high"], ["Quick Wins", attn.quick, "quick"], ["Opportunities", attn.opportunities, "opportunity"]].map(([label, n]) => (
                <button key={label} onClick={() => navigate("/app/audit")} className="rounded-xl border border-white/10 p-3 text-left hover:border-[#34E3A6]/40 transition-colors">
                  <p className="text-2xl font-display font-bold">{n}</p>
                  <p className="osq-muted text-xs">{label}</p>
                </button>
              ))}
            </div>
          ) : (
            <p className="osq-muted text-sm mt-3">Critical issues, high-priority fixes, quick wins and content opportunities will appear here after your first audit is analyzed.</p>
          )}
        </div>
        <div className="osq-card rounded-2xl p-6">
          <h2 className="text-lg font-display font-bold flex items-center gap-2"><Target className="h-5 w-5 text-[#34E3A6]" /> Today's Priorities</h2>
          {priorities && priorities.length ? (
            <div className="mt-4 space-y-2">
              {priorities.map((p, i) => (
                <button key={i} onClick={() => navigate("/app/seo-strategy")} className="w-full text-left rounded-xl border border-white/10 p-3 hover:border-[#34E3A6]/40 transition-colors">
                  <div className="flex items-start justify-between gap-2">
                    <p className="font-medium text-sm">{p.issue}</p>
                    <span className="text-[10px] px-2 py-0.5 rounded-full bg-[#34E3A6]/12 text-[#34E3A6] shrink-0">{p.priority}</span>
                  </div>
                  <p className="osq-muted text-xs mt-1 truncate">{p.affected_url}</p>
                </button>
              ))}
            </div>
          ) : (
            <p className="osq-muted text-sm mt-3">Your 3-5 highest-impact actions, drawn from real audit findings, will be listed here once analysis is available.</p>
          )}
        </div>
      </div>

      {/* Quick actions */}
      <h2 className="text-lg font-display font-bold mb-3">Quick Actions</h2>
      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {QUICK.map(({ label, icon: I, to }) => (
          <button key={label} onClick={() => navigate(to)} className="osq-card rounded-2xl p-5 text-left hover:border-[#34E3A6]/40 transition-colors flex items-center gap-3">
            <I className="h-5 w-5 text-[#34E3A6]" /><span className="font-medium flex-1">{label}</span><ArrowRight className="h-4 w-4 osq-muted" />
          </button>
        ))}
      </div>
    </div>
  );
};

export default Dashboard;
