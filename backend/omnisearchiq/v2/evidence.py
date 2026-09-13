"""Batch 2 — deep evidence extractors (V2, facts only, no AI, no scoring).

Every extractor preserves EVIDENCE, LOCATION/CONTEXT, PROVENANCE and (where
relationships exist) the supporting text — so a later reasoning layer can judge
quality. Provenance is one of: main_content | navigation | footer | template |
schema | metadata. Main-content evidence is never merged with sitewide/template
evidence. Nothing here decides truth, authority or quality.
"""
import re
from collections import Counter, defaultdict

_WS = re.compile(r"\s+")

_QSTART = re.compile(r"^(what|how|why|who|when|where|which|can|does|do|is|are|should|will|are there|do i|can i)\b", re.I)
_NUM = re.compile(
    r"(\d{1,3}(?:,\d{3})*(?:\.\d+)?\s?%"                      # percentage
    r"|[₹$€£]\s?\d[\d,]*(?:\.\d+)?"                            # currency
    r"|\b(?:19|20)\d{2}\b"                                     # year
    r"|\b\d+\+?\s+(?:years?|centres?|centers?|clients?|offices?|locations?|seats?|desks?|"
    r"customers?|projects?|cities?|members?|companies|startups|sq\.?\s?ft|square\s?feet|employees|"
    r"professionals|teams?|floors?|meeting rooms?)\b"          # quantity
    r"|\b\d+(?:\.\d+)?\s?(?:x|times)\b)", re.I)
_CTA = re.compile(r"\b(book(?:\s+a)?(?:\s+(?:tour|now|demo|visit|space))?|enquire|enquiry|"
                  r"get(?:\s+a)?(?:\s+(?:quote|started|in touch))?|contact(?:\s+us)?|call(?:\s+now)?|"
                  r"request(?:\s+a)?(?:\s+(?:quote|callback|demo|tour))?|schedule(?:\s+a)?(?:\s+(?:tour|visit|call))?|"
                  r"sign\s?up|buy(?:\s+now)?|subscribe|apply(?:\s+now)?|reserve|"
                  r"start(?:\s+free)?|view\s+(?:more|all|pricing)|explore|discover(?:\s+more)?)\b", re.I)
_PRICE = re.compile(r"([₹$€£]\s?\d|\bper\s+(?:month|desk|seat|day|hour|person)\b|\bpricing\b|"
                    r"\bstarting\s+(?:at|from)\b|\bplans?\b|\bpackages?\b|\bquote\b)", re.I)
_TRANSPORT = re.compile(r"\b(metro(?:\s+station)?|railway|bus\s+stop|airport|expressway|highway|"
                        r"flyover|station|sector\s+\d+|landmark|walking\s+distance)\b", re.I)
_LANDMARK = re.compile(r"\b(place|road|street|marg|nagar|vihar|chowk|circle|stadium|house|bhawan|"
                       r"bhavan|tower|building|market|park|expressway|phase|block|colony|enclave|"
                       r"sector|square|complex|plaza|mall)\b", re.I)
_ADDRESS = re.compile(
    r"([A-Z0-9][\w .,#&/'()\-]{8,140}?[-,\s](?:[A-Za-z]{2,}[- ]?)?\d{6})\b")
_GENERIC_AUTHOR = re.compile(r"(admin|administrator|editor|webmaster|\bteam\b|\bstaff\b|\buser\b|\bguest\b)", re.I)
_STOP_ENTITY = {"the", "and", "for", "with", "your", "our", "you", "we", "this", "that", "these",
                "from", "into", "about", "more", "view", "read", "learn", "get", "all", "why",
                "how", "what", "who", "when", "where", "home", "menu", "click", "here", "new",
                "best", "top", "book", "now", "contact", "us", "a", "an", "of", "in", "on", "at",
                "to", "is", "are", "coworking", "office", "space", "spaces", "solutions"}
_REL_VERBS = re.compile(r"\b(offers?|provides?|includes?|features?|located\s+(?:in|at)|available\s+(?:in|at|across)|"
                        r"serves?|operates?|works?\s+for|based\s+in|specialis?e[sd]?\s+in|delivers?)\b", re.I)


def _norm(t):
    return _WS.sub(" ", (t or "")).strip()


def _sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text or "") if s.strip()]


def _title_phrases(text):
    """Multi-word Title Case phrases (candidate proper nouns) from text."""
    out = []
    for m in re.finditer(r"\b([A-Z][a-zA-Z0-9&.\-]+(?:\s+(?:of|in|at|for|and|&|the)?\s*[A-Z][a-zA-Z0-9&.\-]+){1,4})\b", text or ""):
        out.append(_norm(m.group(1)))
    return out


# ---------------------------------------------------------------- Q & A
def extract_questions(main_node, schema, blocks):
    """Detect questions + associated answers with explicit/inferred flag."""
    qa = []
    seen = set()

    def _push(q, a, assoc, prov, level=None, block_type=None, proximity=None, conf="Medium"):
        q = _norm(q)[:220]
        if not q or q.lower() in seen or not q.endswith("?") and not _QSTART.match(q):
            if not q or q.lower() in seen:
                return
        seen.add(q.lower())
        qa.append({
            "question": q, "answer": _norm(a)[:1200] if a else None,
            "answer_present": bool(a and _norm(a)), "association": assoc,
            "provenance": prov, "heading_level": level, "block_type": block_type,
            "proximity_words": proximity, "confidence": conf,
        })

    # 1) FAQPage schema mainEntity → explicit, provenance schema
    for sc in schema:
        if (sc.get("type") == "FAQPage" or sc.get("type") == "QAPage"):
            me = (sc.get("properties") or {}).get("mainEntity") or []
            me = me if isinstance(me, list) else [me]
            for item in me:
                if isinstance(item, dict) and item.get("name"):
                    ans = item.get("acceptedAnswer") or {}
                    atext = ans.get("text") if isinstance(ans, dict) else None
                    _push(item["name"], atext, "explicit", "schema", conf="High")

    if main_node is None:
        return qa

    # 2) <details>/<summary> and <dt>/<dd> → explicit
    for det in main_node.find_all("details"):
        summ = det.find("summary")
        if summ:
            body = _norm(det.get_text(" ")).replace(_norm(summ.get_text(" ")), "", 1)
            _push(summ.get_text(" "), body, "explicit", "main_content", conf="High")
    for dt in main_node.find_all("dt"):
        dd = dt.find_next_sibling("dd")
        _push(dt.get_text(" "), dd.get_text(" ") if dd else None, "explicit", "main_content", conf="High")

    # 3) heading-style questions → answer inferred from following block (flagged inferred)
    for h in main_node.find_all(["h2", "h3", "h4"]):
        htext = _norm(h.get_text(" "))
        if not htext:
            continue
        is_q = htext.endswith("?") or bool(_QSTART.match(htext))
        if not is_q:
            continue
        # gather following text until next heading
        parts, dist = [], 0
        for sib in h.next_elements:
            nm = getattr(sib, "name", None)
            if nm in ("h1", "h2", "h3", "h4") and sib is not h:
                break
            if nm in ("p", "li", "blockquote"):
                t = _norm(sib.get_text(" "))
                if t:
                    parts.append(t)
                    dist += len(t.split())
            if dist > 120:
                break
        ans = " ".join(parts) if parts else None
        _push(htext, ans, "inferred" if ans else "none", "main_content",
              level=int(h.name[1]), block_type="heading",
              proximity=dist if ans else None,
              conf="Medium" if ans else "Low")
    return qa[:60]


# ---------------------------------------------------------------- Claims
def extract_claims(main_node, blocks):
    claims = []
    if main_node is None:
        return claims
    block_lookup = [(b.get("heading"), b.get("text", "")) for b in blocks]
    for sent in _sentences(_norm(main_node.get_text(" "))):
        matches = list(_NUM.finditer(sent))
        if not matches:
            continue
        nums = [m.group(0) for m in matches]
        ctypes = []
        for n in nums:
            if "%" in n:
                ctypes.append("percentage")
            elif re.match(r"^[₹$€£]", n.strip()):
                ctypes.append("price")
            elif re.match(r"^(19|20)\d{2}$", n.strip()):
                ctypes.append("date")
            else:
                ctypes.append("quantity")
        # nearest block heading whose text contains the sentence start
        block_heading = None
        for hd, txt in block_lookup:
            if sent[:40] and sent[:40] in txt:
                block_heading = hd
                break
        entities = [p for p in _title_phrases(sent) if p.lower() not in _STOP_ENTITY][:5]
        claims.append({
            "claim": sent[:400], "claim_types": sorted(set(ctypes)),
            "numbers": nums[:8], "block_heading": block_heading,
            "entities_involved": entities, "provenance": "main_content",
            "confidence": "High" if len(nums) >= 1 and len(sent.split()) >= 6 else "Medium",
        })
    return claims[:80]


# ---------------------------------------------------------------- Sources
def extract_sources(main_node, external_links, site_host):
    sources = []
    if main_node is not None:
        for a in main_node.find_all("a", href=True):
            href = a["href"].strip()
            if not href.startswith("http"):
                continue
            host = re.sub(r"^www\.", "", (re.split(r"/+", href)[1] if "//" in href else "")).lower()
            if not host:
                continue
            is_first = host.endswith(site_host) or site_host in host
            parent = a.find_parent(["p", "li", "blockquote", "figcaption"])
            ctx = _norm(parent.get_text(" "))[:280] if parent else None
            sources.append({
                "url": href, "anchor": _norm(a.get_text(" "))[:160], "host": host,
                "location": "main_content",
                "party_candidate": "first_party" if is_first else "external",
                "context": ctx, "confidence": "High" if ctx else "Medium",
            })
    for cite in (main_node.find_all(["cite", "blockquote"]) if main_node else []):
        t = _norm(cite.get_text(" "))
        if t:
            sources.append({"url": cite.get("cite"), "anchor": t[:160], "host": None,
                            "location": "main_content", "party_candidate": "citation",
                            "context": None, "confidence": "Medium"})
    # dedupe by url+anchor
    seen, out = set(), []
    for s in sources:
        k = (s["url"], s["anchor"])
        if k in seen:
            continue
        seen.add(k)
        out.append(s)
    return out[:60]


# ---------------------------------------------------------------- Authorship
def extract_authors(doc, main_node, schema):
    authors = []

    def _add(name, role=None, org=None, page=None, bio=None, dates=None, rel=None, ev=None, prov="schema"):
        name = _norm(name)
        if not name:
            return
        authors.append({
            "name": name, "is_generic": bool(_GENERIC_AUTHOR.search(name)),
            "role": role, "organization": org, "author_page": page, "bio": (bio or "")[:600] or None,
            "dates": dates, "schema_relationship": rel, "visible_evidence": (ev or "")[:200] or None,
            "provenance": prov,
        })

    for sc in schema:
        t = sc.get("type"); props = sc.get("properties") or {}
        if t in ("Article", "BlogPosting", "NewsArticle", "WebPage"):
            au = props.get("author")
            for a in (au if isinstance(au, list) else [au]):
                if isinstance(a, dict):
                    _add(a.get("name"), role=a.get("jobTitle"),
                         org=(a.get("worksFor") or {}).get("name") if isinstance(a.get("worksFor"), dict) else None,
                         page=a.get("url"),
                         dates={"published": props.get("datePublished"), "modified": props.get("dateModified")},
                         rel=f"{t}.author", prov="schema")
                elif isinstance(a, str):
                    _add(a, dates={"published": props.get("datePublished"), "modified": props.get("dateModified")},
                         rel=f"{t}.author", prov="schema")
            rv = props.get("reviewedBy") or props.get("editor")
            if isinstance(rv, dict):
                _add(rv.get("name"), role="Reviewer/Editor", rel=f"{t}.reviewedBy", prov="schema")
        if t == "Person" and props.get("name"):
            _add(props.get("name"), role=props.get("jobTitle"), bio=props.get("description"),
                 page=props.get("url"), rel="Person", prov="schema")
    # visible byline
    if doc.get("author"):
        _add(doc["author"], dates={"published": doc.get("published_date"), "modified": doc.get("modified_date")},
             rel="meta", ev="meta author tag", prov="metadata")
    # dedupe by name
    seen, out = set(), []
    for a in authors:
        if a["name"].lower() in seen:
            continue
        seen.add(a["name"].lower())
        out.append(a)
    return out[:10]


# ---------------------------------------------------------------- Entities
def extract_entities(main_node, doc, schema, location_set):
    ents = []

    def _add(text, tcand, conf, ev, prov, block=None):
        text = _norm(text)
        if not text or len(text) < 2:
            return
        ents.append({"text": text[:120], "normalized": text.lower()[:120],
                     "type_candidate": tcand, "confidence": conf,
                     "evidence": (ev or "")[:200] or None, "provenance": prov, "block": block})

    # 1) schema entities (high confidence)
    for sc in schema:
        t = sc.get("type"); props = sc.get("properties") or {}
        name = props.get("name")
        if not name or not isinstance(name, str):
            continue
        typemap = {"Organization": "Organization", "LocalBusiness": "Organization",
                   "Corporation": "Organization", "Person": "Person", "Product": "Product",
                   "Service": "Service", "Place": "Location", "WebSite": None, "WebPage": None,
                   "BreadcrumbList": None, "Article": None}
        tc = typemap.get(t, None)
        if tc:
            _add(name, tc, "High", f"schema {t}.name", "schema")
        brand = props.get("brand")
        if isinstance(brand, dict) and brand.get("name"):
            _add(brand["name"], "Brand", "High", f"schema {t}.brand", "schema")

    main_text = _norm(main_node.get_text(" ")) if main_node is not None else ""
    # 2) locations that ACTUALLY appear in main content (from the derived set only)
    for loc in location_set:
        if loc and re.search(r"\b" + re.escape(loc) + r"\b", main_text, re.I):
            _add(loc, "Location", "Medium", "mentioned in main content", "main_content")
    # 3) meaningful multi-word Title Case phrases repeated in main content
    phrases = [p for p in _title_phrases(main_text)
               if p.split()[0].lower() not in _STOP_ENTITY and len(p.split()) >= 2]
    for phrase, cnt in Counter(phrases).most_common(25):
        if cnt >= 2 and phrase.lower() not in {e["normalized"] for e in ents}:
            if _LANDMARK.search(phrase):
                _add(phrase, "Location", "Medium", f"landmark phrase, repeated {cnt}x in main content", "main_content")
            else:
                _add(phrase, "Concept/Service", "Low", f"repeated {cnt}x in main content", "main_content")
    # dedupe by normalized+type
    seen, out = set(), []
    for e in ents:
        k = (e["normalized"], e["type_candidate"])
        if k in seen:
            continue
        seen.add(k)
        out.append(e)
    return out[:40]


# ---------------------------------------------------- Entity relationships
def extract_relationships(main_node, entities, schema, page_target_location):
    rels = []
    ent_by_type = defaultdict(list)
    for e in entities:
        ent_by_type[e["type_candidate"]].append(e["text"])
    brands = ent_by_type.get("Brand", []) + ent_by_type.get("Organization", [])

    # schema-backed: Person worksFor Organization
    for sc in schema:
        props = sc.get("properties") or {}
        if sc.get("type") in ("Article", "Person", "WebPage"):
            au = props.get("author")
            for a in (au if isinstance(au, list) else [au]):
                if isinstance(a, dict) and a.get("name"):
                    wf = a.get("worksFor")
                    org = wf.get("name") if isinstance(wf, dict) else (props.get("publisher") or {}).get("name") if isinstance(props.get("publisher"), dict) else None
                    if org:
                        rels.append({"subject": a["name"], "predicate": "works_for", "object": org,
                                     "evidence": "schema author.worksFor/publisher", "provenance": "schema",
                                     "confidence": "High"})

    # content-backed: require same-sentence subject + relation verb + object
    if main_node is not None:
        for sent in _sentences(_norm(main_node.get_text(" "))):
            if not _REL_VERBS.search(sent):
                continue
            subj = next((b for b in brands if re.search(r"\b" + re.escape(b) + r"\b", sent, re.I)), None)
            if not subj:
                continue
            # object = a Service/Location entity mentioned in the same sentence
            for e in entities:
                if e["type_candidate"] in ("Service", "Concept/Service", "Product") and \
                        re.search(r"\b" + re.escape(e["text"]) + r"\b", sent, re.I) and e["text"].lower() != subj.lower():
                    pred = "offers"
                    rels.append({"subject": subj, "predicate": pred, "object": e["text"],
                                 "evidence": sent[:240], "provenance": "main_content", "confidence": "Medium"})
                    break
    # Service available_at page target location (explicit page context)
    if page_target_location and brands:
        rels.append({"subject": brands[0], "predicate": "available_at", "object": page_target_location,
                     "evidence": "page target location (URL/H1/schema areaServed)",
                     "provenance": "metadata", "confidence": "Medium"})
    # dedupe
    seen, out = set(), []
    for r in rels:
        k = (r["subject"].lower(), r["predicate"], r["object"].lower())
        if k in seen:
            continue
        seen.add(k)
        out.append(r)
    return out[:40]


# ---------------------------------------------------- Commercial signals
def extract_commercial(main_node, boiler_blocks):
    ctas, pricing = [], []
    if main_node is not None:
        for el in main_node.find_all(["a", "button"]):
            txt = _norm(el.get_text(" "))
            if txt and _CTA.search(txt) and len(txt) < 60:
                action = _CTA.search(txt).group(0).lower()
                parent = el.find_parent(["section", "div", "li"])
                near = _norm(parent.get_text(" "))[:160] if parent else None
                ctas.append({"cta_text": txt[:80], "destination": el.get("href"),
                             "conversion_action": action, "context": near,
                             "provenance": "main_content"})
        for sent in _sentences(_norm(main_node.get_text(" "))):
            if _PRICE.search(sent):
                pricing.append({"text": sent[:200], "provenance": "main_content"})
    # footer/template CTAs kept separate (NOT page-specific)
    template_ctas = []
    for b in boiler_blocks or []:
        for m in _CTA.finditer(b.get("text", "")):
            template_ctas.append({"cta_text": m.group(0), "provenance": "template/footer"})
    # dedupe
    def _dd(items, key):
        seen, out = set(), []
        for it in items:
            k = it.get(key)
            if k in seen:
                continue
            seen.add(k); out.append(it)
        return out
    ctas = _dd(ctas, "cta_text")[:20]
    return {
        "ctas": ctas, "pricing_references": pricing[:12],
        "template_ctas": _dd(template_ctas, "cta_text")[:12],
        "has_page_specific_cta": len(ctas) > 0,
        "has_pricing_reference": len(pricing) > 0,
    }


# ------------------------------------------------------ Location signals
def derive_location_set(doc, url_path, schema):
    """Build a page-scoped location vocabulary from schema + URL + breadcrumbs.

    Generic (no hard-coded city list): only locations the site itself declares.
    """
    locs = set()
    for sc in schema:
        props = sc.get("properties") or {}
        addr = props.get("address")
        for a in (addr if isinstance(addr, list) else [addr]):
            if isinstance(a, dict):
                for k in ("addressLocality", "addressRegion", "addressCountry", "streetAddress"):
                    if a.get(k) and isinstance(a[k], str):
                        locs.add(_norm(a[k]))
        area = props.get("areaServed")
        for a in (area if isinstance(area, list) else [area]):
            if isinstance(a, str):
                locs.add(_norm(a))
            elif isinstance(a, dict) and a.get("name"):
                locs.add(_norm(a["name"]))
    for b in (doc.get("breadcrumbs") or []):
        if b and b.lower() not in ("home",):
            locs.add(_norm(b))
    # NOTE: URL path segments are intentionally NOT added here — they produce
    # false locations (e.g. "Blog", "Coworking Spaces"). Only schema + breadcrumb
    # locations are authoritative for entity/location-mention detection. The
    # page_target_location (extract_locations) still derives from the URL path.
    return {l for l in locs if 2 < len(l) < 60}


def extract_locations(doc, main_node, boiler_blocks, schema, url_path, location_set):
    main_text = _norm(main_node.get_text(" ")) if main_node is not None else ""
    boiler_text = " ".join(b.get("text", "") for b in (boiler_blocks or []))

    business_address, service_areas, schema_locs = None, [], []
    for sc in schema:
        props = sc.get("properties") or {}
        if sc.get("type") in ("LocalBusiness", "Organization", "Place"):
            addr = props.get("address")
            if isinstance(addr, dict):
                business_address = {k: addr.get(k) for k in
                                    ("streetAddress", "addressLocality", "addressRegion", "postalCode", "addressCountry")
                                    if addr.get(k)}
            area = props.get("areaServed")
            for a in (area if isinstance(area, list) else [area]):
                nm = a.get("name") if isinstance(a, dict) else a
                if isinstance(nm, str):
                    service_areas.append(_norm(nm))
                    schema_locs.append(_norm(nm))

    # content-address fallback when schema has no address
    address_source = "schema" if business_address else None
    if not business_address and main_node is not None:
        m = _ADDRESS.search(_norm(main_node.get_text(" ")))
        if m:
            business_address = {"raw": _norm(m.group(1))[:180]}
            address_source = "main_content"

    # page target location: from URL path (deepest segment) + H1 corroboration
    target = None
    segs = [s for s in url_path.split("/") if s and not s.isdigit()]
    if segs:
        cand = segs[-1].replace("-", " ").title()
        h1 = (doc["headings"]["h1"][0] if doc["headings"]["h1"] else "")
        target = {"value": cand, "evidence": f"URL path '/{url_path.strip('/')}'",
                  "corroborated_in_h1": bool(cand.split()[-1].lower() in h1.lower()) if cand else False}

    content_mentions, nav_footer = [], []
    for loc in location_set:
        in_main = len(re.findall(r"\b" + re.escape(loc) + r"\b", main_text, re.I))
        in_boiler = bool(re.search(r"\b" + re.escape(loc) + r"\b", boiler_text, re.I))
        if in_main:
            content_mentions.append({"location": loc, "count": in_main, "provenance": "main_content"})
        if in_boiler:
            nav_footer.append({"location": loc, "provenance": "navigation/footer"})

    landmarks = sorted({_norm(m.group(0)) for m in _TRANSPORT.finditer(main_text)})[:12]
    return {
        "page_target_location": target,
        "business_address": business_address,
        "business_address_source": address_source,
        "service_areas": sorted(set(service_areas))[:20],
        "content_location_mentions": sorted(content_mentions, key=lambda x: -x["count"])[:20],
        "navigation_footer_locations": nav_footer[:30],
        "transport_landmarks": landmarks,
        "schema_locations": sorted(set(schema_locs))[:20],
    }


# ------------------------------------------------------------- orchestrator
def extract_evidence(main_node, doc, boiler_blocks, schema, url_path, site_host):
    location_set = derive_location_set(doc, url_path, schema)
    blocks = doc.get("_blocks", [])
    locations = extract_locations(doc, main_node, boiler_blocks, schema, url_path, location_set)
    target_loc = (locations.get("page_target_location") or {}).get("value")
    entities = extract_entities(main_node, doc, schema, location_set)
    return {
        "questions": extract_questions(main_node, schema, blocks),
        "claims": extract_claims(main_node, blocks),
        "sources": extract_sources(main_node, doc.get("external_links", []), site_host),
        "authors": extract_authors(doc, main_node, schema),
        "entities": entities,
        "entity_relationships": extract_relationships(main_node, entities, schema, target_loc),
        "commercial_signals": extract_commercial(main_node, boiler_blocks),
        "location_signals": locations,
    }
