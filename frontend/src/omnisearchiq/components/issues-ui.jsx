import React, { useState } from "react";
import { ChevronRight, Copy, Check, EyeOff, ExternalLink, ShieldCheck, ListChecks, Info } from "lucide-react";
import { toast } from "sonner";
import { SeverityBadge, StatusBadge, ScoreDonut, band, OsqLoader, Drawer } from "./audit-ui";
import { useIssueGroup, useInvalidateAudit } from "../lib/osqQueries";
import { api } from "../lib/api";

const REC_CLS = {
  "Direct Fix": "bg-[#34E3A6]/12 text-[#34E3A6]",
  "Review Required": "bg-amber-500/12 text-amber-400",
  "Strategic Improvement": "bg-[#8B7DFF]/15 text-[#8B7DFF]",
};
const DIFF_CLS = { Easy: "text-[#34E3A6]", Moderate: "text-amber-400", Advanced: "text-rose-400" };

export const RecBadge = ({ type }) => (
  <span className={`text-[11px] px-2 py-0.5 rounded-full ${REC_CLS[type] || "bg-slate-500/15 osq-muted"}`}>{type}</span>
);
export const DifficultyBadge = ({ difficulty }) => (
  <span className={`text-xs font-medium ${DIFF_CLS[difficulty] || "osq-muted"}`}>{difficulty}</span>
);
export const ImpactBadge = ({ impact }) => {
  const c = impact === "High" ? "text-rose-400" : impact === "Medium" ? "text-amber-400" : "osq-muted";
  return <span className={`text-xs font-medium ${c}`}>{impact}</span>;
};

// ---- Grouped issue table ----
export const IssueGroupTable = ({ groups, onOpen, showTab = true }) => {
  if (!groups?.length) {
    return <p className="osq-muted text-sm py-10 text-center">No issues found here. Nice work.</p>;
  }
  return (
    <div className="osq-card rounded-2xl overflow-hidden" data-testid="issue-group-table">
      <div className="hidden md:grid grid-cols-[2.4fr_1fr_0.7fr_0.7fr_0.8fr_0.7fr_0.9fr] gap-3 px-4 py-3 text-[11px] uppercase tracking-wide osq-muted border-b border-white/8">
        <span>Issue</span><span>{showTab ? "Category" : "Subcategory"}</span><span>Pages</span>
        <span>Findings</span><span>Severity</span><span>Difficulty</span><span>Status</span>
      </div>
      {groups.map((g) => (
        <button key={g.id} onClick={() => onOpen(g.id)} data-testid="issue-group-row"
          className="w-full text-left grid grid-cols-2 md:grid-cols-[2.4fr_1fr_0.7fr_0.7fr_0.8fr_0.7fr_0.9fr] gap-2 md:gap-3 px-4 py-3 border-b border-white/6 hover:bg-white/[0.03] transition-colors items-center">
          <div className="col-span-2 md:col-span-1 min-w-0">
            <p className="font-medium text-sm truncate flex items-center gap-2">{g.name}<ChevronRight className="h-3.5 w-3.5 osq-muted shrink-0" /></p>
            <p className="osq-muted text-xs mt-0.5"><RecBadge type={g.recommendation_type} /></p>
          </div>
          <span className="text-xs osq-muted truncate">{showTab ? g.tab : (g.subcategory || g.tab)}</span>
          <span className="text-sm font-medium">{g.affected_page_count}</span>
          <span className="text-sm osq-muted">{g.occurrence_count}</span>
          <span><SeverityBadge severity={g.severity} /></span>
          <span><DifficultyBadge difficulty={g.difficulty} /></span>
          <span><StatusBadge status={g.status} /></span>
        </button>
      ))}
    </div>
  );
};

// ---- Adaptive affected-pages table by rule family ----
const REVIEW_C = {
  "Safe to Implement": "bg-[#34E3A6]/12 text-[#34E3A6]",
  "Review Recommended": "bg-amber-500/12 text-amber-400",
  "Business Input Required": "bg-orange-500/12 text-orange-400",
  "Developer Review": "bg-sky-500/12 text-sky-400",
  "Subject Matter Expert Review": "bg-[#8B7DFF]/15 text-[#8B7DFF]",
};

const ContextualRecs = ({ group }) => {
  const recs = (group.occurrences || [])
    .filter((o) => o.evidence && o.evidence.recommendation)
    .map((o) => ({ url: o.url, ...o.evidence.recommendation }))
    .slice(0, 4);
  if (!recs.length) return null;
  return (
    <Section icon={ListChecks} title="Contextual fixes (from your page evidence)">
      <div className="space-y-3" data-testid="contextual-recs">
        {recs.map((r, i) => (
          <div key={i} className="rounded-xl border border-white/10 p-4">
            <div className="flex items-center justify-between gap-2 flex-wrap">
              <span className="text-xs osq-muted truncate max-w-[70%]">{r.url}</span>
              <div className="flex items-center gap-1.5">
                <span className="text-[10px] px-2 py-0.5 rounded-full bg-white/8">{r.confidence} confidence</span>
                {r.review_state && <span className={`text-[10px] px-2 py-0.5 rounded-full ${REVIEW_C[r.review_state] || "bg-white/8"}`}>{r.review_state}</span>}
              </div>
            </div>
            {r.current_text ? (
              <p className="mt-2 text-xs osq-muted italic border-l-2 border-white/15 pl-3 line-clamp-2">"{r.current_text}"</p>
            ) : null}
            <div className="mt-2 space-y-1.5 text-sm">
              <p><span className="text-rose-400 font-medium">Gap:</span> {r.detected_gap}</p>
              <p><span className="text-[#34E3A6] font-medium">Do this:</span> {r.recommended_change}</p>
              <p className="osq-muted text-xs"><span className="font-medium">Why:</span> {r.reason}</p>
            </div>
            {r.impact && r.impact.length ? (
              <div className="mt-2 flex flex-wrap gap-1.5">
                {r.impact.map((im) => (
                  <span key={im} className="text-[10px] px-2 py-0.5 rounded-full bg-[#34E3A6]/10 text-[#34E3A6]">Improves {im}</span>
                ))}
              </div>
            ) : null}
          </div>
        ))}
      </div>
    </Section>
  );
};

const AffectedPages = ({ group }) => {
  const rid = group.rule_id;
  const occ = group.occurrences || [];
  if (group.clusters?.length && group.rule_id === "TECH-002") {
    return (
      <table className="w-full text-xs mt-3">
        <thead><tr className="osq-muted text-left"><th className="py-1 pr-3">Broken Destination</th><th className="pr-3">Status</th><th>Source Pages</th></tr></thead>
        <tbody>
          {group.clusters.map((c, i) => (
            <tr key={i} className="border-t border-white/6 align-top">
              <td className="py-1.5 pr-3 break-all">{c.destination}</td>
              <td className="pr-3 text-rose-400">{c.http_status || "—"}</td>
              <td className="break-all">{c.sources.map((s) => s.source).slice(0, 5).join(", ")}{c.source_count > 5 ? ` +${c.source_count - 5}` : ""}</td>
            </tr>
          ))}
        </tbody>
      </table>
    );
  }
  if (group.clusters?.length) { // duplicate value clusters
    return (
      <div className="mt-3 space-y-3">
        {group.clusters.map((c, i) => (
          <div key={i} className="rounded-lg border border-white/8 p-3">
            <p className="text-xs osq-muted">Shared value</p>
            <p className="text-sm font-medium break-words">“{c.value}”</p>
            <p className="text-xs osq-muted mt-2">{c.affected_page_count} affected pages</p>
            <ul className="mt-1 space-y-0.5">
              {c.affected_pages.map((u) => <li key={u} className="text-xs break-all">{u}</li>)}
            </ul>
          </div>
        ))}
      </div>
    );
  }
  const evLabel = (e) => {
    if (!e) return "";
    return Object.entries(e).filter(([k]) => !["count"].includes(k))
      .map(([k, v]) => `${k.replace(/_/g, " ")}: ${Array.isArray(v) ? v.join(", ") : typeof v === "object" ? JSON.stringify(v) : v}`).slice(0, 2).join("  ·  ");
  };
  return (
    <table className="w-full text-xs mt-3">
      <thead><tr className="osq-muted text-left"><th className="py-1 pr-3">Page</th><th className="pr-3">Detail</th><th>Status</th></tr></thead>
      <tbody>
        {occ.slice(0, 100).map((o, i) => (
          <tr key={i} className="border-t border-white/6 align-top">
            <td className="py-1.5 pr-3 break-all"><a href={o.url} target="_blank" rel="noreferrer" className="hover:text-[#34E3A6] inline-flex items-center gap-1">{o.url}<ExternalLink className="h-3 w-3 shrink-0" /></a></td>
            <td className="pr-3 osq-muted break-words">{evLabel(o.evidence)}</td>
            <td><StatusBadge status={o.status} /></td>
          </tr>
        ))}
      </tbody>
    </table>
  );
};

// ---- Rich Issue Group detail drawer ----
export const IssueGroupDetail = ({ groupId, auditId, onClose }) => {
  const { data: g, isLoading } = useIssueGroup(groupId);
  const invalidate = useInvalidateAudit();
  const [tech, setTech] = useState(false);
  const [why, setWhy] = useState(false);
  const [copied, setCopied] = useState(false);
  const [ignoring, setIgnoring] = useState(false);

  const copyFix = () => {
    const lines = [
      `Issue: ${g.name}`,
      `What was found: ${g.what_we_found}`,
      `Why it matters: ${g.why_it_matters}`,
      "Fix steps:",
      ...(g.fix_steps || []).map((s, i) => `  ${i + 1}. ${s}`),
      `Verification: ${g.verification}`,
    ];
    navigator.clipboard.writeText(lines.join("\n"));
    setCopied(true); setTimeout(() => setCopied(false), 1800);
    toast.success("Fix instructions copied");
  };

  const ignoreAll = async () => {
    setIgnoring(true);
    try {
      await api.ignoreIssueGroup(groupId);
      toast.success("Issue ignored");
      invalidate(auditId);
      onClose();
    } catch (e) { toast.error("Could not ignore this issue"); }
    finally { setIgnoring(false); }
  };

  return (
    <Drawer open={!!groupId} onClose={onClose} title={g?.name || "Issue"}>
      {isLoading || !g ? <OsqLoader /> : (
        <div className="space-y-5" data-testid="issue-group-detail">
          <div className="flex flex-wrap items-center gap-2">
            <SeverityBadge severity={g.severity} /><RecBadge type={g.recommendation_type} />
            <span className="text-xs osq-muted">Difficulty: <DifficultyBadge difficulty={g.difficulty} /></span>
            <span className="text-xs osq-muted">· Impact: <ImpactBadge impact={g.impact} /></span>
          </div>
          <div className="grid grid-cols-3 gap-2 text-center">
            <div className="rounded-lg border border-white/8 p-3"><p className="text-xl font-display font-bold">{g.affected_page_count}</p><p className="text-[11px] osq-muted">Affected pages</p></div>
            <div className="rounded-lg border border-white/8 p-3"><p className="text-xl font-display font-bold">{g.occurrence_count}</p><p className="text-[11px] osq-muted">Findings</p></div>
            <div className="rounded-lg border border-white/8 p-3"><p className="text-sm font-medium mt-1">{g.who_fixes}</p><p className="text-[11px] osq-muted">Usually fixed by</p></div>
          </div>
          {g.improved_count > 0 && (
            <div className="rounded-lg border border-cyan-500/25 bg-cyan-500/8 p-3 text-sm text-cyan-200" data-testid="improved-note">
              {g.improved_count} page(s) <strong>improved</strong> since your last audit but still fall below the quality threshold — keep going.
            </div>
          )}

          <div className="rounded-lg border border-white/8 p-3">
            <button onClick={() => setWhy(!why)} className="text-sm font-medium flex items-center gap-1.5 w-full" data-testid="why-toggle">
              <Info className="h-4 w-4 text-[#34E3A6]" /> Why am I seeing this?
              <ChevronRight className={`h-3.5 w-3.5 ml-auto transition-transform ${why ? "rotate-90" : ""}`} />
            </button>
            {why && (
              <div className="mt-2 text-xs osq-muted space-y-1 leading-relaxed">
                <p>{g.what_we_found}</p>
                <p>Detected by rule <span className="text-white">{g.rule_id}</span> ({g.subcategory || g.category}), surfaced under the <span className="text-white">{g.tab}</span> tab.</p>
                <p>This is a {g.recommendation_type === "Direct Fix" ? "clear, directly fixable" : g.recommendation_type === "Review Required" ? "judgement-based (review the evidence below)" : "strategic"} finding. Open the affected pages below to see the exact evidence.</p>
              </div>
            )}
          </div>

          <Section icon={ListChecks} title="What does this mean?"><p className="text-sm osq-muted leading-relaxed">{g.what_it_means}</p></Section>
          <Section title="What we found"><p className="text-sm osq-muted leading-relaxed">{g.what_we_found}</p></Section>
          <Section title="Why this matters"><p className="text-sm osq-muted leading-relaxed">{g.why_it_matters}</p></Section>

          <Section title="How to fix it">
            <ol className="mt-1 space-y-2">
              {(g.fix_steps || []).map((s, i) => (
                <li key={i} className="flex gap-3 text-sm">
                  <span className="shrink-0 h-5 w-5 rounded-full bg-[#34E3A6]/15 text-[#34E3A6] text-xs flex items-center justify-center font-bold">{i + 1}</span>
                  <span className="leading-relaxed">{s}</span>
                </li>
              ))}
            </ol>
          </Section>

          <ContextualRecs group={g} />

          <Section title={`Affected pages (${g.affected_page_count})`}><AffectedPages group={g} /></Section>

          <Section icon={ShieldCheck} title="How OmniSearchIQ will verify this">
            <p className="text-sm osq-muted leading-relaxed">{g.verification || "The rule is re-checked on your next audit; the issue clears automatically once resolved."}</p>
          </Section>

          <div>
            <button onClick={() => setTech(!tech)} className="text-xs osq-muted hover:text-white flex items-center gap-1" data-testid="toggle-technical-details">
              <ChevronRight className={`h-3.5 w-3.5 transition-transform ${tech ? "rotate-90" : ""}`} /> Technical details
            </button>
            {tech && (
              <div className="mt-2 rounded-lg border border-white/8 p-3 text-xs space-y-1">
                <div className="flex gap-2"><span className="osq-muted">Rule ID:</span><span>{g.rule_id}</span></div>
                <div className="flex gap-2"><span className="osq-muted">Rule version:</span><span>{g.rule_version}</span></div>
                <div className="flex gap-2"><span className="osq-muted">Category:</span><span>{g.category}</span></div>
                <div className="flex gap-2"><span className="osq-muted">Scope:</span><span>{g.scope}</span></div>
              </div>
            )}
          </div>

          <div className="flex gap-2 pt-2 border-t border-white/8">
            <button onClick={copyFix} className="btn-secondary flex-1 justify-center text-sm" data-testid="copy-fix-button">
              {copied ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />} Copy fix instructions
            </button>
            {g.status !== "ignored" && (
              <button onClick={ignoreAll} disabled={ignoring} className="btn-ghost justify-center text-sm px-4" data-testid="ignore-group-button">
                <EyeOff className="h-4 w-4" /> {ignoring ? "…" : "Ignore"}
              </button>
            )}
          </div>
        </div>
      )}
    </Drawer>
  );
};

const Section = ({ title, icon: Icon, children }) => (
  <div>
    <p className="text-sm font-display font-bold flex items-center gap-2 mb-1.5">{Icon && <Icon className="h-4 w-4 text-[#34E3A6]" />}{title}</p>
    {children}
  </div>
);

// ---- Category scorecard header (reconciling "why this score") ----
export const CategoryScorecard = ({ card }) => {
  if (!card) return null;
  const b = band(card.score ?? 0);
  const na = card.score == null;
  return (
    <div className="osq-card rounded-2xl p-6 flex flex-col md:flex-row gap-6 items-center md:items-start" data-testid="category-scorecard">
      <ScoreDonut value={card.score} status={card.status} size={128} />
      <div className="flex-1 min-w-0 w-full">
        <div className="flex items-center gap-2 flex-wrap">
          <h2 className="text-lg font-display font-bold">{card.label}</h2>
          {!na && <span className="text-sm font-medium" style={{ color: b.color }}>{b.label}</span>}
          {card.cap_applied && <span className="text-[11px] px-2 py-0.5 rounded-full bg-rose-500/12 text-rose-400">Capped at {card.cap_applied} — live {card.has_critical ? "critical" : "high"} issue</span>}
        </div>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-4 text-center">
          <Stat label="Checks passed" value={`${card.passed_rules}/${card.eligible_rules}`} />
          <Stat label="Issue types" value={card.failed_rules} />
          <Stat label="Pages analysed" value={card.analyzed_pages} />
          <Stat label="Status" value={card.status === "complete" ? "Complete" : card.status === "insufficient_data" ? "Limited data" : "Not analysed"} />
        </div>
        {!na && card.breakdown?.length > 0 && (
          <div className="mt-4">
            <p className="text-xs osq-muted mb-2">Why this score — starting at 100, minus:</p>
            <div className="space-y-1">
              {card.breakdown.map((b2, i) => (
                <div key={i} className="flex items-center justify-between text-xs">
                  <span className="truncate pr-3">{b2.name} <span className="osq-muted">({b2.affected_pages} pages)</span></span>
                  <span className="text-rose-400 shrink-0">−{b2.points}</span>
                </div>
              ))}
              <div className="flex items-center justify-between text-xs font-bold pt-1 border-t border-white/8">
                <span>Final</span><span style={{ color: b.color }}>{card.score}</span>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

const Stat = ({ label, value }) => (
  <div className="rounded-lg border border-white/8 p-2.5">
    <p className="text-lg font-display font-bold">{value}</p>
    <p className="text-[11px] osq-muted">{label}</p>
  </div>
);
