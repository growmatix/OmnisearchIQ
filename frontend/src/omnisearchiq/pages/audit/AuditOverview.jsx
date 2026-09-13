import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { AlertTriangle, Target, TrendingUp, TrendingDown, ArrowRight, Sparkles } from "lucide-react";
import { api } from "../../lib/api";
import {
  CATEGORY_META, CATEGORY_ORDER, ScoreDonut, ScoreBar, band,
  AnalysisPrompt, OsqLoader, PriorityBadge,
} from "../../components/audit-ui";
import { Tip } from "../../components/ui";

const AuditOverview = ({ audit, onTab }) => {
  const navigate = useNavigate();
  const [scores, setScores] = useState(audit?.analysis || null);
  const [focus, setFocus] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      if (!audit) { setLoading(false); return; }
      try {
        const sc = await api.getAuditScores(audit.id);
        if (sc && sc.search_presence_score != null) setScores(sc);
        const f = await api.todaysFocus(audit.id);
        setFocus(f?.todays_focus || []);
      } catch (e) { /* analysis pending */ } finally { setLoading(false); }
    })();
  }, [audit]);

  if (loading) return <OsqLoader />;
  if (!audit || !scores || scores.search_presence_score == null) {
    return <AnalysisPrompt />;
  }

  const sp = scores.search_presence_score;
  const b = band(sp);
  const cats = scores.category_scores || {};
  const counts = scores.issue_counts || {};
  const sorted = Object.entries(cats).sort((a, b) => a[1] - b[1]);
  const weak = sorted.filter(([, v]) => v < 70).slice(0, 3);
  const strong = sorted.filter(([, v]) => v >= 75).slice(-3).reverse();

  const attn = [
    ["Critical", counts.critical || 0, "text-rose-400"],
    ["High Priority", counts.high || 0, "text-orange-400"],
    ["Medium", counts.medium || 0, "text-amber-400"],
    ["Opportunities", counts.opportunity || 0, "text-[#8B7DFF]"],
  ];

  return (
    <div className="space-y-6" data-testid="audit-overview">
      {/* Search Presence hero */}
      <div className="osq-card rounded-2xl p-8 flex flex-col md:flex-row items-center gap-8">
        <ScoreDonut value={sp} />
        <div className="flex-1">
          <h2 className="text-xl font-display font-bold flex items-center">
            Search Presence Score
            <Tip text="OmniSearchIQ's proprietary 0-100 measure combining SEO, technical, content, AEO, GEO and topical-authority readiness." />
          </h2>
          <p className="osq-muted mt-2 max-w-lg">
            Status: <span className="font-semibold" style={{ color: b.color }}>{b.label}</span> — a deterministic
            assessment across {Object.keys(cats).length} categories, derived entirely from your real crawl.
          </p>
          <div className="flex flex-wrap gap-2 mt-4 text-xs">
            <span className="px-3 py-1 rounded-full bg-white/5 border border-white/10">Analyzed pages: <b>{scores.eligible_pages ?? "—"}</b></span>
            <span className="px-3 py-1 rounded-full bg-white/5 border border-white/10">Active findings: <b>{counts.total ?? 0}</b></span>
          </div>
        </div>
      </div>

      {/* Why this score */}
      <div className="grid lg:grid-cols-2 gap-6">
        <div className="osq-card rounded-2xl p-6" data-testid="why-this-score">
          <h3 className="font-display font-bold flex items-center gap-2 mb-4"><Sparkles className="h-5 w-5 text-[#34E3A6]" /> Why this score</h3>
          <div className="space-y-4">
            <div>
              <p className="text-xs osq-muted flex items-center gap-1 mb-2"><TrendingDown className="h-3.5 w-3.5 text-rose-400" /> Holding you back</p>
              {weak.length ? weak.map(([k, v]) => (
                <div key={k} className="flex items-center justify-between text-sm py-1">
                  <span>{CATEGORY_META[k]?.label || k}</span>
                  <span className="font-semibold" style={{ color: band(v).color }}>{v}</span>
                </div>
              )) : <p className="osq-muted text-sm">No categories are dragging your score down.</p>}
            </div>
            <div>
              <p className="text-xs osq-muted flex items-center gap-1 mb-2"><TrendingUp className="h-3.5 w-3.5 text-[#34E3A6]" /> Working well</p>
              {strong.length ? strong.map(([k, v]) => (
                <div key={k} className="flex items-center justify-between text-sm py-1">
                  <span>{CATEGORY_META[k]?.label || k}</span>
                  <span className="font-semibold" style={{ color: band(v).color }}>{v}</span>
                </div>
              )) : <p className="osq-muted text-sm">Fix a few findings to build standout strengths.</p>}
            </div>
          </div>
        </div>

        {/* What needs your attention */}
        <div className="osq-card rounded-2xl p-6" data-testid="needs-attention">
          <h3 className="font-display font-bold flex items-center gap-2 mb-4"><AlertTriangle className="h-5 w-5 text-amber-400" /> What Needs Your Attention</h3>
          <div className="grid grid-cols-2 gap-3">
            {attn.map(([label, n, cls]) => (
              <button key={label} onClick={() => onTab && onTab("Issues")} className="rounded-xl border border-white/10 p-4 text-left hover:border-[#34E3A6]/40 transition-colors">
                <p className={`text-2xl font-display font-bold ${cls}`}>{n}</p>
                <p className="osq-muted text-xs mt-1">{label}</p>
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Category scores */}
      <div>
        <h3 className="text-lg font-display font-bold mb-3">Health Categories</h3>
        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3">
          {CATEGORY_ORDER.filter((k) => cats[k] != null).map((k) => (
            <ScoreBar key={k} label={CATEGORY_META[k]?.label || k} value={cats[k]} tip={CATEGORY_META[k]?.tip} />
          ))}
        </div>
      </div>

      {/* Fix these first */}
      <div className="osq-card rounded-2xl p-6" data-testid="fix-these-first">
        <div className="flex items-center justify-between mb-4">
          <h3 className="font-display font-bold flex items-center gap-2"><Target className="h-5 w-5 text-[#34E3A6]" /> Fix These First</h3>
          <button onClick={() => navigate("/app/seo-strategy")} className="text-sm text-[#34E3A6] hover:underline flex items-center gap-1">Full strategy <ArrowRight className="h-3.5 w-3.5" /></button>
        </div>
        {focus && focus.length ? (
          <div className="space-y-3">
            {focus.map((f, i) => (
              <div key={i} className="rounded-xl border border-white/10 p-4">
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <p className="font-medium">{f.issue}</p>
                    <a href={f.affected_url} target="_blank" rel="noreferrer" className="text-xs text-[#22D3EE] hover:underline break-all">{f.affected_url}</a>
                  </div>
                  <PriorityBadge priority={f.priority} />
                </div>
                <p className="text-sm osq-muted mt-2">{f.suggested_fix}</p>
                <div className="flex gap-3 mt-2 text-xs osq-muted">
                  <span>Impact: <b className="text-white">{f.impact}</b></span>
                  <span>Effort: <b className="text-white">{f.effort}</b></span>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <p className="osq-muted text-sm">No high-priority actions right now — nice work. Check the Issues tab for the full list.</p>
        )}
      </div>
    </div>
  );
};

export default AuditOverview;
