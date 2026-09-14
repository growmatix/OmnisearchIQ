"""Phase 2B scoring sanity scenarios (deterministic, no DB, no AI)."""
from omnisearchiq.v2 import scoring_v21 as sc


def mk(cid, cat, sub, etype, verdict, affected=0, scope="site", w=4):
    return {"checkpoint_id": cid, "category": cat, "subcategory": sub, "evaluation_type": etype,
            "verdict": verdict, "affected_count": affected, "scope": scope,
            "name": cid, "recommended_action": "fix " + cid, "impact_weight": w}


def pages(n=20):
    return [{"page_identity": {"normalized_url": f"https://x.com/p{i}"},
             "main_content": {"word_count": 400}, "metadata": {}, "schema": [],
             "location_signals": {}, "architecture": {}} for i in range(n)]


def score(results, n=20):
    return sc.compute(results, pages(n), {"site_intelligence": {}})["search_presence_score"]


# A: technically excellent, poor content/authority -> NOT exceptional
A = ([mk(f"TECH{i}", "Technical & Indexing", "Technical Health", "DETERMINISTIC", "PASS") for i in range(6)]
     + [mk(f"CONTENT.{i}", "Content", "Quality", "CONTEXTUAL", "POOR") for i in range(5)]
     + [mk(f"AEO.{i}", "AEO", "Answers", "CONTEXTUAL", "POOR") for i in range(4)]
     + [mk("TOPIC.OWNERSHIP", "Topical Authority", "Clusters", "SITE_LEVEL", "POOR")])
print("A tech-excellent/content-poor:", score(A), "-> expect NOT >=90")

# B: strong content but major crawl/index failures -> NOT exceptional
B = ([mk(f"CONTENT.{i}", "Content", "Quality", "CONTEXTUAL", "EXCELLENT") for i in range(5)]
     + [mk(f"AEO.{i}", "AEO", "Answers", "CONTEXTUAL", "STRONG") for i in range(4)]
     + [mk("TECH.HTTP.STATUS_HEALTH", "Technical & Indexing", "Technical Health", "DETERMINISTIC", "FAIL", 18, "site")]
     + [mk("INDEX.INDEXABILITY", "Technical & Indexing", "Indexability", "DETERMINISTIC", "FAIL", 15, "site")]
     + [mk(f"TECH.x{i}", "Technical & Indexing", "Technical Health", "DETERMINISTIC", "FAIL", 20, "site") for i in range(4)])
print("B content-strong/crawl-fail:", score(B), "-> expect NOT >=90")

# C: mostly good, several medium issues -> Good/Strong range
C = ([mk(f"TECH{i}", "Technical & Indexing", "Technical Health", "DETERMINISTIC", "PASS") for i in range(5)]
     + [mk(f"WARN{i}", "On-Page SEO", "Titles", "DETERMINISTIC", "WARNING", 3, "page") for i in range(3)]
     + [mk(f"CONTENT.{i}", "Content", "Quality", "CONTEXTUAL", "STRONG") for i in range(4)]
     + [mk(f"AEO.{i}", "AEO", "Answers", "CONTEXTUAL", "ADEQUATE") for i in range(3)]
     + [mk("SEM.1", "Semantic SEO", "Semantics", "CONTEXTUAL", "STRONG")])
print("C mostly-good:", score(C), "-> expect ~70-89")

# D: many external-data-required -> not destroyed
D = ([mk(f"TECH{i}", "Technical & Indexing", "Technical Health", "DETERMINISTIC", "PASS") for i in range(5)]
     + [mk(f"CONTENT.{i}", "Content", "Quality", "CONTEXTUAL", "STRONG") for i in range(4)]
     + [mk(f"OFFPAGE.EXTERNAL_METRICS", "Authority & Journey", "Off-Page Readiness", "EXTERNAL_DATA_REQUIRED", "EXTERNAL_DATA_REQUIRED") ]
     + [mk(f"EXT{i}", "Authority & Journey", "Off-Page Readiness", "EXTERNAL_DATA_REQUIRED", "EXTERNAL_DATA_REQUIRED") for i in range(5)])
print("D external-data:", score(D), "-> expect healthy, not destroyed")

# E: llms.txt absent only -> negligible penalty
E1 = [mk(f"TECH{i}", "Technical & Indexing", "Technical Health", "DETERMINISTIC", "PASS") for i in range(5)] \
     + [mk(f"CONTENT.{i}", "Content", "Quality", "CONTEXTUAL", "STRONG") for i in range(4)]
E2 = E1 + [mk("LLMS.READINESS", "GEO & AI Readiness", "AI Readiness", "EXTERNAL_DATA_REQUIRED", "OPPORTUNITY")]
print("E llms.txt present-vs-absent:", score(E1), "vs", score(E2), "-> expect ~equal")

# F: one template issue affecting 50 pages -> meaningful but non-linear
F = ([mk(f"TECH{i}", "Technical & Indexing", "Technical Health", "DETERMINISTIC", "PASS") for i in range(5)]
     + [mk(f"CONTENT.{i}", "Content", "Quality", "CONTEXTUAL", "STRONG") for i in range(4)]
     + [mk("DIFF.LOCATION_SUBSTITUTION", "Content", "Differentiation", "TEMPLATE_LEVEL", "WARNING", 50, "template")])
print("F template-50pages:", score(F, n=60), "-> expect meaningful but not collapse")

# G: same root issue across 4 categories -> no quadruple penalty (dedup)
G = ([mk(f"TECH{i}", "Technical & Indexing", "Technical Health", "DETERMINISTIC", "PASS") for i in range(5)]
     + [mk(f"CONTENT.{i}", "Content", "Quality", "CONTEXTUAL", "STRONG") for i in range(4)]
     # orphan root referenced in 4 places; only Internal Linking primary counts, rest demoted/supporting
     + [mk("CRAWL.ORPHAN_IMPORTANT", "Technical & Indexing", "Crawlability", "CROSS_PAGE", "WARNING", 10, "site")]
     + [mk("LINK.UNDERLINKED_IMPORTANT", "Internal Linking", "Authority", "CROSS_PAGE", "WARNING", 10, "site")]
     + [mk("TOPIC.ISOLATED_PAGES", "Topical Authority", "Clusters", "CROSS_PAGE", "WARNING", 10, "site")])
print("G root-cause dedup:", score(G), "(orphan counted once as Internal Linking primary)")
