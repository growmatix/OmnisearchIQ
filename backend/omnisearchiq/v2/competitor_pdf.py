"""Step 3A.1 add-on — server-generated Competitor Comparison brief (PDF).

Deterministic render of the already-persisted comparison-first data. No AI, no
network. Built for handing to writers / stakeholders.
"""
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
                                HRFlowable, KeepTogether)

INK = colors.HexColor("#0B1120")
ACCENT = colors.HexColor("#0F9D6E")
MUTED = colors.HexColor("#64748B")
GREEN = colors.HexColor("#0F9D6E")
AMBER = colors.HexColor("#B45309")
ROSE = colors.HexColor("#BE123C")
LINE = colors.HexColor("#E2E8F0")

VERDICT_TXT = {"PRIMARY_STRONGER": "Your site stronger", "COMPETITOR_STRONGER": "Competitor stronger",
               "COMPARABLE": "Comparable", "MIXED": "Mixed", "INSUFFICIENT_EVIDENCE": "Insufficient evidence"}
CAT_LABEL = {"SERVICE_PRODUCT": "Service / Product", "TOPIC_COVERAGE": "Topic Coverage",
             "CONTENT_ARCHITECTURE": "Content Architecture", "SEARCH_JOURNEY": "Search Journey",
             "AEO": "AEO", "GEO": "GEO", "SCHEMA": "Schema", "COMPETITIVE_STRENGTH": "Your Strength",
             "CONTENT_GAP": "Content Gap"}


def _styles():
    ss = getSampleStyleSheet()
    styles = {
        "h1": ParagraphStyle("h1", parent=ss["Title"], fontName="Helvetica-Bold", fontSize=20,
                             textColor=INK, spaceAfter=2, alignment=TA_LEFT),
        "sub": ParagraphStyle("sub", parent=ss["Normal"], fontSize=9, textColor=MUTED, spaceAfter=10),
        "h2": ParagraphStyle("h2", parent=ss["Heading2"], fontName="Helvetica-Bold", fontSize=13,
                             textColor=INK, spaceBefore=12, spaceAfter=6),
        "h3": ParagraphStyle("h3", parent=ss["Heading3"], fontName="Helvetica-Bold", fontSize=10.5,
                             textColor=INK, spaceBefore=6, spaceAfter=2),
        "body": ParagraphStyle("body", parent=ss["Normal"], fontSize=9.5, textColor=INK, leading=13, spaceAfter=3),
        "small": ParagraphStyle("small", parent=ss["Normal"], fontSize=8, textColor=MUTED, leading=11),
        "cell": ParagraphStyle("cell", parent=ss["Normal"], fontSize=8, textColor=INK, leading=10.5),
        "cellb": ParagraphStyle("cellb", parent=ss["Normal"], fontSize=8, textColor=INK, leading=10.5, fontName="Helvetica-Bold"),
        "li": ParagraphStyle("li", parent=ss["Normal"], fontSize=9, textColor=INK, leading=12, leftIndent=8, spaceAfter=1),
    }
    return styles


def _p(text, style):
    return Paragraph((text or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"), style)


def build_pdf(doc: dict) -> bytes:
    S = _styles()
    c = doc.get("comparison") or {}
    ov = c.get("overview") or {}
    domains = [p["domain"] for p in (doc.get("competitor_profiles") or [])]
    primary = doc.get("website_domain") or "Your website"
    cols = [primary] + domains

    buf = BytesIO()
    pdf = SimpleDocTemplate(buf, pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm,
                            topMargin=14 * mm, bottomMargin=14 * mm,
                            title=f"Competitor Comparison Brief - {doc.get('name','')}")
    el = []

    # --- Header ---
    el.append(_p(doc.get("name") or "Competitor Comparison Brief", S["h1"]))
    el.append(_p(f"OmniSearchIQ Competitor Research  ·  {primary} vs {', '.join(domains)}  ·  "
                 f"Comparison confidence: {ov.get('comparison_confidence','-')}", S["sub"]))
    el.append(HRFlowable(width="100%", thickness=1, color=LINE, spaceAfter=8))

    el.append(_p("How you compare", S["h2"]))
    el.append(_p(ov.get("position_summary", ""), S["body"]))

    # --- Coverage note ---
    cc = c.get("crawl_completion") or {}
    if cc:
        parts = [f"{d}: {(cc.get(d) or {}).get('detail','')}" for d in cols if cc.get(d)]
        el.append(_p("Coverage: crawl completion is separate from comparison confidence. Findings describe the "
                     "analyzed pages only, not the entire site. " + "  ".join(parts), S["small"]))
    el.append(Spacer(1, 6))

    # --- Findings / strengths / gaps ---
    for title, items, clr in (("Key findings", ov.get("key_findings"), INK),
                              ("Your competitive strengths", ov.get("strengths"), GREEN),
                              ("Top gaps to close", ov.get("top_gaps"), AMBER)):
        if items:
            el.append(_p(title, S["h3"]))
            for it in items:
                el.append(_p(f"•  {it}", ParagraphStyle("x", parent=S["li"], textColor=clr)))
            el.append(Spacer(1, 3))

    # --- Snapshot table ---
    snap = c.get("snapshot") or []
    snap_rows = [r for r in snap if r.get("group") != "schema"]
    if snap_rows:
        el.append(_p("Website snapshot (analyzed pages)", S["h2"]))
        data = [[_p("Metric", S["cellb"])] + [_p(d, S["cellb"]) for d in cols]]
        for r in snap_rows[:16]:
            vals = r.get("values") or {}
            cells = [_p(r.get("metric", ""), S["cell"])]
            for d in cols:
                v = vals.get(d)
                txt = ("Yes" if v else "No") if r.get("kind") == "bool" else str(v if v is not None else 0)
                cells.append(_p(txt, S["cell"]))
            data.append(cells)
        w0 = 62 * mm
        wc = (A4[0] - 32 * mm - w0) / max(1, len(cols))
        t = Table(data, colWidths=[w0] + [wc] * len(cols), repeatRows=1)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F1F5F9")),
            ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        el.append(t)
        el.append(Spacer(1, 6))

    # --- Comparison dimensions ---
    dims = c.get("comparison_dimensions") or []
    if dims:
        el.append(_p("Side-by-side comparison", S["h2"]))
        for d in dims:
            block = [
                _p(f"[{CAT_LABEL.get(d.get('category'), d.get('category',''))}]  {d.get('dimension','')}", S["h3"]),
            ]
            # site rows table
            rows = [[_p("Your website", S["cellb"]), _p(d.get("my_site", {}).get("state", ""), S["cell"]),
                     _p(d.get("my_site", {}).get("summary", ""), S["cell"])]]
            for cm in d.get("competitors", []):
                rows.append([_p(cm.get("domain", ""), S["cellb"]), _p(cm.get("state", ""), S["cell"]),
                             _p(cm.get("summary", ""), S["cell"])])
            t = Table(rows, colWidths=[34 * mm, 24 * mm, A4[0] - 32 * mm - 58 * mm])
            t.setStyle(TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LINEBELOW", (0, 0), (-1, -1), 0.3, LINE),
                ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]))
            block.append(t)
            vclr = {"PRIMARY_STRONGER": GREEN, "COMPETITOR_STRONGER": ROSE}.get(d.get("verdict_state"), INK)
            block.append(_p(f"<b>Verdict ({VERDICT_TXT.get(d.get('verdict_state'), d.get('verdict_state',''))}):</b> {d.get('verdict','')}",
                            ParagraphStyle("v", parent=S["body"], textColor=vclr, spaceBefore=3)))
            if d.get("why"):
                block.append(_p(f"<b>Why:</b> {d.get('why')}", S["small"]))
            if d.get("recommended_action"):
                block.append(_p(f"<b>Recommended action:</b> {d.get('recommended_action')}",
                                ParagraphStyle("a", parent=S["small"], textColor=ACCENT)))
            block.append(Spacer(1, 6))
            el.append(KeepTogether(block))

    # --- Opportunities ---
    opps = c.get("opportunities") or []
    if opps:
        el.append(_p("Recommended actions", S["h2"]))
        for o in opps:
            qw = " · QUICK WIN" if o.get("quick_win") else ""
            head = f"[{o.get('priority','')}{qw}]  {o.get('title','')}  (score {o.get('opportunity_score','-')})"
            el.append(_p(head, ParagraphStyle("oh", parent=S["h3"],
                                              textColor=(ACCENT if o.get("quick_win") else INK))))
            el.append(_p(f"<b>Evidence:</b> {o.get('evidence','')}", S["small"]))
            if o.get("first_step"):
                el.append(_p(f"<b>First step:</b> {o.get('first_step')}", S["small"]))
            if o.get("expected_impact"):
                el.append(_p(f"<b>Expected impact:</b> {o.get('expected_impact')}", S["small"]))
            el.append(_p(f"{('Differentiation' if o.get('differentiation')=='DIFFERENTIATION' else 'Catch-up')}"
                         f"  ·  Effort {o.get('effort','-')}  ·  {o.get('competitor_consensus','')}", S["small"]))
            el.append(Spacer(1, 4))

    # --- Schema note ---
    if c.get("schema_comparison_note"):
        el.append(_p("Schema (factual)", S["h2"]))
        el.append(_p(c.get("schema_comparison_note"), S["body"]))
        el.append(_p("Structured-data presence is factual only. It does not guarantee rankings, rich results or "
                     "AI citations.", S["small"]))

    el.append(Spacer(1, 8))
    el.append(HRFlowable(width="100%", thickness=0.5, color=LINE))
    el.append(_p("Generated by OmniSearchIQ. Based on public website content and structure only. No traffic, "
                 "ranking or search-volume estimates are used or invented.", S["small"]))

    pdf.build(el)
    return buf.getvalue()
