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
import { ScoreDonut, band } from "../components/audit-ui";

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
            const isum = await api.issuesSummary(a.id);
            setAttn(isum?.by_severity || null);
            setPriorities(isum?.top_issues || []);
          } catch (e) { /* analysis may be pending */ }
        }
        // Canonical Search Presence score (single source of truth). Falls back to legacy summary.
        try {
          const cs = await api.v2WebsiteScore(ws[0].id);
          if (cs && cs.available && cs.search_presence_score != null) {
            const byCat = {};
            (cs.categories || []).forEach((c) => { byCat[c.category] = c.score; });
            const card = (name) => ({ score: byCat[name] ?? null });
            const working = [];
            [...(cs.categories || [])].sort((a, b) => (b.score || 0) - (a.score || 0)).forEach((c) => {
              (c.strengths || []).forEach((s) => { if (working.length < 4 && !working.includes(s)) working.push(s); });
            });
            setScores({
              search_presence_score: cs.search_presence_score,
              analysis_coverage: Math.round((cs.check_coverage || 0) * 100),
              confidence: cs.analysis_confidence,
              eligible_pages: cs.meaningful_pages ?? cs.total_pages,
              scoring_version: cs.scoring_version, working,
              category_scorecards: {
                on_page: card("On-Page SEO"), technical: card("Technical SEO"),
                content: card("Content"), aeo: card("AEO"), geo: card("GEO"),
                topical_authority: card("Topical Authority"),
              },
            });
          } else if (audits && audits.length) {
            const sc = await api.scoreSummary(audits[0].id);
            if (sc && sc.search_presence_score != null) setScores(sc);
          }
        } catch (e) { /* score pending */ }
      } catch (e) { /* ignore */ } finally { setLoading(false); }
    })();
  }, [navigate]);

  const dismiss = () => { localStorage.setItem("osq_dismiss_welcome", "1"); setHint(false); };

  if (loading) return <div className="flex items-center justify-center py-20"><div className="h-6 w-6 rounded-full border-2 border-[#00D5F4] border-t-transparent animate-spin" /></div>;
  if (!site) return null;

  const lastAudit = audit ? new Date(audit.finished_at || audit.created_at).toLocaleDateString() : "Never";
  const status = audit ? (audit.status === "complete" ? "Completed" : audit.status === "access_restricted" ? "Access restricted" : audit.status) : "Not started";

  return (
    <div>
      {hint && (
        <div className="rounded-2xl p-4 mb-6 border border-[#00D5F4]/30 bg-[#00D5F4]/[0.06] flex items-start gap-3" data-testid="welcome-hint">
          <Sparkles className="h-5 w-5 text-[#00D5F4] shrink-0 mt-0.5" />
          <div className="flex-1">
            <p className="font-semibold">Your website analysis starts here.</p>
            <p className="osq-muted text-sm mt-1">Run a Website Audit, then head to What Needs Your Attention, SEO Strategy, Content Strategy and Progress as your data builds up.</p>
          </div>
          <button onClick={dismiss} className="osq-muted hover:text-white" aria-label="Dismiss"><X className="h-4 w-4" /></button>
        </div>
      )}

      {/* Header */}
      <div className="osq-card rounded-2xl p-6 mb-6 flex flex-col md:flex-row md:items-center gap-4">
        <span className="flex h-12 w-12 items-center justify-center rounded-xl bg-[#00D5F4]/12 text-[#00D5F4]"><Globe className="h-6 w-6" /></span>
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

      {/* Search Presence Score */}
      <div className="osq-card rounded-2xl p-8 mb-6 flex flex-col md:flex-row items-center gap-8">
        <ScoreDonut value={scores ? scores.search_presence_score : null} size={144} />
        <div>
          <h2 className="text-xl font-display font-bold flex items-center">Search Presence Score <Tip text="OmniSearchIQ's deterministic 0-100 measure combining SEO, technical, content, AEO, GEO and topical-authority readiness." /></h2>
          {scores ? (
            <>
              <p className="osq-muted mt-2 max-w-md">Status: <span className="font-semibold" style={{ color: band(scores.search_presence_score).color }}>{band(scores.search_presence_score).label}</span> — assessed across 12 categories from your real crawl.</p>
              <div className="flex flex-wrap gap-2 mt-3 text-xs">
                <span className="px-2.5 py-1 rounded-full bg-white/6"><span className="osq-muted">Coverage:</span> {scores.analysis_coverage}%</span>
                <span className="px-2.5 py-1 rounded-full bg-white/6"><span className="osq-muted">Confidence:</span> {scores.confidence}</span>
                <span className="px-2.5 py-1 rounded-full bg-white/6"><span className="osq-muted">Pages:</span> {scores.eligible_pages}</span>
              </div>
            </>
          ) : (
            <p className="osq-muted mt-2 max-w-md">Complete an analysis to unlock your Search Presence Score. It summarises how ready your website is for traditional search, answer engines and AI-driven discovery.</p>
          )}
        </div>
      </div>

      {/* Health categories — clickable */}
      <h2 className="text-lg font-display font-bold mb-3">Health Categories</h2>
      <div className="grid grid-cols-2 md:grid-cols-3 gap-4 mb-8">
        {HEALTH.map((h) => {
          const MAP = {
            "SEO Health": { cat: "on_page", tab: "SEO" },
            "Technical Health": { cat: "technical", tab: "Technical SEO" },
            "Content Health": { cat: "content", tab: "Content" },
            "AEO Readiness": { cat: "aeo", tab: "AEO" },
            "GEO & AI Readiness": { cat: "geo", tab: "GEO & AI" },
            "Topical Authority": { cat: "topical_authority", tab: "Content" },
          };
          const conf = MAP[h.label];
          const card = scores?.category_scorecards ? scores.category_scorecards[conf.cat] : null;
          const val = card ? card.score : null;
          return (
            <button key={h.label} onClick={() => navigate(`/app/audit?tab=${encodeURIComponent(conf.tab)}`)} data-testid={`dash-health-${conf.cat}`}
              className="osq-card rounded-2xl p-5 text-left hover:border-[#00D5F4]/40 border border-transparent transition-colors group">
              <p className="font-semibold flex items-center">{h.label}<Tip text={h.tip} /></p>
              {scores ? (
                <p className="mt-2 text-2xl font-display font-bold" style={{ color: val == null ? "#64748b" : band(val).color }}>{val == null ? "N/A" : val}<span className="text-xs osq-muted font-normal">{val == null ? "" : " / 100"}</span></p>
              ) : (
                <p className="osq-muted text-xs mt-2">Analyzed after your audit</p>
              )}
              {scores && <p className="text-[11px] osq-muted mt-1 group-hover:text-[#00D5F4]">View Analysis →</p>}
            </button>
          );
        })}
      </div>

      <div className="grid lg:grid-cols-2 gap-6 mb-8">
        <div className="osq-card rounded-2xl p-6">
          <h2 className="text-lg font-display font-bold flex items-center gap-2"><AlertTriangle className="h-5 w-5 text-amber-400" /> What Needs Your Attention</h2>
          {attn ? (
            <div className="grid grid-cols-2 gap-3 mt-4">
              {[["Critical", attn.critical], ["High Priority", attn.high], ["Medium", attn.medium], ["Opportunities", attn.opportunity]].map(([label, n]) => (
                <button key={label} onClick={() => navigate("/app/audit?tab=Issues")} className="rounded-xl border border-white/10 p-3 text-left hover:border-[#00D5F4]/40 transition-colors">
                  <p className="text-2xl font-display font-bold">{n || 0}</p>
                  <p className="osq-muted text-xs">{label} <span className="opacity-60">issue types</span></p>
                </button>
              ))}
            </div>
          ) : (
            <p className="osq-muted text-sm mt-3">Critical issues, high-priority fixes and opportunities will appear here after your first audit is analyzed.</p>
          )}
        </div>
        <div className="osq-card rounded-2xl p-6">
          <h2 className="text-lg font-display font-bold flex items-center gap-2"><Target className="h-5 w-5 text-[#00D5F4]" /> Today's Priorities</h2>
          {priorities && priorities.length ? (
            <div className="mt-4 space-y-2">
              {priorities.slice(0, 5).map((p, i) => (
                <button key={i} onClick={() => navigate("/app/audit?tab=Issues")} className="w-full text-left rounded-xl border border-white/10 p-3 hover:border-[#00D5F4]/40 transition-colors">
                  <div className="flex items-start justify-between gap-2">
                    <p className="font-medium text-sm">{p.name}</p>
                    <span className="text-[10px] px-2 py-0.5 rounded-full bg-[#00D5F4]/12 text-[#00D5F4] shrink-0">{p.impact} impact</span>
                  </div>
                  <p className="osq-muted text-xs mt-1">{p.affected_page_count} affected page(s) · {p.difficulty} · {p.tab}</p>
                </button>
              ))}
            </div>
          ) : (
            <p className="osq-muted text-sm mt-3">Your highest-impact actions, drawn from real grouped findings, will be listed here once analysis is available.</p>
          )}
        </div>
      </div>

      {/* What's Working + Search Presence trend */}
      <div className="grid lg:grid-cols-2 gap-6 mb-8">
        <div className="osq-card rounded-2xl p-6" data-testid="dash-whats-working">
          <h2 className="text-lg font-display font-bold flex items-center gap-2"><Sparkles className="h-5 w-5 text-[#00D5F4]" /> What's Working</h2>
          {scores && (scores.working || []).length ? (
            <div className="mt-4 space-y-2">
              {scores.working.map((w, i) => (
                <div key={i} className="flex items-start gap-2 text-sm"><ShieldQuestion className="h-4 w-4 text-[#00D5F4] shrink-0 mt-0.5" /><span>{w}</span></div>
              ))}
            </div>
          ) : (
            <p className="osq-muted text-sm mt-3">Your website's strengths will appear here once analysis is available.</p>
          )}
        </div>
        <div className="osq-card rounded-2xl p-6" data-testid="dash-trend">
          <h2 className="text-lg font-display font-bold flex items-center gap-2"><TrendingUp className="h-5 w-5 text-[#8256F5]" /> Search Presence Trend</h2>
          <p className="osq-muted text-sm mt-3">Your Search Presence trend will appear after another comparable audit.</p>
          <button onClick={() => navigate("/app/progress")} className="mt-4 text-xs osq-muted hover:text-[#00D5F4] inline-flex items-center gap-1">View Progress <ArrowRight className="h-3 w-3" /></button>
        </div>
      </div>

      {/* Quick actions */}
      <h2 className="text-lg font-display font-bold mb-3">Quick Actions</h2>
      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {QUICK.map(({ label, icon: I, to }) => (
          <button key={label} onClick={() => navigate(to)} className="osq-card rounded-2xl p-5 text-left hover:border-[#00D5F4]/40 transition-colors flex items-center gap-3">
            <I className="h-5 w-5 text-[#00D5F4]" /><span className="font-medium flex-1">{label}</span><ArrowRight className="h-4 w-4 osq-muted" />
          </button>
        ))}
      </div>
    </div>
  );
};

export default Dashboard;
