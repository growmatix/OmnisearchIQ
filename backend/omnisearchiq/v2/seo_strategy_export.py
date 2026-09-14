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
