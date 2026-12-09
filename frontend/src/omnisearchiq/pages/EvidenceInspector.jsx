import React, { useEffect, useState } from "react";
import { PlayCircle, RefreshCw, ChevronLeft, Beaker } from "lucide-react";
import { api } from "../lib/api";
import { useAuth } from "../context/AuthContext";

const Stat = ({ label, value }) => (
  <div className="osq-card rounded-xl p-3">
    <p className="text-xl font-display font-bold">{value ?? "—"}</p>
    <p className="osq-muted text-[11px]">{label}</p>
  </div>
);
const Row = ({ k, v }) => (
  <div className="flex gap-2 text-xs py-0.5"><span className="osq-muted min-w-[150px]">{k}</span><span className="break-all">{typeof v === "object" ? JSON.stringify(v) : String(v)}</span></div>
);

const EvidenceInspector = () => {
  const { user } = useAuth();
  const [site, setSite] = useState(null);
  const [audits, setAudits] = useState([]);
  const [auditId, setAuditId] = useState(null);
  const [details, setDetails] = useState(null);
  const [pages, setPages] = useState([]);
  const [pk, setPk] = useState(null);
  const [busy, setBusy] = useState(false);
  const [raw, setRaw] = useState(false);

  const loadAudits = async (s) => {
    const list = await api.listWebsiteAudits(s.id);
    const v2 = (list || []).filter((a) => String(a.audit_engine_version) === "2.0");
    setAudits(v2);
    if (v2[0]) selectAudit(v2[0].id);
  };
  useEffect(() => {
    (async () => {
      const ws = await api.listWebsites();
      const s = (ws || [])[0];
      setSite(s);
      if (s) loadAudits(s);
    })();
  }, []);

  const selectAudit = async (id) => {
    setAuditId(id); setPk(null);
    const [d, p] = await Promise.all([api.v2CrawlDetails(id), api.v2Pages(id)]);
    setDetails(d); setPages(p);
  };

  const startCrawl = async () => {
    setBusy(true);
    try {
      const job = await api.startV2Crawl(site.id, 110);
      let done = false;
      for (let i = 0; i < 30 && !done; i++) {
        await new Promise((r) => setTimeout(r, 4000));
        const a = await api.getV2Audit(job.audit_id).catch(() => null);
        if (a && ["READY_FOR_AI", "PARTIAL", "FAILED"].includes(a.status)) done = true;
      }
      await loadAudits(site);
    } finally { setBusy(false); }
  };

  const openPage = async (id) => { setPk(await api.v2PageKnowledge(id)); setRaw(false); };

  if (user?.role !== "admin")
    return <div className="osq-card rounded-xl p-8 text-center" data-testid="evidence-not-admin"><p className="osq-muted">The Evidence Inspector is an internal admin/debug tool.</p></div>;

  const m = details?.metrics || {};

  return (
    <div className="space-y-5" data-testid="evidence-inspector-page">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-2xl font-display font-bold flex items-center gap-2"><Beaker className="h-5 w-5 text-[#8256F5]" /> Evidence Inspector <span className="text-[10px] px-2 py-0.5 rounded-full bg-[#8256F5]/15 text-[#8256F5]">V2 · admin</span></h1>
          <p className="osq-muted text-sm">Raw crawl facts + PageKnowledge for internal validation. No AI, no scores.</p>
        </div>
        <button onClick={startCrawl} disabled={busy || !site} className="btn-primary text-sm shrink-0" data-testid="start-v2-crawl-button">
          {busy ? <RefreshCw className="h-4 w-4 animate-spin" /> : <PlayCircle className="h-4 w-4" />} {busy ? "Crawling…" : "Run V2 Crawl"}
        </button>
      </div>

      {audits.length > 0 && (
        <div className="flex items-center gap-2 flex-wrap" data-testid="v2-audit-selector">
          <span className="osq-muted text-xs">Audit:</span>
          {audits.map((a) => (
            <button key={a.id} onClick={() => selectAudit(a.id)} data-testid={`v2-audit-${a.id}`}
              className={`text-xs px-2.5 py-1 rounded-full border ${auditId === a.id ? "border-[#00D5F4]/50 bg-[#00D5F4]/10 text-[#00D5F4]" : "border-white/10 osq-muted"}`}>
              #{a.sequence} · {a.status} · {(a.created_at || "").slice(0, 10)}
            </button>
          ))}
        </div>
      )}

      {details && (
        <div className="space-y-3" data-testid="v2-crawl-details">
          <p className="text-sm font-semibold">Crawl Details <span className="osq-muted font-normal">— {details.status} · engine {details.engine_version} / crawler {details.crawler_version} / extractor {details.extractor_version}</span></p>
          <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-6 gap-2">
            <Stat label="URLs discovered" value={m.unique_urls_discovered} />
            <Stat label="Internal URLs" value={m.unique_internal_urls} />
            <Stat label="Eligible" value={m.eligible_urls} />
            <Stat label="HTML crawled" value={m.html_pages_crawled} />
            <Stat label="Excluded (unique)" value={m.unique_excluded_urls} />
            <Stat label="Failed" value={m.failed_urls} />
            <Stat label="Remaining (limit)" value={m.remaining_due_to_limit} />
            <Stat label="Max depth" value={m.max_depth_reached} />
            <Stat label="Sitemap URLs" value={m.sitemap_url_count} />
            <Stat label="Robots" value={String(m.robots_found)} />
            <Stat label="Sitemap" value={String(m.sitemap_found)} />
            <Stat label="Exclusion events" value={m.total_exclusion_events} />
          </div>
        </div>
      )}

      {!pk && pages.length > 0 && (
        <div className="osq-card rounded-2xl overflow-x-auto" data-testid="v2-pages-table">
          <table className="w-full text-sm min-w-[900px]">
            <thead><tr className="text-[11px] uppercase tracking-wide osq-muted border-b border-white/8">
              {["Page", "Status", "Index", "Title", "H1", "Words", "Depth", "In-links", "Blocks", "Conf.", "Score"].map((h) => <th key={h} className="text-left px-3 py-2.5">{h}</th>)}
            </tr></thead>
            <tbody>
              {pages.map((p) => (
                <tr key={p.id} onClick={() => openPage(p.id)} className="border-b border-white/6 hover:bg-white/5 cursor-pointer" data-testid={`v2-page-row-${p.id}`}>
                  <td className="px-3 py-2 max-w-[260px]"><span className="truncate block osq-muted text-xs">{p.url}</span></td>
                  <td className="px-3">{p.status_code}</td>
                  <td className="px-3 text-xs">{p.indexable ? "yes" : "no"}</td>
                  <td className="px-3 max-w-[200px]"><span className="truncate block text-xs">{p.title}</span></td>
                  <td className="px-3 max-w-[180px]"><span className="truncate block text-xs">{p.h1}</span></td>
                  <td className="px-3">{p.word_count}</td>
                  <td className="px-3">{p.depth}</td>
                  <td className="px-3">{p.incoming_internal_links}</td>
                  <td className="px-3">{p.content_blocks}</td>
                  <td className="px-3 text-xs">{p.extraction_confidence}</td>
                  <td className="px-3"><span className="text-[10px] px-2 py-0.5 rounded-full bg-amber-500/15 text-amber-400">Analysis Pending</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {pk && (
        <div className="osq-card rounded-2xl p-4 space-y-3" data-testid="v2-pageknowledge">
          <div className="flex items-center justify-between">
            <button onClick={() => setPk(null)} className="btn-secondary text-xs" data-testid="pk-back"><ChevronLeft className="h-4 w-4" /> Back to pages</button>
            <button onClick={() => setRaw(!raw)} className="btn-secondary text-xs" data-testid="pk-toggle-raw">{raw ? "Structured view" : "Raw JSON"}</button>
          </div>
          <p className="font-semibold break-all">{pk.page_identity?.normalized_url}</p>
          {raw ? (
            <pre className="text-[11px] overflow-x-auto bg-black/30 rounded-lg p-3 max-h-[70vh]" data-testid="pk-raw">{JSON.stringify(pk, null, 2)}</pre>
          ) : (
            <div className="space-y-3 text-sm">
              <Section title="Crawl facts">{Object.entries(pk.crawl_facts || {}).map(([k, v]) => <Row key={k} k={k} v={v} />)}</Section>
              <Section title="Metadata">{Object.entries(pk.metadata || {}).map(([k, v]) => <Row key={k} k={k} v={v} />)}</Section>
              <Section title={`Main headings (region-clean) · method: ${pk.main_content?.extraction_method}`}>
                <Row k="H1" v={pk.headings?.h1} /><Row k="H2" v={pk.headings?.h2} />
                <Row k="boilerplate headings (excluded)" v={(pk.headings?.boilerplate_headings || []).map((h) => h.text)} />
              </Section>
              <Section title={`Main content (${pk.main_content?.word_count} words, boiler ${pk.main_content?.boilerplate_ratio})`}>
                <p className="text-xs osq-muted">{(pk.main_content?.text || "").slice(0, 800)}</p>
              </Section>
              <Section title={`Questions (${(pk.questions || []).length})`}>{(pk.questions || []).slice(0, 8).map((q, i) => <div key={i} className="text-xs mb-1"><b>{q.question}</b> <span className="osq-muted">[{q.association}/{q.confidence}/{q.provenance}]</span>{q.answer && <div className="osq-muted">→ {q.answer.slice(0, 160)}</div>}</div>)}</Section>
              <Section title={`Claims (${(pk.claims || []).length})`}>{(pk.claims || []).slice(0, 8).map((c, i) => <div key={i} className="text-xs osq-muted mb-0.5">[{(c.claim_types || []).join(",")}] {c.claim.slice(0, 140)}</div>)}</Section>
              <Section title={`Sources (${(pk.sources || []).length})`}>{(pk.sources || []).slice(0, 8).map((s, i) => <div key={i} className="text-xs osq-muted">{s.party_candidate} · {s.host} · {s.anchor}</div>)}</Section>
              <Section title={`Authors (${(pk.authors || []).length})`}>{(pk.authors || []).map((a, i) => <Row key={i} k={a.name} v={`generic=${a.is_generic} role=${a.role} rel=${a.schema_relationship}`} />)}</Section>
              <Section title={`Entities (${(pk.entities || []).length})`}>{(pk.entities || []).slice(0, 20).map((e, i) => <div key={i} className="text-xs"><span className="osq-muted">{e.type_candidate} · {e.confidence} · {e.provenance}</span> — {e.text}</div>)}</Section>
              <Section title={`Entity relationships (${(pk.entity_relationships || []).length})`}>{(pk.entity_relationships || []).map((r, i) => <div key={i} className="text-xs">{r.subject} <b>-{r.predicate}-&gt;</b> {r.object} <span className="osq-muted">[{r.provenance}/{r.confidence}]</span></div>)}</Section>
              <Section title="Commercial signals">
                <Row k="page-specific CTA" v={pk.commercial_signals?.has_page_specific_cta} />
                <Row k="CTAs" v={(pk.commercial_signals?.ctas || []).map((c) => c.cta_text)} />
                <Row k="template/footer CTAs (separate)" v={(pk.commercial_signals?.template_ctas || []).map((c) => c.cta_text)} />
              </Section>
              <Section title="Location signals">
                <Row k="page_target" v={pk.location_signals?.page_target_location} />
                <Row k="business_address" v={pk.location_signals?.business_address} />
                <Row k="content_mentions" v={(pk.location_signals?.content_location_mentions || []).map((x) => `${x.location}×${x.count}`)} />
                <Row k="nav/footer (NOT target)" v={(pk.location_signals?.navigation_footer_locations || []).map((x) => x.location)} />
                <Row k="transport/landmarks" v={pk.location_signals?.transport_landmarks} />
              </Section>
              <Section title="Schema & architecture">
                <Row k="schema types" v={(pk.schema || []).map((s) => s.type)} />
                <Row k="architecture" v={pk.architecture} />
                <Row k="extraction" v={{ confidence: pk.extraction?.confidence, warnings: pk.extraction?.warnings }} />
              </Section>
            </div>
          )}
        </div>
      )}

      {!details && !busy && <p className="osq-muted text-sm">No V2 audit yet — run a V2 crawl to generate evidence.</p>}
    </div>
  );
};

const Section = ({ title, children }) => (
  <div className="border border-white/8 rounded-lg p-3">
    <p className="text-xs font-semibold text-[#00D5F4] mb-1.5">{title}</p>
    {children}
  </div>
);

export default EvidenceInspector;
