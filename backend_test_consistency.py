#!/usr/bin/env python3
"""
OmniSearchIQ Crawl Statistics CONSISTENCY BUG FIX Verification Test

This test verifies the fix for:
1. Eligible=0 while Crawled>0 bug (urls_eligible must equal urls_crawled + remaining_due_to_limit)
2. Inflated excluded count bug (unique_urls_excluded must count UNIQUE URLs, not events)
3. External URLs appearing in analyzed-pages view (must only appear in excluded view)
"""
import requests
import time
import random
import json
from urllib.parse import urlparse

# Backend URL from environment
BACKEND_URL = "https://growmatix-next.preview.emergentagent.com/api/osq"

def log(msg):
    print(f"[TEST] {msg}")

def assert_eq(actual, expected, msg):
    if actual != expected:
        raise AssertionError(f"{msg}: expected {expected}, got {actual}")

def assert_gt(actual, threshold, msg):
    if not (actual > threshold):
        raise AssertionError(f"{msg}: expected > {threshold}, got {actual}")

def assert_lte(actual, threshold, msg):
    if not (actual <= threshold):
        raise AssertionError(f"{msg}: expected <= {threshold}, got {actual}")

def assert_gte(actual, threshold, msg):
    if not (actual >= threshold):
        raise AssertionError(f"{msg}: expected >= {threshold}, got {actual}")

def assert_in(item, container, msg):
    if item not in container:
        raise AssertionError(f"{msg}: {item} not in {container}")

def assert_not_in(item, container, msg):
    if item in container:
        raise AssertionError(f"{msg}: {item} should not be in {container}")

class TestResults:
    def __init__(self):
        self.checks = []
        self.passed = 0
        self.failed = 0
    
    def add(self, name, passed, details=""):
        self.checks.append({"name": name, "passed": passed, "details": details})
        if passed:
            self.passed += 1
        else:
            self.failed += 1
    
    def print_table(self):
        print("\n" + "="*100)
        print("CONSISTENCY BUG FIX VERIFICATION RESULTS")
        print("="*100)
        print(f"{'CHECK':<60} {'STATUS':<10} {'DETAILS':<30}")
        print("-"*100)
        for check in self.checks:
            status = "✅ PASS" if check["passed"] else "❌ FAIL"
            print(f"{check['name']:<60} {status:<10} {check['details']:<30}")
        print("-"*100)
        print(f"TOTAL: {self.passed} passed, {self.failed} failed")
        print("="*100)

def main():
    results = TestResults()
    
    try:
        # Step 1: Signup unique user
        log("Step 1: Creating unique test user")
        rand = random.randint(10000, 99999)
        email = f"user_{rand}@example.com"
        signup_data = {
            "name": f"Test User {rand}",
            "email": email,
            "password": "secret123"
        }
        
        resp = requests.post(f"{BACKEND_URL}/auth/signup", json=signup_data)
        if resp.status_code != 200:
            results.add("User Signup", False, f"Status {resp.status_code}")
            results.print_table()
            return
        
        token = resp.json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        results.add("User Signup", True, f"User {email}")
        log(f"✓ User created: {email}")
        
        # Step 2: Onboard website
        log("Step 2: Onboarding website https://growmatix.in")
        website_data = {
            "url": "https://growmatix.in",
            "business_name": "GM",
            "country": "India",
            "language": "en"
        }
        
        resp = requests.post(f"{BACKEND_URL}/websites", json=website_data, headers=headers)
        if resp.status_code != 200:
            results.add("Website Onboarding", False, f"Status {resp.status_code}")
            results.print_table()
            return
        
        website_id = resp.json()["id"]
        results.add("Website Onboarding", True, f"ID: {website_id}")
        log(f"✓ Website onboarded: {website_id}")
        
        # Step 3: Start crawl and poll until completed
        log("Step 3: Starting crawl job")
        resp = requests.post(f"{BACKEND_URL}/websites/{website_id}/crawl", headers=headers)
        if resp.status_code != 200:
            results.add("Crawl Job Start", False, f"Status {resp.status_code}")
            results.print_table()
            return
        
        job_id = resp.json()["id"]
        results.add("Crawl Job Start", True, f"Job ID: {job_id}")
        log(f"✓ Crawl job started: {job_id}")
        
        # Poll job until completed
        log("Polling job status (max 150s)...")
        max_wait = 150
        start_time = time.time()
        job_status = None
        
        while time.time() - start_time < max_wait:
            resp = requests.get(f"{BACKEND_URL}/jobs/{job_id}", headers=headers)
            if resp.status_code != 200:
                results.add("Job Polling", False, f"Status {resp.status_code}")
                results.print_table()
                return
            
            job = resp.json()
            job_status = job["status"]
            phase = job.get("phase", "")
            crawled = job.get("pages_crawled", 0)
            discovered = job.get("pages_discovered", 0)
            
            log(f"  Job status: {job_status}, phase: {phase}, crawled: {crawled}, discovered: {discovered}")
            
            if job_status == "completed":
                results.add("Job Completion", True, f"Crawled: {crawled}, Discovered: {discovered}")
                log(f"✓ Job completed successfully")
                break
            elif job_status in ["failed", "error"]:
                error = job.get("error", "Unknown error")
                results.add("Job Completion", False, f"Job failed: {error}")
                results.print_table()
                return
            
            time.sleep(3)
        
        if job_status != "completed":
            results.add("Job Completion", False, f"Timeout after {max_wait}s")
            results.print_table()
            return
        
        # Step 4: Get audit and validate statistics
        log("Step 4: Fetching audit and validating statistics")
        
        # Get latest audit
        resp = requests.get(f"{BACKEND_URL}/websites/{website_id}/audits", headers=headers)
        if resp.status_code != 200:
            results.add("Fetch Audits", False, f"Status {resp.status_code}")
            results.print_table()
            return
        
        audits = resp.json()
        if not audits:
            results.add("Fetch Audits", False, "No audits found")
            results.print_table()
            return
        
        audit_id = audits[0]["id"]
        results.add("Fetch Audits", True, f"Audit ID: {audit_id}")
        log(f"✓ Latest audit: {audit_id}")
        
        # Get audit details
        resp = requests.get(f"{BACKEND_URL}/audits/{audit_id}", headers=headers)
        if resp.status_code != 200:
            results.add("Fetch Audit Details", False, f"Status {resp.status_code}")
            results.print_table()
            return
        
        audit = resp.json()
        results.add("Fetch Audit Details", True, "")
        
        # Extract statistics
        stats = {
            "urls_discovered": audit.get("urls_discovered", 0),
            "urls_eligible": audit.get("urls_eligible", 0),
            "urls_crawled": audit.get("urls_crawled", 0),
            "html_pages": audit.get("html_pages", 0),
            "urls_excluded": audit.get("urls_excluded", 0),
            "unique_urls_excluded": audit.get("unique_urls_excluded", 0),
            "total_exclusion_events": audit.get("total_exclusion_events", 0),
            "urls_failed": audit.get("urls_failed", 0),
            "remaining_due_to_limit": audit.get("remaining_due_to_limit", 0),
            "max_depth_reached": audit.get("max_depth_reached", 0),
            "exclusion_reasons": audit.get("exclusion_reasons", {})
        }
        
        log("\n" + "="*80)
        log("AUDIT STATISTICS:")
        log("="*80)
        for key, value in stats.items():
            if key != "exclusion_reasons":
                log(f"  {key}: {value}")
        log(f"  exclusion_reasons: {json.dumps(stats['exclusion_reasons'], indent=4)}")
        log("="*80 + "\n")
        
        # CRITICAL VALIDATION 1: Eligible=0 bug must be GONE
        # urls_eligible MUST equal urls_crawled + remaining_due_to_limit
        expected_eligible = stats["urls_crawled"] + stats["remaining_due_to_limit"]
        if stats["urls_eligible"] == expected_eligible:
            results.add("BUG FIX: urls_eligible consistency", True, 
                       f"{stats['urls_eligible']} = {stats['urls_crawled']} + {stats['remaining_due_to_limit']}")
            log(f"✓ urls_eligible consistency: {stats['urls_eligible']} = {stats['urls_crawled']} + {stats['remaining_due_to_limit']}")
        else:
            results.add("BUG FIX: urls_eligible consistency", False,
                       f"Expected {expected_eligible}, got {stats['urls_eligible']}")
            log(f"✗ urls_eligible inconsistency: expected {expected_eligible}, got {stats['urls_eligible']}")
        
        # urls_eligible MUST be > 0 when urls_crawled > 0
        if stats["urls_crawled"] > 0:
            if stats["urls_eligible"] > 0:
                results.add("BUG FIX: Eligible=0 while Crawled>0 bug GONE", True,
                           f"Eligible={stats['urls_eligible']}, Crawled={stats['urls_crawled']}")
                log(f"✓ Eligible=0 bug GONE: Eligible={stats['urls_eligible']}, Crawled={stats['urls_crawled']}")
            else:
                results.add("BUG FIX: Eligible=0 while Crawled>0 bug GONE", False,
                           f"Eligible={stats['urls_eligible']}, Crawled={stats['urls_crawled']}")
                log(f"✗ Eligible=0 bug STILL EXISTS: Eligible={stats['urls_eligible']}, Crawled={stats['urls_crawled']}")
        
        # CRITICAL VALIDATION 2: unique_urls_excluded must count UNIQUE URLs, not events
        # unique_urls_excluded must be <= urls_discovered
        if stats["unique_urls_excluded"] <= stats["urls_discovered"]:
            results.add("BUG FIX: unique_urls_excluded <= urls_discovered", True,
                       f"{stats['unique_urls_excluded']} <= {stats['urls_discovered']}")
            log(f"✓ unique_urls_excluded valid: {stats['unique_urls_excluded']} <= {stats['urls_discovered']}")
        else:
            results.add("BUG FIX: unique_urls_excluded <= urls_discovered", False,
                       f"{stats['unique_urls_excluded']} > {stats['urls_discovered']}")
            log(f"✗ unique_urls_excluded invalid: {stats['unique_urls_excluded']} > {stats['urls_discovered']}")
        
        # total_exclusion_events must be present and >= unique_urls_excluded
        if "total_exclusion_events" in audit:
            if stats["total_exclusion_events"] >= stats["unique_urls_excluded"]:
                results.add("total_exclusion_events >= unique_urls_excluded", True,
                           f"{stats['total_exclusion_events']} >= {stats['unique_urls_excluded']}")
                log(f"✓ total_exclusion_events valid: {stats['total_exclusion_events']} >= {stats['unique_urls_excluded']}")
            else:
                results.add("total_exclusion_events >= unique_urls_excluded", False,
                           f"{stats['total_exclusion_events']} < {stats['unique_urls_excluded']}")
                log(f"✗ total_exclusion_events invalid: {stats['total_exclusion_events']} < {stats['unique_urls_excluded']}")
        else:
            results.add("total_exclusion_events present", False, "Field missing")
            log(f"✗ total_exclusion_events field missing")
        
        # exclusion_reasons must NOT contain "duplicate normalized URL" or "crawl page limit"
        # (those are events, not unique exclusions)
        if "duplicate normalized URL" not in stats["exclusion_reasons"]:
            results.add("BUG FIX: 'duplicate normalized URL' NOT in exclusion_reasons", True, "")
            log(f"✓ 'duplicate normalized URL' correctly NOT in exclusion_reasons")
        else:
            results.add("BUG FIX: 'duplicate normalized URL' NOT in exclusion_reasons", False,
                       f"Count: {stats['exclusion_reasons']['duplicate normalized URL']}")
            log(f"✗ 'duplicate normalized URL' incorrectly in exclusion_reasons: {stats['exclusion_reasons']['duplicate normalized URL']}")
        
        if "crawl page limit" not in stats["exclusion_reasons"]:
            results.add("BUG FIX: 'crawl page limit' NOT in exclusion_reasons", True, "")
            log(f"✓ 'crawl page limit' correctly NOT in exclusion_reasons")
        else:
            results.add("BUG FIX: 'crawl page limit' NOT in exclusion_reasons", False,
                       f"Count: {stats['exclusion_reasons']['crawl page limit']}")
            log(f"✗ 'crawl page limit' incorrectly in exclusion_reasons: {stats['exclusion_reasons']['crawl page limit']}")
        
        # Step 5: Page view separation validation
        log("\nStep 5: Validating page view separation")
        
        # Get analyzed pages (default view)
        resp = requests.get(f"{BACKEND_URL}/audits/{audit_id}/pages?view=analyzed", headers=headers)
        if resp.status_code != 200:
            results.add("Fetch Analyzed Pages", False, f"Status {resp.status_code}")
        else:
            analyzed_pages = resp.json()
            results.add("Fetch Analyzed Pages", True, f"Count: {len(analyzed_pages)}")
            log(f"✓ Fetched {len(analyzed_pages)} analyzed pages")
            
            # Validate EVERY analyzed page
            external_urls_in_analyzed = []
            non_200_399_in_analyzed = []
            non_crawled_in_analyzed = []
            
            for page in analyzed_pages:
                # Check crawled=true
                if not page.get("crawled", False):
                    non_crawled_in_analyzed.append(page["url"])
                
                # Check status_code in 200-399
                status = page.get("status_code")
                if status is None or status < 200 or status >= 400:
                    non_200_399_in_analyzed.append(f"{page['url']} (status={status})")
                
                # Check host matches growmatix.in (no external domains)
                url = page.get("url", "")
                parsed = urlparse(url)
                host = parsed.hostname or ""
                if host.startswith("www."):
                    host = host[4:]
                
                if host and host != "growmatix.in":
                    external_urls_in_analyzed.append(f"{url} (host={host})")
            
            # Report findings
            if not non_crawled_in_analyzed:
                results.add("BUG FIX: All analyzed pages have crawled=true", True, "")
                log(f"✓ All analyzed pages have crawled=true")
            else:
                results.add("BUG FIX: All analyzed pages have crawled=true", False,
                           f"{len(non_crawled_in_analyzed)} pages with crawled=false")
                log(f"✗ {len(non_crawled_in_analyzed)} analyzed pages with crawled=false")
            
            if not non_200_399_in_analyzed:
                results.add("BUG FIX: All analyzed pages have status 200-399", True, "")
                log(f"✓ All analyzed pages have status 200-399")
            else:
                results.add("BUG FIX: All analyzed pages have status 200-399", False,
                           f"{len(non_200_399_in_analyzed)} pages with invalid status")
                log(f"✗ {len(non_200_399_in_analyzed)} analyzed pages with invalid status")
                for url in non_200_399_in_analyzed[:5]:
                    log(f"    {url}")
            
            if not external_urls_in_analyzed:
                results.add("BUG FIX: NO external URLs in analyzed pages", True, "")
                log(f"✓ NO external URLs in analyzed pages (e.g., no facebook.com/twitter.com)")
            else:
                results.add("BUG FIX: NO external URLs in analyzed pages", False,
                           f"{len(external_urls_in_analyzed)} external URLs found")
                log(f"✗ {len(external_urls_in_analyzed)} external URLs found in analyzed pages:")
                for url in external_urls_in_analyzed[:10]:
                    log(f"    {url}")
        
        # Get excluded pages
        resp = requests.get(f"{BACKEND_URL}/audits/{audit_id}/pages?view=excluded", headers=headers)
        if resp.status_code != 200:
            results.add("Fetch Excluded Pages", False, f"Status {resp.status_code}")
        else:
            excluded_pages = resp.json()
            results.add("Fetch Excluded Pages", True, f"Count: {len(excluded_pages)}")
            log(f"✓ Fetched {len(excluded_pages)} excluded pages")
            
            # Validate excluded pages have excluded=true
            non_excluded_in_excluded = []
            for page in excluded_pages:
                if not page.get("excluded", False):
                    non_excluded_in_excluded.append(page["url"])
            
            if not non_excluded_in_excluded:
                results.add("All excluded pages have excluded=true", True, "")
                log(f"✓ All excluded pages have excluded=true")
            else:
                results.add("All excluded pages have excluded=true", False,
                           f"{len(non_excluded_in_excluded)} pages with excluded=false")
                log(f"✗ {len(non_excluded_in_excluded)} excluded pages with excluded=false")
        
        # Get failed pages
        resp = requests.get(f"{BACKEND_URL}/audits/{audit_id}/pages?view=failed", headers=headers)
        if resp.status_code == 200:
            failed_pages = resp.json()
            results.add("Fetch Failed Pages", True, f"Count: {len(failed_pages)}")
            log(f"✓ Fetched {len(failed_pages)} failed pages")
        else:
            results.add("Fetch Failed Pages", False, f"Status {resp.status_code}")
        
        # Get redirects
        resp = requests.get(f"{BACKEND_URL}/audits/{audit_id}/pages?view=redirects", headers=headers)
        if resp.status_code == 200:
            redirect_pages = resp.json()
            results.add("Fetch Redirect Pages", True, f"Count: {len(redirect_pages)}")
            log(f"✓ Fetched {len(redirect_pages)} redirect pages")
        else:
            results.add("Fetch Redirect Pages", False, f"Status {resp.status_code}")
        
        # Get errors
        resp = requests.get(f"{BACKEND_URL}/audits/{audit_id}/pages?view=errors", headers=headers)
        if resp.status_code == 200:
            error_pages = resp.json()
            results.add("Fetch Error Pages", True, f"Count: {len(error_pages)}")
            log(f"✓ Fetched {len(error_pages)} error pages")
        else:
            results.add("Fetch Error Pages", False, f"Status {resp.status_code}")
        
        # Step 6: Regression checks
        log("\nStep 6: Regression checks")
        
        # Check scores endpoint
        resp = requests.get(f"{BACKEND_URL}/audits/{audit_id}/scores", headers=headers)
        if resp.status_code == 200:
            scores = resp.json()
            if "search_presence_score" in scores and "category_scores" in scores:
                results.add("Regression: GET /audits/{id}/scores", True,
                           f"Score: {scores.get('search_presence_score')}")
                log(f"✓ Scores endpoint working: search_presence_score={scores.get('search_presence_score')}")
            else:
                results.add("Regression: GET /audits/{id}/scores", False, "Missing fields")
                log(f"✗ Scores endpoint missing fields")
        else:
            results.add("Regression: GET /audits/{id}/scores", False, f"Status {resp.status_code}")
        
        # Check issues endpoint
        resp = requests.get(f"{BACKEND_URL}/audits/{audit_id}/issues", headers=headers)
        if resp.status_code == 200:
            issues = resp.json()
            has_real_urls = any(issue.get("url") for issue in issues)
            results.add("Regression: GET /audits/{id}/issues", True,
                       f"Count: {len(issues)}, Has URLs: {has_real_urls}")
            log(f"✓ Issues endpoint working: {len(issues)} issues, has real URLs: {has_real_urls}")
        else:
            results.add("Regression: GET /audits/{id}/issues", False, f"Status {resp.status_code}")
        
        # Check intelligence endpoint
        resp = requests.get(f"{BACKEND_URL}/audits/{audit_id}/intelligence", headers=headers)
        if resp.status_code == 200:
            intel = resp.json()
            results.add("Regression: GET /audits/{id}/intelligence", True,
                       f"Available: {intel.get('available')}")
            log(f"✓ Intelligence endpoint working: available={intel.get('available')}")
        else:
            results.add("Regression: GET /audits/{id}/intelligence", False, f"Status {resp.status_code}")
        
        # Check health endpoint
        resp = requests.get(f"{BACKEND_URL.replace('/osq', '')}/")
        if resp.status_code == 200:
            results.add("Regression: GET /api/", True, "")
            log(f"✓ Health endpoint working")
        else:
            results.add("Regression: GET /api/", False, f"Status {resp.status_code}")
        
    except Exception as e:
        log(f"\n✗ Test failed with exception: {e}")
        import traceback
        traceback.print_exc()
        results.add("Test Execution", False, str(e))
    
    finally:
        # Print final results table
        results.print_table()
        
        # Print summary
        print("\n" + "="*100)
        print("SUMMARY OF BUG FIXES:")
        print("="*100)
        
        eligible_bug_fixed = any(c["name"] == "BUG FIX: Eligible=0 while Crawled>0 bug GONE" and c["passed"] for c in results.checks)
        excluded_bug_fixed = any(c["name"] == "BUG FIX: unique_urls_excluded <= urls_discovered" and c["passed"] for c in results.checks)
        external_bug_fixed = any(c["name"] == "BUG FIX: NO external URLs in analyzed pages" and c["passed"] for c in results.checks)
        
        print(f"1. Eligible=0 while Crawled>0 bug: {'✅ RESOLVED' if eligible_bug_fixed else '❌ NOT RESOLVED'}")
        print(f"2. Inflated excluded count bug: {'✅ RESOLVED' if excluded_bug_fixed else '❌ NOT RESOLVED'}")
        print(f"3. External URLs in analyzed pages bug: {'✅ RESOLVED' if external_bug_fixed else '❌ NOT RESOLVED'}")
        print("="*100)

if __name__ == "__main__":
    main()
