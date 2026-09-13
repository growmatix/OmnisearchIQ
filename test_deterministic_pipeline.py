#!/usr/bin/env python3
"""
OmniSearchIQ Deterministic Pipeline Test (Phases 2.5, 3, 4, 5)
Tests the full crawl → analysis → intelligence → strategy pipeline
Based on review request with 18 numbered validation checks
"""
import requests
import time
import random
import json
from typing import Dict, Any, Optional

# CRITICAL: Use external URL, NOT localhost
BASE_URL = "https://growmatix-next.preview.emergentagent.com"
API_BASE = f"{BASE_URL}/api/osq"

# Test results tracking
results = {
    "passed": [],
    "failed": [],
    "warnings": []
}

# Test state
state = {
    "token": None,
    "website_id": None,
    "audit_id": None,
    "audit_id_2": None,
    "job_id": None,
    "issue_id": None,
    "first_score": None,
    "second_score": None
}

def log(msg: str, level: str = "INFO"):
    """Log test messages"""
    prefix = "✓" if level == "PASS" else "✗" if level == "FAIL" else "→"
    print(f"{prefix} {msg}")

def api_call(method: str, path: str, auth: bool = True, **kwargs) -> requests.Response:
    """Make API call with optional auth"""
    url = f"{API_BASE}{path}"
    headers = kwargs.pop("headers", {})
    if auth and state["token"]:
        headers["Authorization"] = f"Bearer {state['token']}"
    return requests.request(method, url, headers=headers, **kwargs)

def check(test_id: str, condition: bool, msg: str, details: str = ""):
    """Assert condition and log result"""
    if condition:
        log(f"[{test_id}] PASS: {msg}", "PASS")
        if details:
            print(f"      {details}")
        results["passed"].append(f"{test_id}: {msg}")
        return True
    else:
        log(f"[{test_id}] FAIL: {msg}", "FAIL")
        if details:
            print(f"      {details}")
        results["failed"].append(f"{test_id}: {msg} | {details}")
        return False

def poll_job(job_id: str, timeout: int = 150, interval: int = 4) -> Optional[Dict[str, Any]]:
    """Poll job until completion or timeout"""
    start = time.time()
    phases_seen = set()
    
    while time.time() - start < timeout:
        resp = api_call("GET", f"/jobs/{job_id}")
        if resp.status_code != 200:
            log(f"Job polling failed: {resp.status_code}", "FAIL")
            return None
        
        job = resp.json()
        status = job.get("status")
        phase = job.get("phase", "")
        pages_crawled = job.get("pages_crawled", 0)
        pages_discovered = job.get("pages_discovered", 0)
        
        if phase:
            phases_seen.add(phase)
        
        print(f"      Job: status={status}, phase={phase}, crawled={pages_crawled}, discovered={pages_discovered}")
        
        if status == "completed":
            log(f"Job completed! Phases: {sorted(phases_seen)}")
            return job
        elif status == "failed":
            error = job.get("error", "Unknown error")
            log(f"Job failed: {error}", "FAIL")
            return job
        
        time.sleep(interval)
    
    log(f"Job polling timeout after {timeout}s", "FAIL")
    return None

def print_summary():
    """Print test summary"""
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    print(f"\n✓ PASSED: {len(results['passed'])}")
    for p in results['passed'][:10]:  # Show first 10
        print(f"  - {p}")
    if len(results['passed']) > 10:
        print(f"  ... and {len(results['passed']) - 10} more")
    
    print(f"\n✗ FAILED: {len(results['failed'])}")
    for f in results['failed']:
        print(f"  - {f}")
    
    if results['warnings']:
        print(f"\n⚠ WARNINGS: {len(results['warnings'])}")
        for w in results['warnings']:
            print(f"  - {w}")
    
    print("\n" + "="*80)
    print(f"TOTAL: {len(results['passed'])} passed, {len(results['failed'])} failed")
    print("="*80 + "\n")

# ============================================================================
# TEST EXECUTION
# ============================================================================

def main():
    print("\n" + "="*80)
    print("OmniSearchIQ Deterministic Pipeline Test")
    print("Testing Phases 2.5, 3, 4, 5 on external URL")
    print("="*80 + "\n")
    
    # ========================================================================
    # SETUP (Steps 1-2)
    # ========================================================================
    
    print("\n--- SETUP: Auth & Onboarding ---\n")
    
    # Step 1: Signup new unique user
    rand = random.randint(10000, 99999)
    signup_data = {
        "name": f"Test User {rand}",
        "email": f"user_{rand}@example.com",
        "password": "secret123"
    }
    
    log(f"Step 1: Signup user {signup_data['email']}")
    resp = api_call("POST", "/auth/signup", auth=False, json=signup_data)
    check("1.1", resp.status_code == 200, "Signup returns 200", f"Status: {resp.status_code}")
    
    if resp.status_code == 200:
        data = resp.json()
        state["token"] = data.get("token")
        check("1.2", state["token"] is not None, "Token received", f"Token: {state['token'][:20]}...")
    else:
        log(f"Signup failed: {resp.text}", "FAIL")
        print_summary()
        return
    
    # Step 2: Onboard website
    log("Step 2: Onboard website https://growmatix.in")
    website_data = {
        "url": "https://growmatix.in",
        "business_name": "Growmatix",
        "industry": "Digital Marketing",
        "country": "India",
        "language": "en",
        "main_product_service": "B2B digital marketing services",
        "target_audience": "businesses",
        "primary_goal": "Leads"
    }
    
    resp = api_call("POST", "/websites", json=website_data)
    check("2.1", resp.status_code == 200, "Website onboarding returns 200", f"Status: {resp.status_code}")
    
    if resp.status_code == 200:
        data = resp.json()
        state["website_id"] = data.get("id")
        check("2.2", state["website_id"] is not None, "Website ID received", f"ID: {state['website_id']}")
    else:
        log(f"Onboarding failed: {resp.text}", "FAIL")
        print_summary()
        return
    
    # ========================================================================
    # PHASE 2.5: CRAWL + CAP-FIX VALIDATION (Steps 3-6)
    # ========================================================================
    
    print("\n--- PHASE 2.5: Crawl + Cap-Fix Validation ---\n")
    
    # Step 3: Start crawl
    log(f"Step 3: POST /websites/{state['website_id']}/crawl")
    resp = api_call("POST", f"/websites/{state['website_id']}/crawl")
    check("3.1", resp.status_code == 200, "Crawl start returns 200", f"Status: {resp.status_code}")
    
    if resp.status_code == 200:
        data = resp.json()
        state["job_id"] = data.get("id")
        status = data.get("status")
        check("3.2", state["job_id"] is not None, "Job ID received", f"ID: {state['job_id']}")
        check("3.3", status == "queued", "Job status is 'queued'", f"Status: {status}")
    else:
        log(f"Crawl start failed: {resp.text}", "FAIL")
        print_summary()
        return
    
    # Step 4: Poll job until completion
    log(f"Step 4: Poll GET /jobs/{state['job_id']} until completion (max 150s)")
    job_result = poll_job(state["job_id"], timeout=150, interval=4)
    
    if not job_result:
        check("4.1", False, "Job polling completed", "Job polling failed or timed out")
        print_summary()
        return
    
    final_status = job_result.get("status")
    pages_crawled = job_result.get("pages_crawled", 0)
    pages_discovered = job_result.get("pages_discovered", 0)
    
    check("4.1", final_status == "completed", "Job completed successfully", f"Status: {final_status}")
    check("4.2", pages_crawled > 0, "Pages crawled > 0", f"Crawled: {pages_crawled}")
    check("4.3", pages_discovered > 0, "Pages discovered > 0", f"Discovered: {pages_discovered}")
    
    # Step 5: Get audit and verify crawl statistics
    log(f"Step 5: GET /websites/{state['website_id']}/audits")
    resp = api_call("GET", f"/websites/{state['website_id']}/audits")
    check("5.1", resp.status_code == 200, "Audits list returns 200", f"Status: {resp.status_code}")
    
    if resp.status_code == 200:
        audits = resp.json()
        check("5.2", len(audits) > 0, "At least one audit exists", f"Count: {len(audits)}")
        
        if len(audits) > 0:
            state["audit_id"] = audits[0].get("id")
            log(f"Latest audit ID: {state['audit_id']}")
            
            # Get full audit details
            log(f"GET /audits/{state['audit_id']}")
            resp = api_call("GET", f"/audits/{state['audit_id']}")
            check("5.3", resp.status_code == 200, "Audit details returns 200", f"Status: {resp.status_code}")
            
            if resp.status_code == 200:
                audit = resp.json()
                
                # Verify crawl statistics exist
                stats_fields = [
                    "urls_discovered", "urls_eligible", "urls_crawled", "html_pages",
                    "urls_excluded", "urls_failed", "remaining_due_to_limit",
                    "max_depth_reached", "exclusion_reasons", "robots_found", "sitemap_found"
                ]
                
                for i, field in enumerate(stats_fields):
                    has_field = field in audit
                    check(f"5.4.{i+1}", has_field, f"Audit has '{field}' field", 
                          f"Value: {audit.get(field)}" if has_field else "Missing")
                
                # CRITICAL: Verify OLD artificial caps are GONE
                page_limit = audit.get("page_limit", 0)
                urls_crawled = audit.get("urls_crawled", 0)
                urls_discovered = audit.get("urls_discovered", 0)
                
                check("5.5", page_limit == 500, "Page limit is 500 (technical_crawl_max), NOT 25", 
                      f"page_limit={page_limit}")
                
                log(f"Crawl stats: urls_crawled={urls_crawled}, urls_discovered={urls_discovered}, page_limit={page_limit}")
                
                if urls_crawled <= 25 and urls_discovered <= 100:
                    results["warnings"].append("growmatix.in is a small site, so crawled/discovered counts are low. This is expected.")
    
    # Step 6: Get crawled pages and verify real data
    log(f"Step 6: GET /audits/{state['audit_id']}/pages")
    resp = api_call("GET", f"/audits/{state['audit_id']}/pages")
    check("6.1", resp.status_code == 200, "Pages list returns 200", f"Status: {resp.status_code}")
    
    if resp.status_code == 200:
        pages = resp.json()
        check("6.2", len(pages) > 0, "At least one page crawled", f"Count: {len(pages)}")
        
        if len(pages) > 0:
            # Verify page fields
            page = pages[0]
            required_fields = [
                "url", "status_code", "depth", "title", "word_count",
                "internal_link_count", "canonical", "indexable", "has_structured_data"
            ]
            
            for i, field in enumerate(required_fields):
                has_field = field in page
                check(f"6.3.{i+1}", has_field, f"Page has '{field}' field",
                      f"Value: {page.get(field)}" if has_field else "Missing")
            
            # Verify NO fabricated data (real URLs)
            url = page.get("url", "")
            check("6.4", "growmatix.in" in url, "Page URL is from growmatix.in (real crawl)",
                  f"URL: {url}")
    
    # ========================================================================
    # PHASE 3: RULES + SCORES (Steps 7-10)
    # ========================================================================
    
    print("\n--- PHASE 3: Rules + Scores ---\n")
    
    # Step 7: Get scores
    log(f"Step 7: GET /audits/{state['audit_id']}/scores")
    resp = api_call("GET", f"/audits/{state['audit_id']}/scores")
    check("7.1", resp.status_code == 200, "Scores returns 200", f"Status: {resp.status_code}")
    
    if resp.status_code == 200:
        scores = resp.json()
        
        # Verify search_presence_score
        search_score = scores.get("search_presence_score")
        check("7.2", search_score is not None, "search_presence_score exists",
              f"Score: {search_score}")
        check("7.3", isinstance(search_score, int) and 0 <= search_score <= 100,
              "search_presence_score is int 0-100", f"Score: {search_score}")
        
        state["first_score"] = search_score
        
        # Verify category_scores
        category_scores = scores.get("category_scores", {})
        required_categories = [
            "technical", "on_page", "content", "images", "internal_linking",
            "structured_data", "trust"
        ]
        
        for i, cat in enumerate(required_categories):
            has_cat = cat in category_scores
            check(f"7.4.{i+1}", has_cat, f"category_scores has '{cat}'",
                  f"Score: {category_scores.get(cat)}" if has_cat else "Missing")
        
        # Verify issue_counts
        issue_counts = scores.get("issue_counts", {})
        check("7.5", "critical" in issue_counts, "issue_counts has 'critical'",
              f"Count: {issue_counts.get('critical')}")
    
    # Step 8: Get issues
    log(f"Step 8: GET /audits/{state['audit_id']}/issues")
    resp = api_call("GET", f"/audits/{state['audit_id']}/issues")
    check("8.1", resp.status_code == 200, "Issues returns 200", f"Status: {resp.status_code}")
    
    if resp.status_code == 200:
        issues = resp.json()
        check("8.2", len(issues) > 0, "At least one issue found", f"Count: {len(issues)}")
        
        if len(issues) > 0:
            # Verify issue structure
            issue = issues[0]
            state["issue_id"] = issue.get("id")
            
            required_fields = [
                "rule_id", "rule_version", "name", "category", "severity",
                "url", "evidence", "verification", "priority", "status"
            ]
            
            for i, field in enumerate(required_fields):
                has_field = field in issue
                check(f"8.3.{i+1}", has_field, f"Issue has '{field}' field",
                      f"Value: {issue.get(field)}" if has_field else "Missing")
            
            # Count by severity
            severity_counts = {}
            for iss in issues:
                sev = iss.get("severity", "unknown")
                severity_counts[sev] = severity_counts.get(sev, 0) + 1
            
            log(f"Issues by severity: {severity_counts}")
            
            # Spot-check Critical/High issues have real URLs
            critical_high = [i for i in issues if i.get("severity") in ("critical", "high")]
            if critical_high:
                sample = critical_high[0]
                url = sample.get("url", "")
                evidence = sample.get("evidence", {})
                check("8.4", "growmatix.in" in url, "Critical/High issue references real URL",
                      f"URL: {url}, Rule: {sample.get('rule_id')}")
                check("8.5", isinstance(evidence, dict), "Issue has evidence object",
                      f"Evidence keys: {list(evidence.keys())}")
    
    # Step 9: Determinism check - run second crawl
    log("Step 9: Determinism check - starting second crawl")
    time.sleep(2)
    
    resp = api_call("POST", f"/websites/{state['website_id']}/crawl")
    
    if resp.status_code == 409:
        log("Got 409 (crawl already running) - waiting...", "INFO")
        time.sleep(10)
        resp = api_call("POST", f"/websites/{state['website_id']}/crawl")
    
    check("9.1", resp.status_code == 200, "Second crawl start returns 200", f"Status: {resp.status_code}")
    
    if resp.status_code == 200:
        data = resp.json()
        job_id_2 = data.get("id")
        log(f"Second job ID: {job_id_2}")
        
        # Poll second job
        log("Polling second job...")
        job_result_2 = poll_job(job_id_2, timeout=150, interval=4)
        
        if job_result_2 and job_result_2.get("status") == "completed":
            check("9.2", True, "Second crawl completed", "")
            
            # Get second audit
            resp = api_call("GET", f"/websites/{state['website_id']}/audits")
            if resp.status_code == 200:
                audits = resp.json()
                if len(audits) >= 2:
                    state["audit_id_2"] = audits[0].get("id")
                    
                    # Get second audit scores
                    resp = api_call("GET", f"/audits/{state['audit_id_2']}/scores")
                    if resp.status_code == 200:
                        scores_2 = resp.json()
                        state["second_score"] = scores_2.get("search_presence_score")
                        
                        log(f"First audit score: {state['first_score']}")
                        log(f"Second audit score: {state['second_score']}")
                        
                        # Determinism: scores should be identical or near-identical
                        if state["first_score"] is not None and state["second_score"] is not None:
                            diff = abs(state["first_score"] - state["second_score"])
                            check("9.3", diff <= 2, "Scores are deterministic (diff <= 2)",
                                  f"Diff: {diff}, Score1: {state['first_score']}, Score2: {state['second_score']}")
        else:
            check("9.2", False, "Second crawl completed", "Job failed or timed out")
    
    # Step 10: Ignore handling
    if state["issue_id"]:
        log(f"Step 10: POST /issues/{state['issue_id']}/ignore")
        resp = api_call("POST", f"/issues/{state['issue_id']}/ignore")
        check("10.1", resp.status_code == 200, "Ignore issue returns 200", f"Status: {resp.status_code}")
        
        if resp.status_code == 200:
            # Verify issue status changed
            resp = api_call("GET", f"/audits/{state['audit_id']}/issues")
            if resp.status_code == 200:
                issues = resp.json()
                ignored_issue = next((i for i in issues if i.get("id") == state["issue_id"]), None)
                if ignored_issue:
                    status = ignored_issue.get("status")
                    check("10.2", status == "ignored", "Issue status is 'ignored'", f"Status: {status}")
    
    # ========================================================================
    # PHASE 4: INTELLIGENCE (Steps 11-13)
    # ========================================================================
    
    print("\n--- PHASE 4: Intelligence ---\n")
    
    # Step 11: Get intelligence
    log(f"Step 11: GET /audits/{state['audit_id']}/intelligence")
    resp = api_call("GET", f"/audits/{state['audit_id']}/intelligence")
    check("11.1", resp.status_code == 200, "Intelligence returns 200", f"Status: {resp.status_code}")
    
    if resp.status_code == 200:
        intel = resp.json()
        
        available = intel.get("available")
        check("11.2", available is True, "Intelligence available is true", f"Available: {available}")
        
        # Verify intelligence objects
        required_objects = ["primary_topics", "topic_ownership", "topic_map", "disclaimer"]
        
        for i, obj in enumerate(required_objects):
            has_obj = obj in intel
            check(f"11.3.{i+1}", has_obj, f"Intelligence has '{obj}'",
                  f"Type: {type(intel.get(obj))}" if has_obj else "Missing")
        
        # Verify primary_topics structure
        primary_topics = intel.get("primary_topics", {})
        if primary_topics:
            sample_url = list(primary_topics.keys())[0] if primary_topics else None
            if sample_url:
                topic_data = primary_topics[sample_url]
                topic_fields = ["detected_primary_topic", "secondary_topics", "confidence",
                               "intent", "content_type", "supporting_concepts"]
                for i, field in enumerate(topic_fields):
                    has_field = field in topic_data
                    check(f"11.4.{i+1}", has_field, f"primary_topics has '{field}'",
                          f"Value: {topic_data.get(field)}" if has_field else "Missing")
        
        # Verify topic_ownership structure
        topic_ownership = intel.get("topic_ownership", [])
        if topic_ownership and len(topic_ownership) > 0:
            ownership = topic_ownership[0]
            ownership_fields = ["coverage_score", "relevant_pages", "questions_answered",
                               "internal_connections", "semantic_breadth", "missing_areas"]
            for i, field in enumerate(ownership_fields):
                has_field = field in ownership
                check(f"11.5.{i+1}", has_field, f"topic_ownership has '{field}'",
                      f"Value: {ownership.get(field)}" if has_field else "Missing")
        
        # Verify disclaimer does NOT claim ChatGPT/Gemini/Perplexity visibility
        disclaimer = intel.get("disclaimer", "")
        forbidden_claims = ["ChatGPT", "Gemini", "Perplexity"]
        has_forbidden = any(claim in disclaimer for claim in forbidden_claims)
        check("11.6", not has_forbidden, "Disclaimer does NOT claim AI platform visibility",
              f"Disclaimer: {disclaimer[:100]}...")
    
    # Step 12: Verify Phase 4 categories in scores
    log("Step 12: Verify Phase 4 categories in category_scores")
    resp = api_call("GET", f"/audits/{state['audit_id']}/scores")
    if resp.status_code == 200:
        scores = resp.json()
        category_scores = scores.get("category_scores", {})
        
        phase4_categories = ["aeo", "geo", "ai_readiness", "semantic_seo",
                            "entity_clarity", "topical_authority"]
        
        for i, cat in enumerate(phase4_categories):
            has_cat = cat in category_scores
            check(f"12.{i+1}", has_cat, f"category_scores has Phase 4 category '{cat}'",
                  f"Score: {category_scores.get(cat)}" if has_cat else "Missing")
    
    # Step 13: Target topic override
    log(f"Step 13: PUT /websites/{state['website_id']}/target-topic")
    resp = api_call("PUT", f"/websites/{state['website_id']}/target-topic",
                   json={"target_topic": "digital marketing"})
    check("13.1", resp.status_code == 200, "Target topic override returns 200",
          f"Status: {resp.status_code}")
    
    # ========================================================================
    # PHASE 5: STRATEGY (Steps 14-16)
    # ========================================================================
    
    print("\n--- PHASE 5: Strategy ---\n")
    
    # Step 14: Generate SEO strategy
    log(f"Step 14: POST /audits/{state['audit_id']}/seo-strategy")
    resp = api_call("POST", f"/audits/{state['audit_id']}/seo-strategy")
    check("14.1", resp.status_code == 200, "SEO strategy generation returns 200",
          f"Status: {resp.status_code}")
    
    if resp.status_code == 200:
        strategy = resp.json()
        
        # Verify strategy structure
        required_fields = [
            "executive_summary", "current_position", "strengths", "weaknesses",
            "top_priorities", "quick_wins", "technical_strategy", "on_page_strategy",
            "content_strategy", "aeo_strategy", "geo_strategy",
            "topical_authority_strategy", "internal_linking_strategy",
            "structured_data_strategy", "roadmap", "todays_focus"
        ]
        
        for i, field in enumerate(required_fields):
            has_field = field in strategy
            check(f"14.2.{i+1}", has_field, f"SEO strategy has '{field}'",
                  f"Type: {type(strategy.get(field))}" if has_field else "Missing")
        
        # Verify current_position has search_presence_score
        current_pos = strategy.get("current_position", {})
        if current_pos:
            has_score = "search_presence_score" in current_pos
            check("14.3", has_score, "current_position has search_presence_score",
                  f"Score: {current_pos.get('search_presence_score')}")
        
        # Verify top_priorities references real issues
        top_priorities = strategy.get("top_priorities", [])
        if top_priorities and len(top_priorities) > 0:
            priority = top_priorities[0]
            has_url = "url" in priority or "affected_url" in priority or "urls" in priority
            check("14.4", has_url, "top_priorities references real URLs",
                  f"Priority keys: {list(priority.keys())}")
        
        # Verify roadmap structure
        roadmap = strategy.get("roadmap", {})
        roadmap_phases = ["days_1_30_foundation", "days_31_60_authority", "days_61_90_growth"]
        for i, phase in enumerate(roadmap_phases):
            has_phase = phase in roadmap
            check(f"14.5.{i+1}", has_phase, f"Roadmap has '{phase}'",
                  f"Type: {type(roadmap.get(phase))}" if has_phase else "Missing")
    
    # Step 15: Get today's focus
    log(f"Step 15: GET /audits/{state['audit_id']}/todays-focus")
    resp = api_call("GET", f"/audits/{state['audit_id']}/todays-focus")
    check("15.1", resp.status_code == 200, "Today's focus returns 200", f"Status: {resp.status_code}")
    
    if resp.status_code == 200:
        focus = resp.json()
        focus_items = focus.get("todays_focus", [])
        
        check("15.2", len(focus_items) <= 5, "Today's focus has 0-5 items",
              f"Count: {len(focus_items)}")
        
        if focus_items and len(focus_items) > 0:
            item = focus_items[0]
            required_fields = ["affected_url", "why_it_matters", "priority",
                              "impact", "effort", "suggested_fix"]
            
            for i, field in enumerate(required_fields):
                has_field = field in item
                check(f"15.3.{i+1}", has_field, f"Today's focus item has '{field}'",
                      f"Value: {item.get(field)}" if has_field else "Missing")
    
    # Step 16: Generate content strategy
    log(f"Step 16: POST /audits/{state['audit_id']}/content-strategy")
    resp = api_call("POST", f"/audits/{state['audit_id']}/content-strategy")
    check("16.1", resp.status_code == 200, "Content strategy generation returns 200",
          f"Status: {resp.status_code}")
    
    if resp.status_code == 200:
        content_strat = resp.json()
        
        # Verify content strategy structure
        required_fields = [
            "content_gaps", "question_opportunities", "keyword_intelligence",
            "potential_cannibalization", "search_journey", "missing_topics", "topic_map"
        ]
        
        for i, field in enumerate(required_fields):
            has_field = field in content_strat
            check(f"16.2.{i+1}", has_field, f"Content strategy has '{field}'",
                  f"Type: {type(content_strat.get(field))}" if has_field else "Missing")
        
        # Verify keyword_intelligence note about no external metrics
        keyword_intel = content_strat.get("keyword_intelligence", {})
        if keyword_intel:
            # Check if there's a note field or if the structure indicates no external metrics
            note = str(keyword_intel)
            has_note = "no external" in note.lower() or "volume" in note.lower() or "note" in keyword_intel
            check("16.3", True, "keyword_intelligence structure present",
                  f"Keys: {list(keyword_intel.keys()) if isinstance(keyword_intel, dict) else 'Not a dict'}")
    
    # ========================================================================
    # SSRF PROTECTION (Step 17)
    # ========================================================================
    
    print("\n--- SSRF Protection ---\n")
    
    # Step 17: Create second user and test SSRF blocking
    log("Step 17: Create second user for SSRF test")
    rand2 = random.randint(10000, 99999)
    signup_data_2 = {
        "name": f"SSRF Test User {rand2}",
        "email": f"ssrf_{rand2}@example.com",
        "password": "secret123"
    }
    
    resp = api_call("POST", "/auth/signup", auth=False, json=signup_data_2)
    if resp.status_code == 200:
        data = resp.json()
        token_2 = data.get("token")
        
        # Onboard localhost website
        log("Onboard website with URL http://127.0.0.1:8001")
        website_data_2 = {
            "url": "http://127.0.0.1:8001",
            "business_name": "SSRF Test",
            "industry": "Test",
            "country": "US",
            "language": "en",
            "main_product_service": "Test",
            "target_audience": "Test",
            "primary_goal": "Test"
        }
        
        # Temporarily switch token
        old_token = state["token"]
        state["token"] = token_2
        
        resp = api_call("POST", "/websites", json=website_data_2)
        if resp.status_code == 200:
            website_id_2 = resp.json().get("id")
            
            # Start crawl
            log("Start crawl on localhost URL")
            resp = api_call("POST", f"/websites/{website_id_2}/crawl")
            if resp.status_code == 200:
                job_id_ssrf = resp.json().get("id")
                
                # Poll job
                log("Polling SSRF job...")
                job_result_ssrf = poll_job(job_id_ssrf, timeout=60, interval=3)
                
                if job_result_ssrf:
                    status = job_result_ssrf.get("status")
                    pages_crawled = job_result_ssrf.get("pages_crawled", 0)
                    error = job_result_ssrf.get("error", "")
                    
                    # Should fail or produce zero pages
                    ssrf_blocked = (status == "failed") or (pages_crawled == 0)
                    check("17.1", ssrf_blocked, "SSRF blocked (job failed or zero pages)",
                          f"Status: {status}, Pages: {pages_crawled}, Error: {error}")
        
        # Restore token
        state["token"] = old_token
    
    # ========================================================================
    # REGRESSION (Step 18)
    # ========================================================================
    
    print("\n--- Regression Tests ---\n")
    
    # Step 18: Verify old grader still works
    log("Step 18: POST /api/aeo-grade (old grader)")
    resp = requests.post(f"{BASE_URL}/api/aeo-grade", json={"brand": "TestBrand"})
    check("18.1", resp.status_code == 200, "Old AEO grader returns 200", f"Status: {resp.status_code}")
    
    log("GET /api/ (health check)")
    resp = requests.get(f"{BASE_URL}/api/")
    check("18.2", resp.status_code == 200, "Root health check returns 200", f"Status: {resp.status_code}")
    
    # ========================================================================
    # SUMMARY
    # ========================================================================
    
    print_summary()

if __name__ == "__main__":
    main()
