"""OmniSearchIQ authoritative Rulebook metadata + human-friendly content library.

Single source of truth for how every rule is PRESENTED to a customer: the tab it
belongs to, its subcategory, recommendation type, difficulty, who typically fixes
it, its scope (page vs sitewide), and plain-English guidance (what it means, why it
matters, numbered fix steps). Detection logic stays in analysis.py / intelligence.py;
this module never runs detection. NO LLM — everything is deterministic and static.
"""

# category -> customer-facing tab (rules may override via RULE_META[...]["tab"])
CATEGORY_TAB = {
    "technical": "Technical SEO",
    "on_page": "SEO",
    "content": "Content",
    "images": "SEO",
    "internal_linking": "Internal Links",
    "structured_data": "Schema",
    "trust": "GEO & AI",
    "aeo": "AEO",
    "geo": "GEO & AI",
    "ai_readiness": "GEO & AI",
    "semantic_seo": "Content",
    "entity_clarity": "GEO & AI",
    "topical_authority": "Content",
}

# category -> weight + label + tab-group (weights normalised over analysed cats)
CATEGORY_META = {
    "technical":         {"label": "Technical SEO",     "weight": 16, "tab": "Technical SEO"},
    "on_page":           {"label": "On-Page SEO",       "weight": 12, "tab": "SEO"},
    "content":           {"label": "Content",           "weight": 12, "tab": "Content"},
    "internal_linking":  {"label": "Internal Linking",  "weight": 7,  "tab": "Internal Links"},
    "structured_data":   {"label": "Structured Data",   "weight": 5,  "tab": "Schema"},
    "trust":             {"label": "Trust & Expertise", "weight": 5,  "tab": "GEO & AI"},
    "images":            {"label": "Images",            "weight": 4,  "tab": "SEO"},
    "aeo":               {"label": "AEO Readiness",     "weight": 10, "tab": "AEO"},
    "geo":               {"label": "GEO Readiness",     "weight": 9,  "tab": "GEO & AI"},
    "ai_readiness":      {"label": "AI Readiness",      "weight": 7,  "tab": "GEO & AI"},
    "topical_authority": {"label": "Topical Authority", "weight": 8,  "tab": "Content"},
    "semantic_seo":      {"label": "Semantic SEO",      "weight": 5,  "tab": "Content"},
    "entity_clarity":    {"label": "Entity Clarity",    "weight": 5,  "tab": "GEO & AI"},
}

# category-level penalty scale (points out of 100 at full prevalence)
SEV_BASE = {"Critical": 45, "High": 28, "Medium": 14, "Low": 6, "Opportunity": 2}

# rules whose occurrences are grouped by a shared duplicated value
DUPLICATE_RULES = {"ONPAGE-002": "duplicate_title", "ONPAGE-008": "duplicate_meta",
                   "ONPAGE-012": "duplicate_h1", "CONTENT-003": "content_hash"}

# rules that count MORE than one finding per page (e.g. images)
OCCURRENCE_UNIT = {"IMAGE-002": "missing_alt", "IMAGE-008": "repeated_alt"}

# rules that are site-level (a single finding but sitewide impact)
SITEWIDE_RULES = {"SCHEMA-003", "TRUST-001", "TRUST-002", "GEO-001", "AEO-016", "AIR-001"}


def _steps(*s):
    return list(s)


# rule_id -> presentation + guidance. Fields:
#   tab, subcategory, recommendation_type, difficulty, who_fixes, scope,
#   what_it_means, why_it_matters, fix_steps
RULE_META = {
    # ---------------- Technical ----------------
    "TECH-001": dict(subcategory="Broken Pages", recommendation_type="Direct Fix", difficulty="Easy", who_fixes="Developer / SEO", scope="page",
        what_it_means="This URL returned a client-error HTTP status (such as 404), which usually means the page is missing or the link is wrong.",
        why_it_matters="Pages that don't load waste crawl budget, break the visitor journey and can't earn search visibility.",
        fix_steps=_steps("Open the affected URL and confirm it fails to load.", "Decide whether the page should exist.", "If it should exist, restore or republish it.", "If it should not, remove or redirect internal links pointing to it.", "Re-run OmniSearchIQ to verify a 2xx response.")),
    "TECH-003": dict(subcategory="Server Errors", recommendation_type="Direct Fix", difficulty="Advanced", who_fixes="Developer", scope="page",
        what_it_means="The server returned a 5xx error, meaning it failed to deliver the page.",
        why_it_matters="Server errors block both visitors and search engines and can signal a wider reliability problem.",
        fix_steps=_steps("Reproduce the error by loading the URL.", "Check server/application logs for the cause.", "Fix the underlying application or hosting issue.", "Confirm the page returns a normal 2xx status.", "Re-run OmniSearchIQ.")),
    "TECH-004": dict(subcategory="Redirects", recommendation_type="Review Required", difficulty="Moderate", who_fixes="Developer / SEO", scope="page",
        what_it_means="This URL passes through two or more redirects before reaching its final destination.",
        why_it_matters="Redirect chains slow pages down and dilute link signals.",
        fix_steps=_steps("Identify the full redirect chain for the URL.", "Point the original URL directly to the final destination.", "Update internal links to use the final URL.", "Re-run OmniSearchIQ to confirm a single hop.")),
    "TECH-005": dict(subcategory="Redirects", recommendation_type="Direct Fix", difficulty="Advanced", who_fixes="Developer", scope="page",
        what_it_means="The redirects for this URL loop back on themselves, so the page never resolves.",
        why_it_matters="A redirect loop makes the page completely inaccessible to visitors and crawlers.",
        fix_steps=_steps("Map the redirect rules affecting this URL.", "Remove the circular rule.", "Set a single redirect to the correct destination.", "Re-run OmniSearchIQ.")),
    "TECH-007": dict(subcategory="HTTPS", recommendation_type="Direct Fix", difficulty="Moderate", who_fixes="Developer", scope="page",
        what_it_means="This page is served over insecure HTTP on an otherwise secure HTTPS site.",
        why_it_matters="Mixed HTTP/HTTPS undermines security and trust signals.",
        fix_steps=_steps("Load the page over https to confirm it works.", "Add a permanent redirect from the http URL to https.", "Update internal links to https.", "Re-run OmniSearchIQ.")),
    "TECH-009": dict(subcategory="Canonical", recommendation_type="Review Required", difficulty="Moderate", who_fixes="SEO / Developer", scope="page",
        what_it_means="This page does not declare a canonical URL.",
        why_it_matters="Without a canonical, search engines may struggle to pick the preferred version of similar pages.",
        fix_steps=_steps("Decide the preferred URL for this page's content.", "Add a canonical link tag pointing to it.", "Ensure it matches the intended indexable URL.", "Re-run OmniSearchIQ.")),
    "TECH-012": dict(subcategory="Canonical", recommendation_type="Review Required", difficulty="Advanced", who_fixes="SEO / Developer", scope="page",
        what_it_means="The canonical on this page points to a URL that redirects instead of resolving directly.",
        why_it_matters="Canonicals should point to a final, stable URL so search engines consolidate signals correctly.",
        fix_steps=_steps("Find the canonical target and its redirect destination.", "Update the canonical to point directly to the final URL.", "Re-run OmniSearchIQ.")),
    "TECH-014": dict(subcategory="Canonical", recommendation_type="Review Required", difficulty="Moderate", who_fixes="SEO", scope="page",
        what_it_means="This page's canonical points to a different URL than its own.",
        why_it_matters="An unintended cross-canonical can stop the page from being indexed.",
        fix_steps=_steps("Confirm whether this page should be canonical to another URL.", "If not intended, set the canonical to the page's own URL.", "Re-run OmniSearchIQ.")),
    "TECH-023": dict(subcategory="Indexability", recommendation_type="Direct Fix", difficulty="Moderate", who_fixes="SEO / Developer", scope="page",
        what_it_means="An important page carries a noindex directive, telling search engines not to index it.",
        why_it_matters="Noindex on a key page removes it from search results entirely.",
        fix_steps=_steps("Confirm the page should be indexed.", "Remove the noindex meta tag or header.", "Re-run OmniSearchIQ to confirm it is indexable.")),
    "TECH-025": dict(subcategory="Crawl Depth", recommendation_type="Strategic Improvement", difficulty="Moderate", who_fixes="SEO", scope="page",
        what_it_means="This page sits very deep in the site structure, many clicks from the homepage.",
        why_it_matters="Deep pages get crawled less often and receive weaker internal link equity.",
        fix_steps=_steps("Identify important deep pages.", "Add internal links from higher-level pages.", "Improve navigation/hub pages.", "Re-run OmniSearchIQ.")),
    "TECH-028": dict(subcategory="URL Architecture", recommendation_type="Review Required", difficulty="Moderate", who_fixes="Developer / SEO", scope="page",
        what_it_means="Multiple URL variants resolve to the same content.",
        why_it_matters="Duplicate URL variants split ranking signals and waste crawl budget.",
        fix_steps=_steps("Choose one canonical variant.", "Redirect or canonicalise the others to it.", "Update internal links.", "Re-run OmniSearchIQ.")),
    "TECH-031": dict(subcategory="Crawlability", recommendation_type="Direct Fix", difficulty="Easy", who_fixes="Developer", scope="page",
        what_it_means="The page's HTML does not declare a language attribute.",
        why_it_matters="A declared language helps search engines and assistive tech serve the right audience.",
        fix_steps=_steps("Add a lang attribute to the <html> tag (for example lang=\"en\").", "Publish the change.", "Re-run OmniSearchIQ.")),
    "TECH-002": dict(subcategory="Broken Internal Links", recommendation_type="Direct Fix", difficulty="Easy", who_fixes="Content / Developer", scope="page",
        what_it_means="This page links to another internal URL that does not return a working destination.",
        why_it_matters="Broken internal links frustrate visitors and waste crawl budget.",
        fix_steps=_steps("Open the source page and locate the broken link.", "If the destination moved, update to the new URL.", "If it no longer exists, remove the link or point it to a relevant replacement.", "Publish and re-run OmniSearchIQ.")),
    # ---------------- On-Page ----------------
    "ONPAGE-001": dict(subcategory="Titles", recommendation_type="Direct Fix", difficulty="Easy", who_fixes="SEO / Content", scope="page",
        what_it_means="This page has no title tag.",
        why_it_matters="The title tag is a primary signal of a page's topic for both users and search engines.",
        fix_steps=_steps("Open the page in your CMS.", "Add a descriptive SEO title with the primary topic near the start.", "Keep it concise and specific.", "Publish and re-run OmniSearchIQ.")),
    "ONPAGE-002": dict(subcategory="Titles", recommendation_type="Review Required", difficulty="Moderate", who_fixes="SEO / Content", scope="page",
        what_it_means="Several pages share the same or a substantially identical title tag.",
        why_it_matters="Duplicate titles make it harder to tell pages apart by purpose or intent.",
        fix_steps=_steps("First decide whether the pages serve genuinely different purposes.", "If they should stay separate, give each a title reflecting its unique purpose (service, location, topic).", "Avoid meaningless word changes.", "If the pages substantially duplicate each other, consider consolidation, redirection or canonicalisation instead.", "Publish and re-run OmniSearchIQ.")),
    "ONPAGE-003": dict(subcategory="Titles", recommendation_type="Direct Fix", difficulty="Easy", who_fixes="SEO / Content", scope="page",
        what_it_means="This page's title is very short and may under-describe the page.",
        why_it_matters="A clear title helps users and search engines understand the page quickly.",
        fix_steps=_steps("Open the page in your CMS.", "Expand the title to clearly describe the primary topic.", "Keep important differentiating context.", "Publish and re-run OmniSearchIQ.")),
    "ONPAGE-004": dict(subcategory="Titles", recommendation_type="Direct Fix", difficulty="Easy", who_fixes="SEO / Content", scope="page",
        what_it_means="The title tag is long and may be truncated or rewritten in search results.",
        why_it_matters="Overly long titles can make the primary topic less clear in results.",
        fix_steps=_steps("Open the affected page in your CMS.", "Keep the primary topic clear near the beginning.", "Remove unnecessary repeated words or filler.", "Keep important differentiating context.", "Publish and re-run OmniSearchIQ.")),
    "ONPAGE-005": dict(subcategory="Titles", recommendation_type="Direct Fix", difficulty="Easy", who_fixes="SEO / Content", scope="page",
        what_it_means="The title looks generic (for example 'Home' or 'Untitled').",
        why_it_matters="Generic titles miss an opportunity to describe the page's actual topic.",
        fix_steps=_steps("Open the page in your CMS.", "Replace the generic title with a specific, descriptive one.", "Publish and re-run OmniSearchIQ.")),
    "ONPAGE-007": dict(subcategory="Meta Descriptions", recommendation_type="Direct Fix", difficulty="Easy", who_fixes="SEO / Content", scope="page",
        what_it_means="This page does not provide a meta description.",
        why_it_matters="A useful meta description improves how the page is summarised in search results.",
        fix_steps=_steps("Open the page in the CMS.", "Locate the SEO/meta description field.", "Write a concise description of what the page offers.", "Include the primary topic naturally.", "Avoid copying the same description across pages.", "Publish and re-run OmniSearchIQ.")),
    "ONPAGE-008": dict(subcategory="Meta Descriptions", recommendation_type="Review Required", difficulty="Easy", who_fixes="SEO / Content", scope="page",
        what_it_means="Several pages share the same meta description.",
        why_it_matters="Unique descriptions help each page stand out for its own intent.",
        fix_steps=_steps("Review the pages sharing the description.", "Write a distinct description for each based on its purpose.", "Publish and re-run OmniSearchIQ.")),
    "ONPAGE-010": dict(subcategory="Headings", recommendation_type="Direct Fix", difficulty="Easy", who_fixes="Content", scope="page",
        what_it_means="This page has no H1 heading.",
        why_it_matters="The H1 states the main subject of the page for readers and search engines.",
        fix_steps=_steps("Open the page in your CMS.", "Add a single clear H1 describing the page's primary topic.", "Publish and re-run OmniSearchIQ.")),
    "ONPAGE-012": dict(subcategory="Headings", recommendation_type="Review Required", difficulty="Easy", who_fixes="Content", scope="page",
        what_it_means="Multiple important pages use the same H1 heading.",
        why_it_matters="Duplicate H1s make pages harder to distinguish by purpose.",
        fix_steps=_steps("Review the pages sharing the H1.", "Give each a heading that reflects its unique purpose.", "Publish and re-run OmniSearchIQ.")),
    "ONPAGE-016": dict(subcategory="Primary Topic", recommendation_type="Strategic Improvement", difficulty="Moderate", who_fixes="Content / SEO", scope="page",
        what_it_means="The page's primary topic does not clearly appear in its main content.",
        why_it_matters="When the main content doesn't reinforce the topic, relevance signals weaken.",
        fix_steps=_steps("Confirm the intended primary topic.", "Ensure the topic and closely related terms appear naturally in the body.", "Strengthen the opening paragraph and headings.", "Publish and re-run OmniSearchIQ.")),
    # ---------------- Content ----------------
    "CONTENT-001": dict(subcategory="Thin Content", recommendation_type="Strategic Improvement", difficulty="Moderate", who_fixes="Content", scope="page",
        what_it_means="This page has very little content.",
        why_it_matters="Thin pages rarely satisfy intent and struggle to rank.",
        fix_steps=_steps("Confirm the page's purpose and target intent.", "Add substantive, useful content that answers the topic fully.", "Include supporting detail, examples or evidence.", "Publish and re-run OmniSearchIQ.")),
    "CONTENT-002": dict(subcategory="Content Depth", recommendation_type="Strategic Improvement", difficulty="Moderate", who_fixes="Content", scope="page",
        what_it_means="This page has limited depth for its topic and page type.",
        why_it_matters="Shallow coverage can lose to more complete competing pages.",
        fix_steps=_steps("Identify sub-questions and subtopics the page should cover.", "Expand the content to address them.", "Add structure with clear subheadings.", "Publish and re-run OmniSearchIQ.")),
    "CONTENT-003": dict(subcategory="Duplicate Content", recommendation_type="Review Required", difficulty="Moderate", who_fixes="Content / SEO", scope="page",
        what_it_means="These pages share substantially identical content.",
        why_it_matters="Duplicate content splits signals and can suppress all copies.",
        fix_steps=_steps("Decide which page should be the primary version.", "Differentiate or consolidate the duplicates.", "Use canonical or redirects where consolidation is best.", "Publish and re-run OmniSearchIQ.")),
    # ---------------- Images ----------------
    "IMAGE-002": dict(subcategory="Alt Text", recommendation_type="Direct Fix", difficulty="Easy", who_fixes="Content", scope="page",
        what_it_means="Informative images on this page are missing useful alternative text.",
        why_it_matters="Alt text supports accessibility and helps provide image context.",
        fix_steps=_steps("Identify what each image communicates.", "Write a short, natural description in page context (for example alt=\"Private managed office workspace in Noida\").", "Avoid keyword stuffing.", "Leave alt empty for purely decorative images.", "Publish and re-run OmniSearchIQ.")),
    "IMAGE-008": dict(subcategory="Alt Text", recommendation_type="Direct Fix", difficulty="Easy", who_fixes="Content", scope="page",
        what_it_means="The same alt text is repeated across many images.",
        why_it_matters="Repeated alt text provides little context and looks templated.",
        fix_steps=_steps("Review images sharing the same alt text.", "Write a distinct description for each meaningful image.", "Publish and re-run OmniSearchIQ.")),
    # ---------------- Internal Linking ----------------
    "LINK-001": dict(subcategory="Orphan Pages", recommendation_type="Direct Fix", difficulty="Easy", who_fixes="SEO / Content", scope="page",
        what_it_means="This page receives no internal links from other pages.",
        why_it_matters="Orphan pages are hard to discover and receive little internal authority.",
        fix_steps=_steps("Identify relevant pages that should link here.", "Add contextual internal links from them.", "Include the page in navigation or hubs where appropriate.", "Re-run OmniSearchIQ.")),
    "LINK-006": dict(subcategory="Anchors", recommendation_type="Review Required", difficulty="Easy", who_fixes="Content", scope="page",
        what_it_means="This page overuses generic anchor text such as 'click here' or 'read more'.",
        why_it_matters="Descriptive anchors help users and search engines understand link targets.",
        fix_steps=_steps("Find the generic anchors on the page.", "Rewrite them to describe the destination.", "Publish and re-run OmniSearchIQ.")),
    # ---------------- Structured Data ----------------
    "SCHEMA-001": dict(subcategory="Invalid Schema", recommendation_type="Direct Fix", difficulty="Moderate", who_fixes="SEO / Developer", scope="page",
        what_it_means="A JSON-LD structured-data block on this page is not valid JSON.",
        why_it_matters="Invalid schema is ignored, so you lose the rich-result opportunity.",
        fix_steps=_steps("Locate the JSON-LD block on the page.", "Fix the JSON syntax error.", "Validate the markup.", "Publish and re-run OmniSearchIQ.")),
    "SCHEMA-003": dict(subcategory="Schema Opportunities", recommendation_type="Strategic Improvement", difficulty="Moderate", who_fixes="SEO / Developer", scope="sitewide",
        what_it_means="No Organization or LocalBusiness schema was found on the homepage.",
        why_it_matters="Organization schema clarifies who you are for search and AI systems.",
        fix_steps=_steps("Prepare your organisation details (name, logo, contact, profiles).", "Add Organization or LocalBusiness JSON-LD to the homepage.", "Ensure it matches the visible content.", "Publish and re-run OmniSearchIQ.")),
    # ---------------- Trust ----------------
    "TRUST-001": dict(subcategory="Trust Signals", recommendation_type="Strategic Improvement", difficulty="Easy", who_fixes="Content", scope="sitewide",
        what_it_means="No clear About page was detected.",
        why_it_matters="An About page builds trust and helps establish expertise and identity.",
        fix_steps=_steps("Create an About page describing who you are and your expertise.", "Link to it from the main navigation and footer.", "Re-run OmniSearchIQ.")),
    "TRUST-002": dict(subcategory="Trust Signals", recommendation_type="Strategic Improvement", difficulty="Easy", who_fixes="Content", scope="sitewide",
        what_it_means="No clear contact information or Contact page was detected.",
        why_it_matters="Accessible contact details are a core trust and credibility signal.",
        fix_steps=_steps("Create or expose a Contact page with real contact details.", "Link to it from the navigation and footer.", "Re-run OmniSearchIQ.")),
    # ---------------- AEO ----------------
    "AEO-002": dict(subcategory="Direct Answers", recommendation_type="Strategic Improvement", difficulty="Moderate", who_fixes="Content / SEO", scope="page",
        what_it_means="This page asks a question in a heading but does not give a concise, direct answer beneath it.",
        why_it_matters="Answer engines favour pages that answer questions directly and clearly.",
        fix_steps=_steps("For each question heading, add a short self-contained answer immediately below.", "Keep the direct answer to a sentence or two, then expand.", "Publish and re-run OmniSearchIQ.")),
    "AEO-012": dict(subcategory="Question Coverage", recommendation_type="Strategic Improvement", difficulty="Moderate", who_fixes="Content", scope="page",
        what_it_means="This page provides weak or limited question-and-answer coverage.",
        why_it_matters="Clear Q&A content improves eligibility for answer and featured results.",
        fix_steps=_steps("List the real questions users ask about this topic.", "Add clear Q&A sections with concise answers.", "Publish and re-run OmniSearchIQ.")),
    "AEO-016": dict(subcategory="Definitions", recommendation_type="Strategic Improvement", difficulty="Moderate", who_fixes="Content / SEO", scope="sitewide",
        what_it_means="The homepage does not concisely explain the main product or service.",
        why_it_matters="A clear, direct definition helps both people and AI understand what you offer.",
        fix_steps=_steps("Add a concise explanation of your main product/service near the top of the homepage.", "State what it is, who it is for and the key benefit.", "Publish and re-run OmniSearchIQ.")),
    "AEO-007": dict(subcategory="Lists & Steps", recommendation_type="Strategic Improvement", difficulty="Easy", who_fixes="Content", scope="page",
        what_it_means="This page has enumerable content that is not structured as a list or steps.",
        why_it_matters="Structured lists and steps are easier for answer engines to extract.",
        fix_steps=_steps("Identify content that is really a list or sequence.", "Reformat it into bullet points or numbered steps.", "Add clear subheadings.", "Publish and re-run OmniSearchIQ.")),
    # ---------------- GEO ----------------
    "GEO-001": dict(subcategory="Brand Clarity", recommendation_type="Strategic Improvement", difficulty="Moderate", who_fixes="Content / SEO", scope="sitewide",
        what_it_means="The homepage does not clearly establish the brand identity.",
        why_it_matters="A clear brand identity helps AI and search systems attribute content to you correctly.",
        fix_steps=_steps("State your brand name and what it does prominently on the homepage.", "Use consistent naming across title, content and schema.", "Publish and re-run OmniSearchIQ.")),
    "GEO-002": dict(subcategory="Entity Clarity", recommendation_type="Strategic Improvement", difficulty="Moderate", who_fixes="Content / SEO", scope="page",
        what_it_means="An important product or service entity is poorly defined on this page.",
        why_it_matters="Well-defined entities help generative systems represent your offering accurately.",
        fix_steps=_steps("Name the product/service clearly.", "Explain what it is and its key attributes.", "Keep naming consistent with the rest of the site.", "Publish and re-run OmniSearchIQ.")),
    "GEO-011": dict(subcategory="Passage Clarity", recommendation_type="Strategic Improvement", difficulty="Easy", who_fixes="Content", scope="page",
        what_it_means="This page has weak semantic structure (little or no heading hierarchy).",
        why_it_matters="Clear structure makes key passages easier to extract and understand.",
        fix_steps=_steps("Break the content into logical sections.", "Add descriptive H2/H3 subheadings.", "Publish and re-run OmniSearchIQ.")),
    "GEO-016": dict(subcategory="Machine Readability", recommendation_type="Strategic Improvement", difficulty="Moderate", who_fixes="Content / SEO", scope="page",
        what_it_means="Important information on this page is difficult to extract due to low structure and no schema.",
        why_it_matters="Extractable facts and structure improve how AI systems can cite your content.",
        fix_steps=_steps("Surface key facts in clear sentences and lists.", "Add relevant structured data.", "Improve heading structure.", "Publish and re-run OmniSearchIQ.")),
    # ---------------- AI Readiness ----------------
    "AIR-001": dict(subcategory="Business Purpose", recommendation_type="Strategic Improvement", difficulty="Moderate", who_fixes="Content", scope="sitewide",
        what_it_means="The homepage does not clearly state what the business does.",
        why_it_matters="A clear core purpose is essential for AI systems to summarise you correctly.",
        fix_steps=_steps("Add a clear statement of what the business does near the top of the homepage.", "Keep it concise and specific.", "Publish and re-run OmniSearchIQ.")),
    "AIR-002": dict(subcategory="Services", recommendation_type="Strategic Improvement", difficulty="Easy", who_fixes="Content", scope="page",
        what_it_means="This service page does not clearly enumerate the primary services.",
        why_it_matters="Explicitly listed services are easier for people and AI to understand.",
        fix_steps=_steps("List your core services with short descriptions.", "Use clear subheadings or a structured list.", "Publish and re-run OmniSearchIQ.")),
    "AIR-012": dict(subcategory="Page Purpose", recommendation_type="Direct Fix", difficulty="Easy", who_fixes="Content / SEO", scope="page",
        what_it_means="This important page's purpose is ambiguous (missing a clear title or H1).",
        why_it_matters="A single clear purpose helps both users and AI understand the page.",
        fix_steps=_steps("Add a clear, specific title and a single H1.", "Ensure both express one clear purpose.", "Publish and re-run OmniSearchIQ.")),
    # ---------------- Semantic ----------------
    "SEM-001": dict(subcategory="Topic Confidence", recommendation_type="Strategic Improvement", difficulty="Moderate", who_fixes="Content / SEO", scope="page",
        what_it_means="The page's primary topic is not expressed confidently across its key signals.",
        why_it_matters="Weak topic signals make it harder to rank for the intended subject.",
        fix_steps=_steps("Clarify the intended primary topic.", "Reinforce it in the title, H1 and opening content.", "Publish and re-run OmniSearchIQ.")),
    "SEM-002": dict(subcategory="Topic Alignment", recommendation_type="Strategic Improvement", difficulty="Moderate", who_fixes="Content", scope="page",
        what_it_means="The terms in the title/H1 barely appear in the page body.",
        why_it_matters="Alignment between headings and body reinforces relevance.",
        fix_steps=_steps("Ensure the body naturally covers the title/H1 terms.", "Expand thin sections that skip the main topic.", "Publish and re-run OmniSearchIQ.")),
    "SEM-005": dict(subcategory="Over-Optimisation", recommendation_type="Review Required", difficulty="Easy", who_fixes="Content", scope="page",
        what_it_means="A phrase is repeated excessively on this page.",
        why_it_matters="Excessive repetition reads as over-optimisation and hurts quality.",
        fix_steps=_steps("Identify the over-repeated phrase.", "Rewrite for natural variation.", "Publish and re-run OmniSearchIQ.")),
    "SEM-010": dict(subcategory="Semantic Isolation", recommendation_type="Strategic Improvement", difficulty="Moderate", who_fixes="SEO / Content", scope="page",
        what_it_means="This page shares little vocabulary with the rest of the site.",
        why_it_matters="Semantically isolated pages struggle to benefit from topical authority.",
        fix_steps=_steps("Link this page to and from related pages.", "Align its terminology with the relevant topic cluster.", "Publish and re-run OmniSearchIQ.")),
    # ---------------- Entity ----------------
    "ENTITY-001": dict(subcategory="Brand Consistency", recommendation_type="Review Required", difficulty="Easy", who_fixes="Content / SEO", scope="page",
        what_it_means="The brand name is missing or inconsistent on this important page.",
        why_it_matters="Consistent brand naming strengthens entity recognition.",
        fix_steps=_steps("Ensure the brand name appears clearly and consistently.", "Match casing and spelling used elsewhere.", "Publish and re-run OmniSearchIQ.")),
    "ENTITY-008": dict(subcategory="Schema Entities", recommendation_type="Review Required", difficulty="Moderate", who_fixes="SEO / Developer", scope="page", tab="Schema",
        what_it_means="The organisation name in schema conflicts with the site's brand.",
        why_it_matters="Conflicting entity signals confuse search and AI systems.",
        fix_steps=_steps("Compare the schema name with your actual brand.", "Update the schema to match the visible brand.", "Publish and re-run OmniSearchIQ.")),
    # ---------------- Topical Authority ----------------
    "TOPIC-001": dict(subcategory="Supporting Content", recommendation_type="Strategic Improvement", difficulty="Advanced", who_fixes="Content / SEO", scope="page",
        what_it_means="A core topic lacks enough supporting content to demonstrate authority.",
        why_it_matters="Search engines reward depth of coverage around a topic.",
        fix_steps=_steps("Plan supporting articles around the core topic.", "Create at least a few strong supporting pages.", "Link them to the main hub page.", "Re-run OmniSearchIQ.")),
    "TOPIC-009": dict(subcategory="Coverage Depth", recommendation_type="Strategic Improvement", difficulty="Moderate", who_fixes="Content", scope="page",
        what_it_means="Coverage of this topic cluster is shallow on average.",
        why_it_matters="Shallow clusters lose to more thorough competitors.",
        fix_steps=_steps("Identify shallow pages in the cluster.", "Deepen them with useful detail and structure.", "Re-run OmniSearchIQ.")),
    "TOPIC-012": dict(subcategory="Authority Hub", recommendation_type="Strategic Improvement", difficulty="Moderate", who_fixes="SEO / Content", scope="page",
        what_it_means="An important topic has no clear internal authority hub or pillar page.",
        why_it_matters="A pillar page organises a cluster and concentrates authority.",
        fix_steps=_steps("Choose or create a pillar page for the topic.", "Link supporting pages to and from it.", "Re-run OmniSearchIQ.")),
    # ---------------- Batch 2/3 quality-based (contextual) ----------------
    "AEO-Q1": dict(subcategory="Answer Quality", recommendation_type="Review Required", difficulty="Moderate", who_fixes="Content / SEO", scope="page",
        what_it_means="A question is present but the answer beneath it is indirect, incomplete or not self-contained — an answer existing is not the same as an answer being good.",
        why_it_matters="Answer engines and AI Overviews extract concise, self-contained answers. A buried or vague answer will not be surfaced even though the question is on the page.",
        fix_steps=_steps("Find the question heading flagged below.", "Rewrite the first sentence to answer it directly, naming the subject.", "Keep the direct answer to ~40-70 words, then expand underneath.", "Remove marketing lead-ins before the answer.", "Re-run OmniSearchIQ — it will re-grade the answer quality, not just its presence.")),
    "AEO-Q2": dict(subcategory="Answer Coverage", recommendation_type="Strategic Improvement", difficulty="Moderate", who_fixes="Content", scope="page",
        what_it_means="Important questions implied by this page's topic and purpose are not clearly answered directly beneath a heading.",
        why_it_matters="Decision-stage and definitional questions left unanswered are missed answer-engine and search opportunities.",
        fix_steps=_steps("Review the questions listed below.", "Add a concise, self-contained answer under each as its own section.", "Answer first, then add detail.", "Re-run OmniSearchIQ.")),
    "GEO-S1": dict(subcategory="Source Support", recommendation_type="Review Required", difficulty="Moderate", who_fixes="Content / SME", scope="page",
        what_it_means="The page states third-party statistics or market claims without a nearby source — a claim existing is not the same as a claim being supported.",
        why_it_matters="Unattributed statistics are discounted by readers and generative engines; supported, specific claims are more citable and trustworthy.",
        fix_steps=_steps("Locate each unsourced statistic listed below.", "Add the original source next to it, or link to it.", "If no source exists, rephrase as a first-party observation or remove it.", "Never invent a statistic or a source.", "Re-run OmniSearchIQ.")),
    "GEO-S2": dict(subcategory="Sourceworthiness", recommendation_type="Strategic Improvement", difficulty="Moderate", who_fixes="Content / SME", scope="page",
        what_it_means="The page is long but mostly generic — it lacks distinctive first-party information (original data, real examples, operational detail, expertise). Long is not the same as comprehensive.",
        why_it_matters="Generic content gives readers and generative systems no reason to prefer or cite this page over any other.",
        fix_steps=_steps("Identify what only your business can say about this topic.", "Add at least one unique element: real numbers, an operational detail, a named-expert insight or a case example.", "Replace filler sentences with specifics.", "Re-run OmniSearchIQ.")),
    "GEO-S3": dict(subcategory="Entity Clarity", recommendation_type="Review Required", difficulty="Easy", who_fixes="Content / SEO", scope="page",
        what_it_means="The page names important entities (a place, product, organisation) without explaining what they are or how they relate to the topic — mentioning an entity is not the same as explaining it.",
        why_it_matters="Clear entity relationships help search and AI systems understand and attribute your content.",
        fix_steps=_steps("Review the entities listed below.", "Add a sentence explaining what each is and how it connects to this page's service/topic/location.", "Use consistent naming across the site.", "Ensure any schema agrees with the visible text.", "Re-run OmniSearchIQ.")),
    "FACT-1": dict(subcategory="Factual Consistency", recommendation_type="Review Required", difficulty="Easy", who_fixes="Content / SME", scope="sitewide", tab="GEO & AI",
        what_it_means="The same real-world fact (for example the founding year) is stated differently on different pages.",
        why_it_matters="Contradictory facts reduce trust and confuse the entity profile that search and AI systems build about you. OmniSearchIQ flags the contradiction but does not assume which value is correct.",
        fix_steps=_steps("Review the conflicting values listed below.", "Confirm the correct value with the business.", "Update every page (and schema) to state it consistently.", "Re-run OmniSearchIQ.")),
    "TPL-1": dict(subcategory="Unique Value", recommendation_type="Strategic Improvement", difficulty="Moderate", who_fixes="Content / SME", scope="page", tab="Content",
        what_it_means="Most of this page repeats sitewide template content; very little is unique to this specific page. Content existing is not the same as content being distinctive.",
        why_it_matters="Near-identical templated pages compete with each other and give users and search engines no reason to prefer this one.",
        fix_steps=_steps("Identify what is genuinely unique about this page (its location, audience, specifics).", "Add page-specific detail: local amenities, access, who it suits, real features.", "Reduce reliance on the shared template block.", "Re-run OmniSearchIQ — it re-checks unique value, not just length.")),
    "LINK-CTX": dict(subcategory="Contextual Linking", recommendation_type="Direct Fix", difficulty="Easy", who_fixes="Content / SEO", scope="page", tab="Internal Links",
        what_it_means="A supporting page (guide/article) in a topic cluster does not link to the cluster's commercial destination page. A link existing elsewhere is not the same as a relevant contextual link here.",
        why_it_matters="Contextual links guide users from evaluation to decision and pass topical authority to the page that should rank commercially.",
        fix_steps=_steps("Open the supporting page below.", "Add a contextual link to the destination page using descriptive anchor text (not 'click here').", "Place it where the topic is discussed, not only in a footer.", "Re-run OmniSearchIQ.")),
}


def rule_tab(rule_id, category):
    m = RULE_META.get(rule_id, {})
    return m.get("tab") or CATEGORY_TAB.get(category, "Issues")


def occurrence_count_for(rule_id, issue):
    """How many findings a single occurrence represents (e.g. image count)."""
    key = OCCURRENCE_UNIT.get(rule_id)
    if key:
        ev = issue.get("evidence") or {}
        try:
            return int(ev.get(key) or ev.get("total") or 1) if key == "missing_alt" else 1
        except Exception:
            return 1
    return 1
