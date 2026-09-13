"""Deep contextual extraction for OmniSearchIQ (Batch 1).

Turns raw crawled HTML into a per-page Knowledge Profile that captures QUALITY
and CONTEXT, not mere presence: main-content vs boilerplate, page purpose,
question/answer blocks + answer quality, factual claims (first vs third party),
entities + relationships, and content signals. Deterministic, no LLM.
"""
import re
from collections import Counter
from bs4 import BeautifulSoup

STOPQ = {"what", "which", "does", "your", "with", "that", "this", "these", "there",
         "about", "into", "from", "have", "will", "when", "where", "how", "why", "who",
         "the", "and", "for", "are", "you", "our"}
FIRST_PARTY = re.compile(r"\b(we|we're|weve|we've|our|ours|us)\b", re.I)
NUM_CLAIM = re.compile(
    r"(\d{1,3}(?:,\d{3})*(?:\.\d+)?\s?%|\b(?:19|20)\d{2}\b|[₹$€£]\s?\d[\d,]*|"
    r"\b\d+\+?\s+(?:years|year|centers|centres|clients|offices|locations|seats|desks|"
    r"customers|projects|cities|sq\.?\s?ft|square\s?feet|members|companies|startups)\b)", re.I)
CTA_RE = re.compile(r"\b(book (a )?(tour|now|demo)|enquire|enquiry|get (a )?(quote|started)|"
                    r"contact us|call now|request (a )?(quote|callback|demo)|schedule|sign ?up|"
                    r"buy now|subscribe|apply now|reserve|get in touch)\b", re.I)
PRICE_RE = re.compile(r"([₹$€£]\s?\d|\bper\s+(month|desk|seat|day|hour)\b|\bpricing\b|\bstarting (at|from)\b|\bplans?\b)", re.I)
GENERIC_RE = re.compile(r"^(in today'?s?|in the modern|businesses today|modern businesses|"
                        r"nowadays|these days|are you looking|looking for|every business|"
                        r"in this (article|blog|post)|we all know|it is no secret)", re.I)
QSTART = re.compile(r"^(what|how|why|who|when|where|which|can|does|do|is|are|should)\b", re.I)
VERB_RE = re.compile(r"\b(is|are|was|were|be|been|has|have|had|can|could|will|would|should|"
                     r"offers?|provides?|helps?|includes?|means?|refers?|allows?|needs?|makes?|"
                     r"works?|walks?|explains?|gives?|takes?|comes?|becomes?|enables?|delivers?|"
                     r"requires?|supports?|covers?|creates?|use[sd]?)\b", re.I)


def _is_navlike(sent):
    """True for menu/link runs: many Title-Case tokens and no real verb."""
    words = sent.split()
    if len(words) < 5:
        return False
    tc = sum(1 for w in words if w[:1].isupper())
    return (tc / len(words)) > 0.6 and not VERB_RE.search(sent)


def _clean_text(main_text):
    return " ".join(s for s in re.split(r"(?<=[.!?])\s", main_text) if s and not _is_navlike(s))


def site_boilerplate(token_lists, n=6, thresh=0.4):
    """Word n-grams that repeat across many pages = template/menu/footer chrome."""
    c = Counter()
    N = max(1, len(token_lists))
    for toks in token_lists:
        for g in {tuple(toks[i:i + n]) for i in range(len(toks) - n + 1)}:
            c[g] += 1
    floor = max(2, int(thresh * N))
    return {g for g, cnt in c.items() if cnt >= floor}


def strip_boilerplate(text, boiler, n=6):
    if not boiler:
        return text
    toks = text.split()
    covered = [False] * len(toks)
    for i in range(len(toks) - n + 1):
        if tuple(toks[i:i + n]) in boiler:
            for j in range(i, i + n):
                covered[j] = True
    return " ".join(t for t, c in zip(toks, covered) if not c)


def _soup(html):
    return BeautifulSoup(html or "", "html.parser")


def extract_main_content(html):
    """Return (main_text, boilerplate_text, main_node). Strips nav/header/footer/
    aside/forms and common chrome so template content cannot dominate analysis."""
    soup = _soup(html)
    for t in soup(["script", "style", "noscript", "svg", "template"]):
        t.decompose()
    boiler = []
    for sel in ["nav", "header", "footer", "aside", "form"]:
        for el in soup.find_all(sel):
            boiler.append(el.get_text(" ", strip=True))
            el.decompose()
    chrome = re.compile(r"(^|\s|-)(nav|menu|footer|header|cookie|sidebar|breadcrumb|"
                        r"topbar|site-header|site-footer|widget|social)(\s|-|$)", re.I)
    for el in soup.find_all(attrs={"class": chrome}):
        boiler.append(el.get_text(" ", strip=True))
        el.decompose()
    for el in soup.find_all(attrs={"id": chrome}):
        boiler.append(el.get_text(" ", strip=True))
        el.decompose()
    main = soup.find("main") or soup.find("article") or soup.find(attrs={"role": "main"})
    if main is None:
        # pick the paragraph-dense block (real content column), not nav/menus
        best, best_len = None, 0
        for el in soup.find_all(["section", "div"]):
            ps = el.find_all("p")
            plen = sum(len(p.get_text(" ", strip=True)) for p in ps)
            link_len = sum(len(a.get_text(" ", strip=True)) for a in el.find_all("a"))
            score = plen - link_len  # penalise link-dense (menu/footer) blocks
            if plen >= 200 and score > best_len:
                best_len, best = score, el
        main = best or soup.body or soup
    main_text = re.sub(r"\s+", " ", main.get_text(" ", strip=True)) if main else ""
    return main_text, " ".join(b for b in boiler if b), main


def extract_qa(main, soup=None):
    qa = []
    seen = set()

    def _push(q, a):
        q = (q or "").strip()[:160]
        if not q or q.lower() in seen:
            return
        seen.add(q.lower())
        qa.append({"question": q, "answer": re.sub(r"\s+", " ", a or "").strip()})

    # 1) heading-based Q&A (in main content)
    for h in (main.find_all(["h2", "h3", "h4"]) if main else []):
        txt = h.get_text(" ", strip=True)
        if txt and (txt.rstrip().endswith("?") or QSTART.match(txt)):
            ans = []
            for sib in h.find_next_siblings():
                if getattr(sib, "name", None) in ("h1", "h2", "h3", "h4"):
                    break
                if getattr(sib, "name", None) in ("p", "ul", "ol", "div", "table"):
                    ans.append(sib.get_text(" ", strip=True))
                if len(" ".join(ans)) > 500:
                    break
            _push(txt, " ".join(ans))

    # 2) accordion / details / dt-dd FAQs (scan whole document)
    root = soup or main
    if root:
        for d in root.find_all("details"):
            s = d.find("summary")
            if s:
                q = s.get_text(" ", strip=True)
                a = d.get_text(" ", strip=True).replace(q, "", 1)
                if q.rstrip().endswith("?") or QSTART.match(q):
                    _push(q, a)
        for dt in root.find_all("dt"):
            q = dt.get_text(" ", strip=True)
            dd = dt.find_next_sibling("dd")
            if q and (q.rstrip().endswith("?") or QSTART.match(q)):
                _push(q, dd.get_text(" ", strip=True) if dd else "")
        # class-based accordions (faq/accordion/question)
        for el in root.find_all(attrs={"class": re.compile(r"(faq|accordion|question|toggle)", re.I)}):
            q = el.get_text(" ", strip=True)
            m = re.match(r"(.{6,160}?\?)\s*(.*)", q)
            if m and len(qa) < 15:
                _push(m.group(1), m.group(2)[:500])
    return qa[:15]


def answer_quality(question, answer):
    """Grade a direct answer: directness, completeness, clarity, standalone."""
    if not answer:
        return {"score": 0, "level": "Missing", "issues": ["No answer text follows this question."],
                "answer_preview": ""}
    a = answer.strip()
    words = a.split()
    sents = re.split(r"(?<=[.!?])\s", a)
    first = sents[0] if sents else a
    issues, score = [], 100
    subj = [w for w in re.findall(r"[a-z]{4,}", question.lower()) if w not in STOPQ][:3]
    if subj and not any(s in first.lower() for s in subj):
        issues.append("Answer does not restate the subject up front (weak standalone answer)")
        score -= 25
    if len(words) < 12:
        issues.append("Answer is very short and may be incomplete")
        score -= 20
    if len(first.split()) > 45:
        issues.append("First sentence is long — lead with a concise, direct answer")
        score -= 10
    if GENERIC_RE.match(a):
        issues.append("Starts with a marketing lead-in instead of the answer")
        score -= 20
    if re.match(r"^(it|this|they|these|that)\b", a, re.I):
        issues.append("Answer is not self-contained (opens with a pronoun)")
        score -= 15
    score = max(0, score)
    level = "High" if score >= 75 else "Medium" if score >= 50 else "Low"
    return {"score": score, "level": level, "issues": issues, "answer_preview": a[:200]}


def _claim_type(sent):
    s = sent.lower()
    if "%" in sent:
        return "percentage"
    if re.search(r"[₹$€£]\s?\d|\bpricing\b|\bper (month|desk|seat)\b", s):
        return "pricing"
    if re.search(r"\b(19|20)\d{2}\b", sent):
        return "date/year"
    if re.search(r"\b(certified|iso|award|accredit)", s):
        return "certification"
    if re.search(r"\b(years|clients|customers|centers|centres|locations|seats|desks|projects|members)\b", s):
        return "capacity/scale"
    return "statistic"


def extract_claims(main_text):
    claims = []
    for sent in re.split(r"(?<=[.!?])\s", main_text)[:500]:
        if NUM_CLAIM.search(sent):
            fp = bool(FIRST_PARTY.search(sent))
            claims.append({"text": sent.strip()[:220],
                           "party": "first-party" if fp else "third-party",
                           "type": _claim_type(sent)})
    return claims[:25]


def extract_entities(title, h1, main_text):
    """Proper-noun phrases + lightweight relationship edges."""
    src = f"{title}. {h1}. {main_text[:4000]}"
    ents = Counter()
    for m in re.findall(r"\b([A-Z][a-zA-Z0-9&]+(?:\s+[A-Z][a-zA-Z0-9&]+){0,3})\b", src):
        w = m.strip()
        if len(w) > 2 and w.lower() not in ("the", "this", "we", "our"):
            ents[w] += 1
    entities = [e for e, _ in ents.most_common(12)]
    rels = []
    for pat, rel in ((r"([A-Z][\w &]+?)\s+(?:offers?|provides?|delivers?)\s+([a-z][\w ]+)", "offers"),
                     (r"([A-Z][\w &]+?)\s+in\s+([A-Z][\w ]+)", "located in"),
                     (r"([A-Z][\w &]+?)\s+for\s+([a-z][\w ]+)", "suited for")):
        for a, b in re.findall(pat, main_text[:4000]):
            if a.strip() and b.strip():
                rels.append({"subject": a.strip()[:40], "relation": rel, "object": b.strip()[:40]})
            if len(rels) >= 8:
                break
    return entities, rels[:8]


def page_purpose(ptype, intent, has_form, has_pricing, has_cta, qa_count):
    prim = "Inform"
    if ptype == "Homepage":
        prim = "Brand / Navigate"
    elif ptype in ("Service", "Service + Location", "Product"):
        prim = "Lead Generation" if (has_form or has_cta) else "Sell"
    elif ptype == "Location":
        prim = "Local Discovery"
    elif ptype == "Comparison":
        prim = "Compare"
    elif ptype in ("Guide", "Article", "List", "Case Study"):
        prim = "Educate" if intent == "Informational" else "Explain"
    elif ptype == "FAQ":
        prim = "Answer Questions"
    elif ptype == "About":
        prim = "Brand / About"
    elif ptype == "Contact":
        prim = "Convert"
    sec = None
    if has_cta and prim not in ("Lead Generation", "Convert", "Sell"):
        sec = "Convert"
    elif qa_count >= 2 and prim != "Answer Questions":
        sec = "Answer Questions"
    elif has_pricing and prim not in ("Sell", "Lead Generation"):
        sec = "Sell"
    return prim, sec


def build_knowledge_profile(snapshot, ptype, intent, boiler=None):
    """Full contextual profile for one page from its raw HTML snapshot."""
    html = snapshot.get("html") or ""
    title = snapshot.get("title") or ""
    headings = snapshot.get("headings") or {}
    h1 = (headings.get("h1") or [""])[0]
    main_text, boiler_txt, main = extract_main_content(html)
    full_soup = _soup(html)
    if len(main_text) < 40:  # extraction failed → fall back to visible text
        main_text = (snapshot.get("visible_text") or "")[:8000]
        main = full_soup.body
    raw_main = main_text
    main_text = strip_boilerplate(_clean_text(main_text), boiler)
    qa = extract_qa(main, full_soup)
    graded = [{"question": q["question"], **answer_quality(q["question"], q["answer"])} for q in qa]
    answered = [g for g in graded if g["level"] in ("High", "Medium")]
    claims = extract_claims(main_text)
    entities, rels = extract_entities(title, h1, main_text)
    has_form = bool(_soup(html).find("form"))
    has_cta = bool(CTA_RE.search(main_text + " " + boiler_txt))
    has_pricing = bool(PRICE_RE.search(main_text))
    lists = len((main.find_all(["ul", "ol"]) if main else []))
    tables = len((main.find_all("table") if main else []))
    purpose, purpose2 = page_purpose(ptype, intent, has_form, has_pricing, has_cta, len(qa))

    sents = re.split(r"(?<=[.!?])\s", main_text)
    generic = sum(1 for s in sents if GENERIC_RE.match(s.strip()))
    generic_ratio = round(100 * generic / max(1, len(sents)))
    num_claims = len(claims)
    fp_claims = sum(1 for c in claims if c["party"] == "first-party")
    tp_unsourced = sum(1 for c in claims if c["party"] == "third-party")
    # unique-value signal: concrete detail vs generic filler
    unique_value = max(0, min(100, 30 + num_claims * 6 + len(entities) * 2 + lists * 4 +
                              tables * 8 + len(answered) * 6 - generic_ratio))
    main_wc = len(main_text.split())
    total_wc = snapshot.get("word_count") or main_wc or 1
    main_ratio = round(100 * main_wc / max(1, total_wc))
    extraction_conf = "High" if main_wc >= 120 and main_ratio >= 30 else "Medium" if main_wc >= 40 else "Low"
    # template dominance: fraction of raw content removed as sitewide boilerplate
    raw_wc = len(raw_main.split()) or 1
    template_ratio = round(100 * max(0, raw_wc - main_wc) / raw_wc)

    aeo_q = 0
    if qa:
        aeo_q = round(sum(g["score"] for g in graded) / len(graded))
    return {
        "page_type": ptype, "intent": intent, "purpose": purpose, "purpose_secondary": purpose2,
        "main_word_count": main_wc, "main_content_ratio": main_ratio, "template_ratio": template_ratio,
        "main_text": main_text[:6000],
        "questions": [g["question"] for g in graded][:12],
        "answers": graded[:12],
        "answered_count": len(answered), "question_count": len(qa),
        "aeo_answer_quality": aeo_q,
        "claims": claims, "first_party_claims": fp_claims, "third_party_unsourced": tp_unsourced,
        "entities": entities, "entity_relationships": rels,
        "lists": lists, "tables": tables,
        "has_form": has_form, "has_cta": has_cta, "has_pricing": has_pricing,
        "generic_ratio": generic_ratio, "unique_value": unique_value,
        "extraction_confidence": extraction_conf,
    }
