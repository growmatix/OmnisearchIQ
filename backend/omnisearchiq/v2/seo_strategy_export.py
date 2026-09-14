"""Step 4A add-on — SEO Strategy exports (PDF / CSV / XLSX).

Deterministic renders of the ALREADY-PERSISTED strategy. ZERO AI, ZERO recrawl.
Never exposes provider/model/token/audit-id internals.
"""
import csv
import io

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable)

INK = colors.HexColor("#0B1220")
ACCENT = colors.HexColor("#0E9E74")
MUTE = colors.HexColor("#5b6b7b")
LINE = colors.HexColor("#d5dde5")

CSV_HEADERS = ["Strategy", "Scope", "Type", "Category", "Subcategory", "Check / Initiative", "Status",
               "Priority", "Impact", "Effort", "Owner", "Affected URL", "Recommended Action", "First Step",
               "Verification", "Confidence"]


def _styles():
    ss = getSampleStyleSheet()
    S = {
        "h1": ParagraphStyle("h1", parent=ss["Heading1"], fontSize=20, textColor=INK, spaceAfter=2, leading=24),
        "sub": ParagraphStyle("sub", parent=ss["Normal"], fontSize=8.5, textColor=MUTE, spaceAfter=10),
        "h2": ParagraphStyle("h2", parent=ss["Heading2"], fontSize=13, textColor=ACCENT, spaceBefore=12, spaceAfter=5),
        "h3": ParagraphStyle("h3", parent=ss["Heading3"], fontSize=10.5, textColor=INK, spaceBefore=6, spaceAfter=2),
        "body": ParagraphStyle("body", parent=ss["Normal"], fontSize=9, textColor=INK, leading=13, spaceAfter=3),
        "small": ParagraphStyle("small", parent=ss["Normal"], fontSize=8, textColor=MUTE, leading=11),
        "cell": ParagraphStyle("cell", parent=ss["Normal"], fontSize=7.6, textColor=INK, leading=10),
        "cellh": ParagraphStyle("cellh", parent=ss["Normal"], fontSize=7.6, textColor=colors.white, leading=10),
    }
    return S


def _by_id(strategy, ids):
    m = {it["initiative_id"]: it for it in strategy.get("initiatives", [])}
    return [m[i] for i in ids if i in m]


def _p(txt, S, k="cell"):
    return Paragraph((str(txt) if txt is not None else "").replace("&", "&amp;").replace("<", "&lt;"), S[k])


def build_pdf(doc):
    strat = doc.get("strategy") or {}
    S = _styles()
    buf = io.BytesIO()
    pdf = SimpleDocTemplate(buf, pagesize=A4, topMargin=16 * mm, bottomMargin=14 * mm,
                            leftMargin=15 * mm, rightMargin=15 * mm, title="OmniSearchIQ SEO Strategy")
    el = []
    ov = strat.get("overall", {})
    el.append(Paragraph(doc.get("name", "SEO Strategy"), S["h1"]))
    scope = strat.get("scope", "Existing Website")
    site = doc.get("website_domain") or "Not connected"
    el.append(Paragraph(f"OmniSearchIQ SEO Strategy &nbsp;&middot;&nbsp; Scope: {scope} &nbsp;&middot;&nbsp; "
                        f"Website: {site} &nbsp;&middot;&nbsp; Generated: {(doc.get('generated_at') or '')[:10]}", S["sub"]))
    el.append(HRFlowable(width="100%", color=LINE, spaceAfter=8))

    es = strat.get("executive_summary") or {}
    el.append(Paragraph("Executive summary", S["h2"]))
    for label, key in [("Current position", "current_position"), ("Biggest constraint", "biggest_constraint"),
                       ("Biggest opportunity", "biggest_opportunity"), ("Strategic focus", "strategic_focus"),
                       ("First priority", "first_priority"), ("90-day outcome", "ninety_day_outcome")]:
        if es.get(key):
            el.append(Paragraph(f"<b>{label}:</b> {es[key]}", S["body"]))

    sp = ov.get("search_presence_score")
    el.append(Paragraph("Search presence &amp; category scores", S["h2"]))
    el.append(Paragraph(f"<b>Search Presence:</b> {sp if sp is not None else 'Insufficient evidence'} "
                        f"({ov.get('score_label', '')}) &nbsp; Coverage {round((ov.get('analysis_coverage') or 0)*100)}% "
                        f"&nbsp; Confidence {ov.get('confidence', '')}", S["body"]))
    rows = [[_p("Dimension", S, "cellh"), _p("Score", S, "cellh"), _p("Status", S, "cellh"), _p("Coverage", S, "cellh")]]
    for c in strat.get("category_scores", []):
        rows.append([_p(c["category"], S), _p(c.get("score") if c.get("score") is not None else "-", S),
                     _p((c.get("score_status") or "").replace("_", " ").title(), S),
                     _p(f"{round((c.get('analysis_coverage') or 0)*100)}%", S)])
    t = Table(rows, colWidths=[70 * mm, 22 * mm, 45 * mm, 25 * mm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), INK), ("GRID", (0, 0), (-1, -1), 0.4, LINE),
                           ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 3),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    el.append(t)

    def _init_block(title, ids):
        items = _by_id(strat, ids)
        if not items:
            return
        el.append(Paragraph(title, S["h2"]))
        for it in items:
            el.append(Paragraph(f"<b>[{it['priority']}] {it['title']}</b> &nbsp; "
                                f"<font color='#5b6b7b'>{it['category']} &middot; {it.get('execution_type', '')} &middot; "
                                f"impact {it.get('impact', '')} &middot; effort {it.get('effort', '')} &middot; "
                                f"score {it.get('opportunity_score', '')}"
                                f"{' &middot; Quick win' if it.get('quick_win') else ''}"
                                f"{' &middot; Supported by multiple analyses' if it.get('supported_by_multiple') else ''}</font>", S["body"]))
            if it.get("first_step"):
                el.append(Paragraph(f"<b>First step:</b> {it['first_step']}", S["small"]))
            if it.get("acceptance_criteria"):
                el.append(Paragraph(f"<b>Acceptance:</b> {it['acceptance_criteria']}", S["small"]))
            el.append(Spacer(1, 3))

    _init_block("Top priorities", strat.get("top_priorities", []))
    _init_block("Quick wins", strat.get("quick_wins", []))

    pil = strat.get("pillars", [])
    if pil:
        el.append(Paragraph("Strategic pillars", S["h2"]))
        for p in pil:
            el.append(Paragraph(f"<b>{p.get('name')}</b> ({p.get('priority')}) - {p.get('objective')}", S["body"]))

    op = strat.get("off_page", {})
    if op:
        el.append(Paragraph("Off-page strategy", S["h2"]))
        el.append(Paragraph(f"<b>Readiness:</b> {(op.get('readiness_state') or '').replace('_',' ').title()}", S["body"]))
        for o in op.get("opportunities", [])[:6]:
            el.append(Paragraph(f"&middot; <b>{o.get('opportunity')}</b> - {o.get('recommended_asset')} "
                                f"<font color='#5b6b7b'>({o.get('priority')}, {o.get('effort')})</font>", S["small"]))

    # roadmap
    el.append(Paragraph("90-day roadmap", S["h2"]))
    for label, key in [("Days 1-30", "days_1_30"), ("Days 31-60", "days_31_60"), ("Days 61-90", "days_61_90")]:
        ids = strat.get("roadmap", {}).get(key, [])
        el.append(Paragraph(label, S["h3"]))
        for it in _by_id(strat, ids):
            el.append(Paragraph(f"&middot; [{it['priority']}] {it['title']} <font color='#5b6b7b'>({it['category']})</font>", S["small"]))
        if not ids:
            el.append(Paragraph("- Nothing scheduled.", S["small"]))

    # checklist summary
    cc = strat.get("checklist_counts", {})
    if cc:
        el.append(Paragraph("Master checklist summary", S["h2"]))
        el.append(Paragraph(" &nbsp; ".join(f"{k.replace('_',' ').title()}: <b>{v}</b>" for k, v in cc.items()), S["body"]))

    el.append(Spacer(1, 8))
    el.append(HRFlowable(width="100%", color=LINE, spaceAfter=6))
    el.append(Paragraph("Evidence sources: " + ", ".join(
        k.replace("_", " ").title() for k, v in (strat.get("source_availability") or {}).items() if v.get("included")), S["small"]))
    el.append(Paragraph("Data limitations: OmniSearchIQ does not fabricate search volume, keyword difficulty, rankings, "
                        "traffic, backlinks, referring domains, domain authority or AI-platform citations. Off-page link "
                        "metrics require external data.", S["small"]))
    pdf.build(el)
    return buf.getvalue()


def _init_rows(strat):
    out = []
    for it in strat.get("initiatives", []):
        out.append(["INITIATIVE", it.get("category"), it.get("execution_type"), it.get("title"),
                    it.get("priority"), it.get("impact"), it.get("effort"), it.get("owner_type"),
                    "; ".join(it.get("target_pages", [])[:3]), it.get("recommended_action"),
                    it.get("first_step"), it.get("verification_method"), it.get("confidence")])
    return out


def _check_rows(strat):
    out = []
    for c in strat.get("checklist", []):
        out.append(["CHECK", c.get("category"), c.get("subcategory"), c.get("check"), c.get("priority"),
                    c.get("impact"), c.get("effort"), c.get("owner"),
                    "; ".join(c.get("affected_pages", [])[:3]), c.get("recommended_action"),
                    c.get("first_step"), c.get("verification"), c.get("confidence"), c.get("status")])
    return out


def build_csv(doc):
    strat = doc.get("strategy") or {}
    name, scope = doc.get("name", "SEO Strategy"), strat.get("scope", "Existing Website")
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(CSV_HEADERS)
    for it in strat.get("initiatives", []):
        w.writerow([name, scope, "Initiative", it.get("category"), it.get("execution_type"), it.get("title"),
                    it.get("priority"), it.get("priority"), it.get("impact"), it.get("effort"), it.get("owner_type"),
                    "; ".join(it.get("target_pages", [])[:3]), it.get("recommended_action"), it.get("first_step"),
                    it.get("verification_method"), it.get("confidence")])
    for c in strat.get("checklist", []):
        w.writerow([name, scope, "Check", c.get("category"), c.get("subcategory"), c.get("check"),
                    c.get("status"), c.get("priority"), c.get("impact"), c.get("effort"), c.get("owner"),
                    "; ".join(c.get("affected_pages", [])[:3]), c.get("recommended_action"), c.get("first_step"),
                    c.get("verification"), c.get("confidence")])
    return buf.getvalue().encode("utf-8-sig")


def build_xlsx(doc):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    strat = doc.get("strategy") or {}
    wb = Workbook()
    head_fill = PatternFill("solid", fgColor="0B1220")
    head_font = Font(bold=True, color="FFFFFF", size=10)

    def _sheet(title, headers, rows):
        ws = wb.create_sheet(title[:31])
        ws.append(headers)
        for j, _ in enumerate(headers, 1):
            c = ws.cell(row=1, column=j)
            c.fill = head_fill; c.font = head_font; c.alignment = Alignment(vertical="center")
        for r in rows:
            ws.append(r)
        for j in range(1, len(headers) + 1):
            ws.column_dimensions[chr(64 + j) if j <= 26 else "A"].width = 26
        ws.freeze_panes = "A2"
        return ws

    wb.remove(wb.active)
    es = strat.get("executive_summary") or {}
    _sheet("Executive Summary", ["Field", "Detail"], [[k.replace("_", " ").title(), v] for k, v in es.items()])
    _sheet("Category Scores", ["Dimension", "Score", "Status", "Coverage", "Confidence"],
           [[c["category"], c.get("score"), c.get("score_status"), c.get("analysis_coverage"), c.get("confidence")]
            for c in strat.get("category_scores", [])])
    tp = _by_id(strat, strat.get("top_priorities", []))
    _sheet("Top Priorities", ["Title", "Category", "Priority", "Impact", "Effort", "Score", "First Step"],
           [[it["title"], it["category"], it["priority"], it.get("impact"), it.get("effort"),
             it.get("opportunity_score"), it.get("first_step")] for it in tp])
    qw = _by_id(strat, strat.get("quick_wins", []))
    _sheet("Quick Wins", ["Title", "Category", "Impact", "Effort", "First Step", "Verification"],
           [[it["title"], it["category"], it.get("impact"), it.get("effort"), it.get("first_step"),
             it.get("verification_method")] for it in qw])
    init_headers = ["Title", "Category", "Type", "Priority", "Impact", "Effort", "Score", "Owner",
                    "Objective", "First Step", "Acceptance Criteria", "Verification", "Evidence Sources", "Timing"]
    _sheet("Initiatives", init_headers,
           [[it["title"], it["category"], it.get("execution_type"), it["priority"], it.get("impact"), it.get("effort"),
             it.get("opportunity_score"), it.get("owner_type"), it.get("objective"), it.get("first_step"),
             it.get("acceptance_criteria"), it.get("verification_method"), ", ".join(it.get("evidence_sources", [])),
             it.get("timing")] for it in strat.get("initiatives", [])])
    rm = strat.get("roadmap", {})
    _sheet("90-Day Roadmap", ["Phase", "Title", "Category", "Priority", "Impact", "Effort"],
           [[ph, it["title"], it["category"], it["priority"], it.get("impact"), it.get("effort")]
            for ph, key in [("Days 1-30", "days_1_30"), ("Days 31-60", "days_31_60"), ("Days 61-90", "days_61_90")]
            for it in _by_id(strat, rm.get(key, []))])
    _sheet("Master Checklist", ["Check", "Category", "Subcategory", "Status", "Priority", "Impact", "Effort",
                                "Owner", "Recommended Action", "First Step", "Verification", "Confidence"],
           [[c.get("check"), c.get("category"), c.get("subcategory"), c.get("status"), c.get("priority"),
             c.get("impact"), c.get("effort"), c.get("owner"), c.get("recommended_action"), c.get("first_step"),
             c.get("verification"), c.get("confidence")] for c in strat.get("checklist", [])])
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()
