"""Step 4A add-on — SEO Strategy exports (PDF / CSV / XLSX).

Deterministic FULL renders of the ALREADY-PERSISTED strategy. ZERO AI, ZERO recrawl.
Never exposes provider/model/token/audit-id internals. No em dashes, no raw unicode.
"""
import csv
import io

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, PageBreak)

from .seo_strategy import _scrub  # shared customer-facing text scrub

INK = colors.HexColor("#0B1220")
ACCENT = colors.HexColor("#0E9E74")
MUTE = colors.HexColor("#5b6b7b")
LINE = colors.HexColor("#d5dde5")
SOFT = colors.HexColor("#eef3f7")

CSV_HEADERS = ["ID", "Type", "Category", "Subcategory", "Item", "Status", "Priority", "Impact", "Effort",
               "Owner", "Affected URL", "What We Found", "Recommended Action", "First Step",
               "Acceptance Criteria", "Roadmap Phase", "Supporting Analysis", "Confidence"]

TABS = [("Technical", "Technical SEO"), ("On-Page", "On-Page SEO"), ("Content", "Content"),
        ("Off-Page", "Off-Page SEO"), ("AEO", "AEO"), ("GEO", "GEO")]
_PHASE = {"days_1_30": "Days 1-30", "days_31_60": "Days 31-60", "days_61_90": "Days 61-90"}


def _t(s):
    return _scrub("" if s is None else str(s))


def _te(s):
    return _t(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def _styles():
    ss = getSampleStyleSheet()
    return {
        "h1": ParagraphStyle("h1", parent=ss["Heading1"], fontSize=22, textColor=INK, spaceAfter=2, leading=26),
        "sub": ParagraphStyle("sub", parent=ss["Normal"], fontSize=8.5, textColor=MUTE, spaceAfter=8),
        "h2": ParagraphStyle("h2", parent=ss["Heading2"], fontSize=14, textColor=ACCENT, spaceBefore=14, spaceAfter=5),
        "h3": ParagraphStyle("h3", parent=ss["Heading3"], fontSize=10.5, textColor=INK, spaceBefore=7, spaceAfter=2),
        "body": ParagraphStyle("body", parent=ss["Normal"], fontSize=9, textColor=INK, leading=13, spaceAfter=3),
        "small": ParagraphStyle("small", parent=ss["Normal"], fontSize=8, textColor=MUTE, leading=11, spaceAfter=2),
        "toc": ParagraphStyle("toc", parent=ss["Normal"], fontSize=9.5, textColor=INK, leading=15),
        "cell": ParagraphStyle("cell", parent=ss["Normal"], fontSize=7.6, textColor=INK, leading=10),
        "cellh": ParagraphStyle("cellh", parent=ss["Normal"], fontSize=7.6, textColor=colors.white, leading=10),
    }


def _by_id(strategy, ids):
    m = {i["initiative_id"]: i for i in strategy.get("initiatives", [])}
    return [m[i] for i in ids if i in m]


def _init_row(S, it):
    parts = [f"<b>{_t(it.get('title'))}</b>  [{_t(it.get('priority'))} | impact {_t(it.get('impact'))} | "
             f"effort {_t(it.get('effort'))} | score {it.get('opportunity_score')}]"]
    for lbl, key in (("What we found", "what_we_found"), ("Why it matters", "rationale"),
                     ("Recommended action", "recommended_action"), ("First step", "first_step"),
                     ("Acceptance criteria", "acceptance_criteria")):
        if it.get(key):
            parts.append(f"<b>{lbl}:</b> {_t(it.get(key))}")
    sup = it.get("supporting_sources") or it.get("evidence_sources") or []
    if sup:
        parts.append(f"<b>Supporting analysis:</b> {_t(', '.join(sup))}")
    if it.get("target_pages"):
        parts.append(f"<b>Affected pages:</b> {_t(', '.join(it['target_pages'][:4]))}")
    return [Paragraph(p, S["body"]) for p in parts] + [Spacer(1, 4)]


def _chk_table(S, rows):
    if not rows:
        return [Paragraph("No checks in this section.", S["small"])]
    data = [[Paragraph(h, S["cellh"]) for h in ["Checkpoint", "Status", "Priority", "What We Found", "Recommended Action"]]]
    for c in rows:
        data.append([Paragraph(_t(c.get("check")), S["cell"]), Paragraph(_t(c.get("status")), S["cell"]),
                     Paragraph(_t(c.get("priority")), S["cell"]), Paragraph(_t(c.get("what_we_found"))[:220], S["cell"]),
                     Paragraph(_t(c.get("recommended_action"))[:220], S["cell"])])
    t = Table(data, colWidths=[95, 55, 42, 150, 158], repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), ACCENT), ("GRID", (0, 0), (-1, -1), 0.4, LINE),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, SOFT]),
                           ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                           ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4)]))
    return [t]


def _category_section(S, strat, catg, dim_name):
    dims = {d["dimension"]: d for d in strat.get("dimensions", [])}
    d = dims.get(dim_name, {})
    el = [Paragraph(f"{dim_name} Strategy", S["h2"])]
    sc = d.get("score")
    head = f"Score: {sc if sc is not None else 'Limited Coverage'}"
    if d.get("status_label"):
        head += f"   Status: {_t(d['status_label'])}"
    if d.get("coverage") is not None:
        head += f"   Coverage: {d['coverage']}%"
    cs = d.get("check_summary") or {}
    if cs.get("applicable"):
        head += f"   Checks evaluated: {cs.get('passed',0)} passed / {cs.get('applicable')} applicable"
    el.append(Paragraph(head, S["small"]))
    if d.get("why"):
        el.append(Paragraph(_t(d["why"]), S["body"]))
    if d.get("strengths"):
        el.append(Paragraph("<b>What is working:</b> " + _t("; ".join(d["strengths"])), S["body"]))
    if d.get("weaknesses"):
        el.append(Paragraph("<b>Needs attention:</b> " + _t("; ".join(d["weaknesses"])), S["body"]))
    if d.get("recommended_action"):
        el.append(Paragraph("<b>Recommended focus:</b> " + _t(d["recommended_action"]), S["body"]))
    inits = [i for i in strat.get("initiatives", []) if i.get("category") == catg]
    if inits:
        el.append(Paragraph("Initiatives", S["h3"]))
        for it in inits:
            el += _init_row(S, it)
    rows = [c for c in strat.get("checklist", []) if c.get("category") == catg]
    if rows:
        el.append(Paragraph("Checklist", S["h3"]))
        el += _chk_table(S, rows)
    el.append(Spacer(1, 6))
    return el


def build_pdf(doc):
    if doc.get("mode") == "single_page":
        return _sp_pdf(doc)
    strat = doc.get("strategy") or {}
    S = _styles()
    buf = io.BytesIO()

    def _footer(canvas, d):
        canvas.saveState()
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(MUTE)
        canvas.drawString(15 * mm, 10 * mm, "OmniSearchIQ Search Intelligence")
        canvas.drawRightString(A4[0] - 15 * mm, 10 * mm, f"Page {d.page}")
        canvas.restoreState()

    pdf = SimpleDocTemplate(buf, pagesize=A4, topMargin=16 * mm, bottomMargin=16 * mm,
                            leftMargin=15 * mm, rightMargin=15 * mm, title=_t(doc.get("name")))
    ov = strat.get("overall", {})
    el = []

    # COVER
    el += [Spacer(1, 60), Paragraph("OmniSearchIQ", S["h2"]), Paragraph("SEO Strategy", S["h1"]),
           Paragraph(_t(doc.get("name")), S["body"]),
           HRFlowable(width="100%", color=LINE, spaceBefore=8, spaceAfter=8),
           Paragraph(f"Website: {_t(doc.get('website_domain'))}", S["body"]),
           Paragraph(f"Strategy scope: {_t(strat.get('scope', 'Existing Website'))}", S["body"]),
           Paragraph(f"Generated: {_t((doc.get('generated_at') or '')[:10])}", S["body"]),
           Paragraph(f"Search Presence: {ov.get('search_presence_score')} ({_t(ov.get('score_label'))})", S["body"]),
           Paragraph(f"Analysis coverage: {ov.get('analysis_coverage')}%   Analysis confidence: {_t(ov.get('confidence'))}", S["small"])]

    # TOC
    el.append(PageBreak())
    el.append(Paragraph("Contents", S["h2"]))
    toc = ["Executive Summary", "Search Presence & Category Health", "Top 5 Priorities", "Quick Wins",
           "Strategic Pillars", "Technical SEO Strategy", "On-Page SEO Strategy", "Content Strategy",
           "Off-Page Strategy", "AEO Strategy", "GEO Strategy", "Advanced Opportunities",
           "90-Day Roadmap", "Master Checklist", "Methodology & Data Limitations"]
    for i, t in enumerate(toc, 1):
        el.append(Paragraph(f"{i}.  {t}", S["toc"]))
    el.append(PageBreak())

    # EXEC SUMMARY
    es = strat.get("executive_summary") or {}
    el.append(Paragraph("Executive Summary", S["h2"]))
    for lbl, key in (("Current position", "current_position"), ("Biggest constraint", "biggest_constraint"),
                     ("Biggest opportunity", "biggest_opportunity"), ("Strategic direction", "strategic_focus"),
                     ("First priority", "first_priority"), ("90-day outcome", "ninety_day_outcome")):
        if es.get(key):
            el.append(Paragraph(f"<b>{lbl}:</b> {_t(es[key])}", S["body"]))

    # SEARCH PRESENCE + CATEGORY HEALTH
    el.append(Paragraph("Search Presence & Category Health", S["h2"]))
    el.append(Paragraph(f"Search Presence Score: <b>{ov.get('search_presence_score')}</b> "
                        f"({_t(ov.get('score_label'))}, {_t(ov.get('status_label') or ov.get('score_status'))}). "
                        "Category Health and Strategic Opportunity are reported separately: a high category score "
                        "means all applicable checks evaluated in this analysis passed, not that no opportunity exists.",
                        S["small"]))
    data = [[Paragraph(h, S["cellh"]) for h in ["Dimension", "Score", "Status", "Coverage", "Checks passed / applicable"]]]
    for d in strat.get("dimensions", []):
        cs = d.get("check_summary") or {}
        data.append([Paragraph(_t(d.get("dimension")), S["cell"]),
                     Paragraph(str(d.get("score")) if d.get("score") is not None else "Limited Coverage", S["cell"]),
                     Paragraph(_t(d.get("status_label") or d.get("score_status")), S["cell"]),
                     Paragraph(f"{d.get('coverage')}%" if d.get("coverage") is not None else "-", S["cell"]),
                     Paragraph(f"{cs.get('passed',0)} / {cs.get('applicable',0)}", S["cell"])])
    tt = Table(data, colWidths=[130, 45, 90, 55, 130], repeatRows=1)
    tt.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), ACCENT), ("GRID", (0, 0), (-1, -1), 0.4, LINE),
                            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, SOFT]),
                            ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    el.append(tt)

    # TOP 5
    el.append(Paragraph("Top 5 Priorities", S["h2"]))
    for it in _by_id(strat, strat.get("top_priorities", [])):
        el += _init_row(S, it)

    # QUICK WINS
    el.append(Paragraph("Quick Wins", S["h2"]))
    qw = _by_id(strat, strat.get("quick_wins", []))
    if not qw:
        el.append(Paragraph("No quick wins identified in this analysis.", S["small"]))
    for it in qw:
        el += _init_row(S, it)

    # PILLARS
    el.append(Paragraph("Strategic Pillars", S["h2"]))
    for p in strat.get("pillars", []):
        el.append(Paragraph(f"<b>{_t(p.get('name'))}</b> ({_t(p.get('priority'))})", S["h3"]))
        el.append(Paragraph(_t(p.get("objective")), S["body"]))
        if p.get("why_it_matters"):
            el.append(Paragraph("<b>Why it matters:</b> " + _t(p["why_it_matters"]), S["small"]))

    # CATEGORY SECTIONS
    for catg, dim_name in TABS:
        el.append(PageBreak())
        el += _category_section(S, strat, catg, dim_name)
        if catg == "Content":
            for extra in ("Semantic SEO", "Topical Authority", "Entity Clarity"):
                d = {x["dimension"]: x for x in strat.get("dimensions", [])}.get(extra)
                if d and d.get("why"):
                    el.append(Paragraph(f"{extra}", S["h3"]))
                    el.append(Paragraph(_t(d["why"]), S["small"]))
        if catg == "Off-Page":
            op = strat.get("off_page", {})
            el.append(Paragraph(f"Off-Page strategy readiness: {_t(op.get('readiness_state'))}", S["small"]))
            if op.get("missing_assets"):
                el.append(Paragraph("<b>Missing linkable assets:</b> " + _t("; ".join(op["missing_assets"])), S["body"]))
            for o in op.get("opportunities", []):
                el.append(Paragraph(f"<b>{_t(o.get('opportunity'))}</b> [{_t(o.get('priority'))}]", S["body"]))
                el.append(Paragraph(_t(o.get("why_fits")) + " First step: " + _t(o.get("first_step")), S["small"]))
            el.append(Paragraph("Additional external data needed: backlink profile, referring domains, competitor "
                                "link gap and anchor distribution require an external data source and are never "
                                "invented by OmniSearchIQ.", S["small"]))

    # ADVANCED OPPORTUNITIES
    el.append(PageBreak())
    el.append(Paragraph("Advanced Opportunities", S["h2"]))
    el.append(Paragraph("Things standard audits often miss.", S["sub"]))
    for ao in strat.get("advanced_opportunities", []):
        el.append(Paragraph(f"<b>{_t(ao.get('title'))}</b> [{_t(ao.get('priority'))} | effort {_t(ao.get('effort'))}]", S["h3"]))
        el.append(Paragraph("<b>Observation:</b> " + _t(ao.get("observation")), S["body"]))
        el.append(Paragraph("<b>Why it is easy to miss:</b> " + _t(ao.get("why_easy_to_miss")), S["small"]))
        el.append(Paragraph("<b>Strategic consequence:</b> " + _t(ao.get("strategic_consequence")), S["small"]))
        el.append(Paragraph("<b>Recommended action:</b> " + _t(ao.get("recommended_action")) +
                            " <b>First step:</b> " + _t(ao.get("first_step")), S["body"]))

    # ROADMAP
    el.append(PageBreak())
    el.append(Paragraph("90-Day Roadmap", S["h2"]))
    for phase in ("days_1_30", "days_31_60", "days_61_90"):
        el.append(Paragraph(_PHASE[phase], S["h3"]))
        for it in _by_id(strat, strat.get("roadmap", {}).get(phase, [])):
            dep = next((f", depends on {_t(d.get('on'))}" for d in it.get("dependencies", []) if d.get("type") == "HARD"), "")
            el.append(Paragraph(f"[{_t(it.get('priority'))}] {_t(it.get('title'))} ({_t(it.get('category'))}, "
                                f"impact {_t(it.get('impact'))}, effort {_t(it.get('effort'))}{dep})", S["body"]))
            if it.get("acceptance_criteria"):
                el.append(Paragraph("Acceptance: " + _t(it["acceptance_criteria"]), S["small"]))

    # MASTER CHECKLIST
    el.append(PageBreak())
    el.append(Paragraph("Master Checklist", S["h2"]))
    cc = strat.get("checklist_counts", {})
    el.append(Paragraph("  ".join(f"{_t(k)}: {v}" for k, v in cc.items()), S["sub"]))
    for catg, _dn in TABS:
        rows = [c for c in strat.get("checklist", []) if c.get("category") == catg]
        if rows:
            el.append(Paragraph(catg, S["h3"]))
            el += _chk_table(S, rows)

    # METHODOLOGY
    el.append(PageBreak())
    el.append(Paragraph("Methodology & Data Limitations", S["h2"]))
    av = strat.get("source_availability") or {}
    el.append(Paragraph("This strategy connects OmniSearchIQ analyses: " +
                        _t(", ".join(f"{k} ({'included' if v.get('included') else 'not connected'})"
                                     for k, v in av.items() if isinstance(v, dict))) + ".", S["body"]))
    el.append(Paragraph("Scores are computed deterministically from observed website evidence and contextual "
                        "OmniSearchIQ analysis; the same evidence reproduces the same scores. Coverage reflects the "
                        "share of applicable checks actually evaluated. 'Limited Coverage' means more analysis is "
                        "needed before a defensible number is shown.", S["small"]))
    el.append(Paragraph("Data limitations: OmniSearchIQ does not measure backlinks, referring domains, domain "
                        "authority, keyword search volume, rankings, organic traffic or AI-platform citations, and "
                        "never fabricates them. Recommendations are designed to strengthen search and answer "
                        "readiness; they are not guarantees of ranking, traffic or conversion outcomes.", S["small"]))

    pdf.build(el, onFirstPage=_footer, onLaterPages=_footer)
    return buf.getvalue()


# ------------------------------------------------------------------ CSV
def build_csv(doc):
    if doc.get("mode") == "single_page":
        return _sp_csv(doc)
    strat = doc.get("strategy") or {}
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(CSV_HEADERS)
    phase_by_init = {}
    for ph, ids in (strat.get("roadmap") or {}).items():
        for iid in ids:
            phase_by_init[iid] = _PHASE.get(ph, ph)
    for it in strat.get("initiatives", []):
        w.writerow([it.get("initiative_id"), "Initiative", _t(it.get("category")), _t(it.get("execution_type")),
                    _t(it.get("title")), _t(it.get("priority")), _t(it.get("priority")), _t(it.get("impact")),
                    _t(it.get("effort")), _t(it.get("owner_type")), _t("; ".join(it.get("target_pages", [])[:3])),
                    _t(it.get("what_we_found")), _t(it.get("recommended_action")), _t(it.get("first_step")),
                    _t(it.get("acceptance_criteria")), phase_by_init.get(it.get("initiative_id"), ""),
                    _t("; ".join(it.get("supporting_sources") or it.get("evidence_sources") or [])), _t(it.get("confidence"))])
    for ao in strat.get("advanced_opportunities", []):
        w.writerow([ao.get("advanced_id"), "Advanced", _t(ao.get("category")), "Things audits miss",
                    _t(ao.get("title")), "", _t(ao.get("priority")), "", _t(ao.get("effort")), "", _t(ao.get("affected_scope")),
                    _t(ao.get("observation")), _t(ao.get("recommended_action")), _t(ao.get("first_step")), "", "",
                    "", _t(ao.get("confidence"))])
    for c in strat.get("checklist", []):
        w.writerow([c.get("check_id"), "Checklist", _t(c.get("category")), _t(c.get("subcategory")),
                    _t(c.get("check")), _t(c.get("status")), _t(c.get("priority")), _t(c.get("impact")),
                    _t(c.get("effort")), _t(c.get("owner")), _t("; ".join(c.get("affected_pages", [])[:3])),
                    _t(c.get("what_we_found")), _t(c.get("recommended_action")), _t(c.get("first_step")),
                    "", "", "", _t(c.get("confidence"))])
    return out.getvalue().encode("utf-8-sig")


# ------------------------------------------------------------------ XLSX
def build_xlsx(doc):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    if doc.get("mode") == "single_page":
        return _sp_xlsx(doc)
    strat = doc.get("strategy") or {}
    wb = Workbook()
    hdr_fill = PatternFill("solid", fgColor="0E9E74")
    hdr_font = Font(color="FFFFFF", bold=True)
    wrap = Alignment(wrap_text=True, vertical="top")

    def sheet(title, headers, rows, widths=None):
        ws = wb.create_sheet(title[:31])
        ws.append(headers)
        for j, _h in enumerate(headers, 1):
            c = ws.cell(row=1, column=j); c.fill = hdr_fill; c.font = hdr_font
            ws.column_dimensions[c.column_letter].width = (widths[j - 1] if widths and j - 1 < len(widths) else 22)
        for r in rows:
            ws.append([_t(x) if isinstance(x, str) else x for x in r])
        for row in ws.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = wrap
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
        return ws

    ov = strat.get("overall", {})
    es = strat.get("executive_summary", {})
    ws0 = wb.active; ws0.title = "Executive Summary"
    ws0.append(["OmniSearchIQ SEO Strategy"]); ws0["A1"].font = Font(bold=True, size=14)
    for lbl, val in (("Website", doc.get("website_domain")), ("Scope", strat.get("scope")),
                     ("Generated", (doc.get("generated_at") or "")[:10]),
                     ("Search Presence", f"{ov.get('search_presence_score')} ({ov.get('score_label')})"),
                     ("Analysis coverage", f"{ov.get('analysis_coverage')}%"),
                     ("Analysis confidence", ov.get("confidence")),
                     ("Current position", es.get("current_position")), ("Biggest constraint", es.get("biggest_constraint")),
                     ("Biggest opportunity", es.get("biggest_opportunity")), ("Strategic direction", es.get("strategic_focus")),
                     ("First priority", es.get("first_priority")), ("90-day outcome", es.get("ninety_day_outcome"))):
        ws0.append([lbl, _t(val)])
    ws0.column_dimensions["A"].width = 22; ws0.column_dimensions["B"].width = 90
    for row in ws0.iter_rows(min_row=2):
        row[-1].alignment = wrap

    sheet("Category Scores", ["Dimension", "Score", "Status", "Coverage %", "Confidence", "Checks passed", "Checks applicable", "Why"],
          [[d.get("dimension"), d.get("score"), d.get("status_label") or d.get("score_status"), d.get("coverage"),
            d.get("confidence"), (d.get("check_summary") or {}).get("passed"), (d.get("check_summary") or {}).get("applicable"),
            d.get("why")] for d in strat.get("dimensions", [])], [26, 8, 16, 10, 12, 12, 14, 70])

    phase_by_init = {iid: _PHASE.get(ph, ph) for ph, ids in (strat.get("roadmap") or {}).items() for iid in ids}

    def init_rows(items):
        return [[it.get("initiative_id"), it.get("category"), it.get("execution_type"), it.get("title"),
                 it.get("priority"), it.get("impact"), it.get("effort"), it.get("opportunity_score"),
                 "; ".join(it.get("target_pages", [])[:4]), it.get("what_we_found"), it.get("recommended_action"),
                 it.get("first_step"), it.get("acceptance_criteria"), it.get("verification_method"),
                 phase_by_init.get(it.get("initiative_id"), ""),
                 "; ".join(it.get("supporting_sources") or it.get("evidence_sources") or []), it.get("confidence")]
                for it in items]
    init_hdr = ["ID", "Category", "Type", "Title", "Priority", "Impact", "Effort", "Score", "Affected URLs",
                "What We Found", "Recommended Action", "First Step", "Acceptance Criteria", "Verification",
                "Roadmap Phase", "Supporting Analysis", "Confidence"]
    init_w = [10, 12, 12, 34, 10, 10, 8, 8, 30, 40, 40, 34, 34, 18, 14, 26, 11]

    sheet("Top Priorities", init_hdr, init_rows(_by_id(strat, strat.get("top_priorities", []))), init_w)
    sheet("Quick Wins", init_hdr, init_rows([i for i in strat.get("initiatives", []) if i.get("initiative_id") in strat.get("quick_wins", [])]), init_w)
    for catg, _dn in TABS:
        rows = init_rows([i for i in strat.get("initiatives", []) if i.get("category") == catg])
        chk = [[c.get("check_id"), catg, c.get("subcategory"), c.get("check"), c.get("status"), c.get("priority"),
                c.get("impact"), c.get("effort"), "; ".join(c.get("affected_pages", [])[:3]), c.get("what_we_found"),
                c.get("recommended_action"), c.get("first_step"), c.get("confidence")]
               for c in strat.get("checklist", []) if c.get("category") == catg]
        ws = sheet(catg + " SEO" if catg in ("Technical", "On-Page", "Off-Page") else catg,
                   ["ID", "Category", "Subcategory", "Checkpoint", "Status", "Priority", "Impact", "Effort",
                    "Affected URLs", "What We Found", "Recommended Action", "First Step", "Confidence"],
                   chk, [10, 12, 18, 34, 14, 10, 10, 8, 28, 40, 40, 34, 11])
        if rows:
            ws.append([]); ws.append(["Initiatives"]); ws.append(init_hdr)
            for r in rows:
                ws.append([_t(x) if isinstance(x, str) else x for x in r])

    sheet("Advanced Opportunities", ["ID", "Category", "Title", "Observation", "Why Easy To Miss",
                                     "Strategic Consequence", "Recommended Action", "First Step", "Priority", "Effort", "Confidence"],
          [[ao.get("advanced_id"), ao.get("category"), ao.get("title"), ao.get("observation"), ao.get("why_easy_to_miss"),
            ao.get("strategic_consequence"), ao.get("recommended_action"), ao.get("first_step"), ao.get("priority"),
            ao.get("effort"), ao.get("confidence")] for ao in strat.get("advanced_opportunities", [])],
          [10, 14, 32, 42, 34, 34, 40, 34, 10, 8, 11])

    road_rows = []
    for ph in ("days_1_30", "days_31_60", "days_61_90"):
        for it in _by_id(strat, strat.get("roadmap", {}).get(ph, [])):
            dep = next((it2.get("on") for it2 in it.get("dependencies", []) if it2.get("type") == "HARD"), "")
            road_rows.append([_PHASE[ph], it.get("title"), it.get("category"), it.get("priority"), it.get("impact"),
                              it.get("effort"), it.get("owner_type"), dep, it.get("acceptance_criteria")])
    sheet("90-Day Roadmap", ["Phase", "Task", "Category", "Priority", "Impact", "Effort", "Owner", "Depends On", "Acceptance Criteria"],
          road_rows, [12, 40, 12, 10, 10, 8, 12, 24, 40])

    sheet("Master Checklist", ["ID", "Category", "Subcategory", "Checkpoint", "Status", "Priority", "Impact",
                               "Affected Scope", "What We Found", "Why It Matters", "Recommended Action", "First Step", "Confidence"],
          [[c.get("check_id"), c.get("category"), c.get("subcategory"), c.get("check"), c.get("status"), c.get("priority"),
            c.get("impact"), "; ".join(c.get("affected_pages", [])[:3]), c.get("what_we_found"), c.get("why_it_matters"),
            c.get("recommended_action"), c.get("first_step"), c.get("confidence")] for c in strat.get("checklist", [])],
          [10, 12, 16, 34, 14, 10, 10, 26, 38, 38, 40, 34, 11])

    inv = strat.get("page_inventory") or []
    if inv:
        sheet("Affected Pages", ["URL", "Page Type", "Title"],
              [[p.get("url"), p.get("page_type"), p.get("title")] for p in inv[:300]], [50, 18, 50])

    out = io.BytesIO(); wb.save(out); return out.getvalue()


# ================================================================== Single Page exports
_SP_TABS = [("Technical", "technical"), ("On-Page", "on_page"), ("Content", "content"),
            ("AEO", "aeo"), ("GEO", "geo"), ("Internal Linking", "internal_links")]


def _sp_pdf(doc):
    strat = doc.get("strategy") or {}
    S = _styles()
    buf = io.BytesIO()

    def _footer(canvas, d):
        canvas.saveState(); canvas.setFont("Helvetica", 7); canvas.setFillColor(MUTE)
        canvas.drawString(15 * mm, 10 * mm, "OmniSearchIQ Search Intelligence")
        canvas.drawRightString(A4[0] - 15 * mm, 10 * mm, f"Page {d.page}"); canvas.restoreState()

    pdf = SimpleDocTemplate(buf, pagesize=A4, topMargin=16 * mm, bottomMargin=16 * mm,
                            leftMargin=15 * mm, rightMargin=15 * mm, title=_te(doc.get("name")))
    ov = strat.get("overall", {})
    ps = strat.get("page_summary", {})
    planned = ov.get("planning_readiness")
    el = [Spacer(1, 60), Paragraph("OmniSearchIQ", S["h2"]), Paragraph("Single Page Strategy", S["h1"]),
          Paragraph(_te(doc.get("name")), S["body"]),
          HRFlowable(width="100%", color=LINE, spaceBefore=8, spaceAfter=8),
          Paragraph(f"Page: {_te(doc.get('page_url') or ps.get('page_type'))}", S["body"]),
          Paragraph(f"Page type: {_te(ps.get('page_type'))}   Purpose: {_te(ps.get('page_purpose'))}", S["small"]),
          Paragraph(f"Primary topic: {_te(ps.get('primary_topic'))}   Intent: {_te(ps.get('primary_intent'))}", S["small"]),
          Paragraph(("Page Planning Readiness: " + _te(ov.get("score_label"))) if planned else
                    f"Page Search Readiness: {ov.get('page_score')} ({_te(ov.get('score_label'))}) - {_te(ov.get('score_status'))}", S["body"])]
    el.append(PageBreak())

    if ps.get("summary"):
        el += [Paragraph("Page Strategy Summary", S["h2"]), Paragraph(_te(ps.get("summary")), S["body"])]
    for lbl, k in (("Business goal", "business_goal"), ("Conversion goal", "conversion_goal"),
                   ("Journey stage", "journey_stage")):
        if ps.get(k):
            el.append(Paragraph(f"<b>{lbl}:</b> {_te(ps.get(k))}", S["small"]))

    def _bullets(title, items):
        out = []
        if items:
            out.append(Paragraph(title, S["h3"]))
            for x in items[:12]:
                out.append(Paragraph("- " + _te(x if isinstance(x, str) else x.get("title") or ""), S["body"]))
        return out

    el.append(Paragraph("Top Priorities", S["h2"]))
    for tp in strat.get("top_priorities", [])[:10]:
        el.append(Paragraph(f"<b>[{_te(tp.get('priority'))}]</b> {_te(tp.get('title'))} - {_te(tp.get('why'))}", S["body"]))
    el += _bullets("Quick Wins", strat.get("quick_wins", []))
    el += _bullets("Strengths", strat.get("strengths", []))
    el += _bullets("Needs Attention", strat.get("needs_attention", []))

    # dimensions table
    dims = strat.get("dimensions", [])
    if dims:
        el.append(Paragraph("Page Category Health", S["h2"]))
        data = [[Paragraph(h, S["cellh"]) for h in ["Dimension", "Rating", "Score", "Why"]]]
        for d in dims:
            data.append([Paragraph(_te(d.get("dimension")), S["cell"]), Paragraph(_te(d.get("rating")), S["cell"]),
                         Paragraph(str(d.get("score") if d.get("score") is not None else "-"), S["cell"]),
                         Paragraph(_te(d.get("why"))[:260], S["cell"])])
        t = Table(data, colWidths=[95, 70, 40, 195], repeatRows=1)
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), ACCENT), ("GRID", (0, 0), (-1, -1), 0.4, LINE),
                               ("VALIGN", (0, 0), (-1, -1), "TOP"), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, SOFT]),
                               ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
        el.append(t)

    # On-Page
    op = strat.get("on_page", {})
    if op:
        el.append(Paragraph("On-Page Strategy", S["h2"]))
        for lbl, k in (("Suggested URL", "suggested_url"), ("Suggested title", "suggested_meta_title"),
                       ("Title strategy", "title_strategy"), ("Suggested meta description", "suggested_meta_description"),
                       ("Meta description strategy", "meta_description_strategy"), ("Suggested H1", "suggested_h1"),
                       ("H1 strategy", "h1_strategy"), ("Intent alignment", "intent_alignment"),
                       ("Audience clarity", "audience_clarity"), ("CTA alignment", "cta_alignment"),
                       ("Differentiation", "differentiation"), ("Conversion alignment", "conversion_alignment")):
            if op.get(k):
                el.append(Paragraph(f"<b>{lbl}:</b> {_te(op.get(k))}", S["body"]))
        if op.get("heading_architecture"):
            el.append(Paragraph("<b>Heading architecture:</b> " + _te("; ".join(op["heading_architecture"])), S["small"]))

    # Content
    cont = strat.get("content", {})
    if cont:
        el.append(Paragraph("Content Strategy", S["h2"]))
        for lbl, k in (("Content objective", "content_objective"), ("Audience need", "audience_need"),
                       ("Differentiation", "differentiation"), ("CTA guidance", "cta_guidance")):
            if cont.get(k):
                el.append(Paragraph(f"<b>{lbl}:</b> {_te(cont.get(k))}", S["body"]))
        for lbl, k in (("Supporting topics", "supporting_topics"), ("Semantic concepts", "semantic_concepts"),
                       ("Questions to answer", "questions_to_answer"), ("Entities to cover", "entities_to_cover"),
                       ("Trust requirements", "trust_requirements"), ("First-party opportunities", "first_party_opportunities")):
            if cont.get(k):
                el.append(Paragraph(f"<b>{lbl}:</b> " + _te("; ".join(cont[k])), S["small"]))
        for sec in cont.get("recommended_sections", [])[:14]:
            el.append(Paragraph(f"[{_te(sec.get('action'))}] <b>{_te(sec.get('section'))}</b> - {_te(sec.get('purpose'))}", S["body"]))

    # AEO
    if strat.get("aeo"):
        el.append(Paragraph("AEO Strategy", S["h2"]))
        for a in strat["aeo"][:16]:
            el.append(Paragraph(f"<b>Q: {_te(a.get('question'))}</b> [{_te(a.get('priority'))}]", S["body"]))
            el.append(Paragraph(f"State: {_te(a.get('current_state'))}. Approach: {_te(a.get('recommended_answer_approach'))}. "
                                f"Placement: {_te(a.get('suggested_placement'))}. Format: {_te(a.get('recommended_format'))}.", S["small"]))
    # GEO
    if strat.get("geo"):
        el.append(Paragraph("GEO Strategy", S["h2"]))
        for g in strat["geo"][:16]:
            el.append(Paragraph(f"<b>{_te(g.get('signal'))}</b> [{_te(g.get('priority'))}] - {_te(g.get('current_state'))}", S["body"]))
            el.append(Paragraph(f"Improve: {_te(g.get('recommended_improvement'))}. Stronger: {_te(g.get('stronger_implementation'))}.", S["small"]))
    # Technical
    if strat.get("technical"):
        el.append(Paragraph("Technical", S["h2"]))
        for tch in strat["technical"][:16]:
            el.append(Paragraph(f"<b>{_te(tch.get('signal'))}</b> [{_te(tch.get('priority'))}] - {_te(tch.get('state'))}. {_te(tch.get('requirement'))}", S["body"]))
    # Internal links
    il = strat.get("internal_links", {})
    if il.get("links_in") or il.get("links_out"):
        el.append(Paragraph("Internal Link Strategy", S["h2"]))
        if il.get("note"):
            el.append(Paragraph(_te(il["note"]), S["small"]))
        for l in il.get("links_in", [])[:10]:
            el.append(Paragraph(f"IN from <b>{_te(l.get('source'))}</b> ({_te(l.get('relationship'))}) - {_te(l.get('why_natural'))}", S["body"]))
        for l in il.get("links_out", [])[:10]:
            el.append(Paragraph(f"OUT to <b>{_te(l.get('target'))}</b> ({_te(l.get('relationship'))}) - {_te(l.get('why_natural'))}", S["body"]))
    # Structured data
    if strat.get("structured_data"):
        el.append(Paragraph("Structured Data", S["h2"]))
        for sd in strat["structured_data"][:10]:
            el.append(Paragraph(f"<b>{_te(sd.get('recommended_type'))}</b> - {_te(sd.get('why_applicable'))}. Requires: {_te(sd.get('required_content'))}", S["body"]))
    # Advanced
    if strat.get("advanced_opportunities"):
        el.append(Paragraph("Advanced Opportunities (Things Standard Audits Often Miss)", S["h2"]))
        for ao in strat["advanced_opportunities"]:
            el.append(Paragraph(f"<b>{_te(ao.get('title'))}</b> [{_te(ao.get('priority'))}]", S["body"]))
            el.append(Paragraph(f"{_te(ao.get('observation'))} Why missed: {_te(ao.get('why_easy_to_miss'))} "
                                f"Consequence: {_te(ao.get('strategic_consequence'))} Action: {_te(ao.get('recommended_action'))}", S["small"]))
    # Execution plan
    if strat.get("execution_plan"):
        el.append(Paragraph("Execution Plan", S["h2"]))
        for e in strat["execution_plan"]:
            el.append(Paragraph(f"<b>[{_te(e.get('phase'))}]</b> {_te(e.get('task'))} [{_te(e.get('priority'))}] "
                                f"({_te(e.get('owner_type'))}, effort {_te(e.get('effort'))})", S["body"]))
            if e.get("acceptance_criteria"):
                el.append(Paragraph("Acceptance: " + _te(e.get("acceptance_criteria")), S["small"]))
    # Checklist
    if strat.get("checklist"):
        el.append(Paragraph("Page Checklist", S["h2"]))
        data = [[Paragraph(h, S["cellh"]) for h in ["Checkpoint", "Group", "Status", "Priority", "Recommended Action"]]]
        for c in strat["checklist"]:
            data.append([Paragraph(_te(c.get("checkpoint")), S["cell"]), Paragraph(_te(c.get("group")), S["cell"]),
                         Paragraph(_te(c.get("status")), S["cell"]), Paragraph(_te(c.get("priority")), S["cell"]),
                         Paragraph(_te(c.get("recommended_action"))[:200], S["cell"])])
        t = Table(data, colWidths=[120, 60, 70, 45, 165], repeatRows=1)
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), ACCENT), ("GRID", (0, 0), (-1, -1), 0.4, LINE),
                               ("VALIGN", (0, 0), (-1, -1), "TOP"), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, SOFT])]))
        el.append(t)

    pdf.build(el, onFirstPage=_footer, onLaterPages=_footer)
    return buf.getvalue()


def _sp_csv(doc):
    strat = doc.get("strategy") or {}
    out = io.StringIO(); w = csv.writer(out)
    w.writerow(["Type", "Group", "Item", "Status/Priority", "Detail", "Recommended Action", "Acceptance Criteria"])
    for tp in strat.get("top_priorities", []):
        w.writerow(["Priority", "", _t(tp.get("title")), _t(tp.get("priority")), _t(tp.get("why")), "", ""])
    for a in strat.get("aeo", []):
        w.writerow(["AEO", "", _t(a.get("question")), _t(a.get("priority")), _t(a.get("current_state")),
                    _t(a.get("recommended_answer_approach")), _t(a.get("suggested_placement"))])
    for g in strat.get("geo", []):
        w.writerow(["GEO", "", _t(g.get("signal")), _t(g.get("priority")), _t(g.get("current_state")),
                    _t(g.get("recommended_improvement")), _t(g.get("stronger_implementation"))])
    for e in strat.get("execution_plan", []):
        w.writerow(["Execution", _t(e.get("phase")), _t(e.get("task")), _t(e.get("priority")), _t(e.get("reason")),
                    "", _t(e.get("acceptance_criteria"))])
    for c in strat.get("checklist", []):
        w.writerow(["Checklist", _t(c.get("group")), _t(c.get("checkpoint")),
                    f"{_t(c.get('status'))}/{_t(c.get('priority'))}", _t(c.get("what_we_found")),
                    _t(c.get("recommended_action")), _t(c.get("acceptance_criteria"))])
    for ao in strat.get("advanced_opportunities", []):
        w.writerow(["Advanced", "", _t(ao.get("title")), _t(ao.get("priority")), _t(ao.get("observation")),
                    _t(ao.get("recommended_action")), ""])
    return out.getvalue().encode("utf-8-sig")


def _sp_xlsx(doc):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    strat = doc.get("strategy") or {}
    wb = Workbook()
    hdr_fill = PatternFill("solid", fgColor="0E9E74"); hdr_font = Font(color="FFFFFF", bold=True)
    wrap = Alignment(wrap_text=True, vertical="top")

    def sheet(title, headers, rows, widths=None, active=False):
        ws = wb.active if active else wb.create_sheet(title[:31])
        if active:
            ws.title = title[:31]
        ws.append(headers)
        for j, _h in enumerate(headers, 1):
            c = ws.cell(row=1, column=j); c.fill = hdr_fill; c.font = hdr_font
            ws.column_dimensions[c.column_letter].width = (widths[j - 1] if widths and j - 1 < len(widths) else 24)
        for r in rows:
            ws.append([_t(x) if isinstance(x, str) else x for x in r])
        for row in ws.iter_rows(min_row=2):
            for cell in row:
                cell.alignment = wrap
        ws.freeze_panes = "A2"; ws.auto_filter.ref = ws.dimensions
        return ws

    ov = strat.get("overall", {}); ps = strat.get("page_summary", {})
    sheet("Overview", ["Field", "Value"],
          [["Page", doc.get("page_url") or ps.get("page_type")], ["Page type", ps.get("page_type")],
           ["Purpose", ps.get("page_purpose")], ["Primary topic", ps.get("primary_topic")],
           ["Primary intent", ps.get("primary_intent")], ["Journey stage", ps.get("journey_stage")],
           ["Business goal", ps.get("business_goal")], ["Conversion goal", ps.get("conversion_goal")],
           ["Readiness", (ov.get("score_label") if ov.get("planning_readiness") else
                          f"{ov.get('page_score')} ({ov.get('score_label')})")],
           ["Status", ov.get("score_status")], ["Summary", ps.get("summary")]], [24, 100], active=True)
    sheet("Dimensions", ["Dimension", "Rating", "Score", "Applicability", "Why", "Recommended Action"],
          [[d.get("dimension"), d.get("rating"), d.get("score"), d.get("applicability"), d.get("why"),
            d.get("recommended_action")] for d in strat.get("dimensions", [])], [22, 16, 8, 16, 60, 50])
    sheet("Page Checklist", ["Checkpoint", "Group", "Status", "Priority", "What We Found", "Recommended Action", "Acceptance Criteria"],
          [[c.get("checkpoint"), c.get("group"), c.get("status"), c.get("priority"), c.get("what_we_found"),
            c.get("recommended_action"), c.get("acceptance_criteria")] for c in strat.get("checklist", [])],
          [40, 16, 18, 10, 44, 44, 40])
    sheet("AEO", ["Question", "Intent", "Current State", "Recommended Approach", "Placement", "Format", "Priority"],
          [[a.get("question"), a.get("intent"), a.get("current_state"), a.get("recommended_answer_approach"),
            a.get("suggested_placement"), a.get("recommended_format"), a.get("priority")] for a in strat.get("aeo", [])],
          [44, 18, 34, 44, 30, 20, 10])
    sheet("GEO", ["Signal", "Current State", "Recommended Improvement", "Stronger Implementation", "Priority"],
          [[g.get("signal"), g.get("current_state"), g.get("recommended_improvement"), g.get("stronger_implementation"),
            g.get("priority")] for g in strat.get("geo", [])], [26, 34, 44, 44, 10])
    sheet("Execution Plan", ["Phase", "Task", "Priority", "Reason", "Owner", "Effort", "Acceptance Criteria"],
          [[e.get("phase"), e.get("task"), e.get("priority"), e.get("reason"), e.get("owner_type"), e.get("effort"),
            e.get("acceptance_criteria")] for e in strat.get("execution_plan", [])], [16, 40, 10, 40, 14, 8, 40])
    sheet("Advanced", ["Title", "Observation", "Why Easy To Miss", "Strategic Consequence", "Recommended Action", "Priority"],
          [[ao.get("title"), ao.get("observation"), ao.get("why_easy_to_miss"), ao.get("strategic_consequence"),
            ao.get("recommended_action"), ao.get("priority")] for ao in strat.get("advanced_opportunities", [])],
          [32, 44, 36, 36, 44, 10])
    out = io.BytesIO(); wb.save(out); return out.getvalue()
