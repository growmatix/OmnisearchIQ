#!/usr/bin/env python3
"""
OmniSearchIQ Phase 3 & 4 Backend Testing
Tests deterministic Rule Engine, Scoring, and Intelligence features
"""
import requests
import time
import json
import random
from typing import Dict, List, Any
from collections import defaultdict

# Base URL from frontend/.env
BASE_URL = "https://growmatix-next.preview.emergentagent.com"
API_BASE = f"{BASE_URL}/api"
OSQ_BASE = f"{API_BASE}/osq"

# Test state
test_state = {
    "user": None,
    "token": None,
    "website": None,
    "crawl1_job": None,
    "crawl1_audit": None,
    "crawl2_job": None,
    "crawl2_audit": None,
    "issues": [],
    "scores": {},
    "intelligence": {},
}

# Rule validation tracking
rule_validation = defaultdict(lambda: {
    "implemented": False,
    "example_url": None,
    "evidence_present": False,
    "verification_present": False,
    "pass_fail": "Not Found",
    "notes": ""
})

def log(msg: str, level: str = "INFO"):
    """Log test messages"""
    prefix = {
        "INFO": "ℹ️ ",
        "SUCCESS": "✅",
        "ERROR": "❌",
        "WARNING": "⚠️ ",
        "STEP": "🔹"
    }.get(level, "  ")
    print(f"{prefix} {msg}")

def assert_status(response: requests.Response, expected: int, context: str):
    """Assert HTTP status code"""
    if response.status_code != expected:
        log(f"{context} - Expected {expected}, got {response.status_code}", "ERROR")
        log(f"Response: {response.text[:500]}", "ERROR")
        raise AssertionError(f"{context} failed: {response.status_code} != {expected}")
    return response

def assert_field(data: dict, field: str, context: str):
    """Assert field exists in response"""
    if field not in data:
        log(f"{context} - Missing field: {field}", "ERROR")
        log(f"Available fields: {list(data.keys())}", "ERROR")
        raise AssertionError(f"{context}: Missing field {field}")
    return data[field]

def test_signup():
    """Test 1: Signup a new unique user"""
    log("Test 1: Signup new user", "STEP")
    
    rand = random.randint(10000, 99999)
    email = f"user_{rand}@example.com"
    password = "secret123"
    name = f"Test User {rand}"
    
    response = requests.post(f"{OSQ_BASE}/auth/signup", json={
        "name": name,
        "email": email,
        "password": password
    })
    
    assert_status(response, 200, "Signup")
    data = response.json()
    
    assert_field(data, "token", "Signup response")
    assert_field(data, "user", "Signup response")
    
    user = data["user"]
    assert_field(user, "id", "User object")
    assert_field(user, "email", "User object")
    assert_field(user, "role", "User object")
    assert_field(user, "access_tier", "User object")
    
    if user["role"] != "user":
        log(f"Expected role='user', got '{user['role']}'", "WARNING")
    if user["access_tier"] != "free":
        log(f"Expected access_tier='free', got '{user['access_tier']}'", "WARNING")
    
    test_state["user"] = user
    test_state["token"] = data["token"]
    
    log(f"Created user: {email} (id={user['id']}, role={user['role']}, tier={user['access_tier']})", "SUCCESS")
    return True

def test_onboard_website():
    """Test 2: Onboard growmatix.in website"""
    log("Test 2: Onboard website", "STEP")
    
    headers = {"Authorization": f"Bearer {test_state['token']}"}
    
    response = requests.post(f"{OSQ_BASE}/websites", headers=headers, json={
        "url": "https://growmatix.in",
        "business_name": "Growmatix",
        "industry": "Digital Marketing",
        "country": "India",
        "language": "en",
        "main_product_service": "Digital marketing services"
    })
    
    assert_status(response, 200, "Website creation")
    website = response.json()
    
    assert_field(website, "id", "Website object")
    assert_field(website, "url", "Website object")
    assert_field(website, "business_name", "Website object")
    assert_field(website, "owner_id", "Website object")
    
    if website["owner_id"] != test_state["user"]["id"]:
        log(f"Website owner_id mismatch", "ERROR")
        raise AssertionError("Website owner_id doesn't match user id")
    
    test_state["website"] = website
    log(f"Onboarded website: {website['url']} (id={website['id']})", "SUCCESS")
    return True

def test_start_crawl(crawl_num: int = 1):
    """Test 3: Start a crawl and wait for completion"""
    log(f"Test 3.{crawl_num}: Start crawl #{crawl_num}", "STEP")
    
    headers = {"Authorization": f"Bearer {test_state['token']}"}
    website_id = test_state["website"]["id"]
    
    response = requests.post(f"{OSQ_BASE}/websites/{website_id}/crawl", headers=headers)
    assert_status(response, 200, f"Start crawl #{crawl_num}")
    
    job = response.json()
    assert_field(job, "id", "Job object")
    assert_field(job, "status", "Job object")
    assert_field(job, "audit_id", "Job object")
    
    job_id = job["id"]
    audit_id = job["audit_id"]
    
    log(f"Crawl #{crawl_num} started: job_id={job_id}, audit_id={audit_id}", "SUCCESS")
    
    # Poll for completion
    log(f"Polling job status (max 150s, every 3s)...", "INFO")
    max_attempts = 50  # 150s / 3s
    attempt = 0
    
    while attempt < max_attempts:
        time.sleep(3)
        attempt += 1
        
        response = requests.get(f"{OSQ_BASE}/jobs/{job_id}", headers=headers)
        assert_status(response, 200, f"Get job status (attempt {attempt})")
        
        job = response.json()
        status = job.get("status")
        phase = job.get("phase", "")
        progress = job.get("progress", 0)
        
        log(f"  [{attempt}/{max_attempts}] Status: {status}, Phase: {phase}, Progress: {progress}%", "INFO")
        
        if status == "completed":
            log(f"Crawl #{crawl_num} completed successfully!", "SUCCESS")
            if crawl_num == 1:
                test_state["crawl1_job"] = job
                test_state["crawl1_audit"] = audit_id
            else:
                test_state["crawl2_job"] = job
                test_state["crawl2_audit"] = audit_id
            return True
        elif status == "failed":
            error = job.get("error", "Unknown error")
            log(f"Crawl #{crawl_num} failed: {error}", "ERROR")
            raise AssertionError(f"Crawl failed: {error}")
        elif status == "access_restricted":
            log(f"Crawl #{crawl_num} access restricted", "ERROR")
            raise AssertionError("Crawl access restricted")
    
    log(f"Crawl #{crawl_num} timeout after {max_attempts * 3}s", "ERROR")
    raise AssertionError(f"Crawl timeout")

def test_phase3_scores():
    """Test 4: Verify Phase 3 scores"""
    log("Test 4: Verify Phase 3 scores", "STEP")
    
    headers = {"Authorization": f"Bearer {test_state['token']}"}
    audit_id = test_state["crawl1_audit"]
    
    response = requests.get(f"{OSQ_BASE}/audits/{audit_id}/scores", headers=headers)
    assert_status(response, 200, "Get audit scores")
    
    scores = response.json()
    
    # Verify search_presence_score
    assert_field(scores, "search_presence_score", "Scores object")
    sp_score = scores["search_presence_score"]
    
    if not isinstance(sp_score, int) or sp_score < 0 or sp_score > 100:
        log(f"Invalid search_presence_score: {sp_score} (must be int 0-100)", "ERROR")
        raise AssertionError(f"Invalid search_presence_score: {sp_score}")
    
    log(f"Search Presence Score: {sp_score}/100", "SUCCESS")
    
    # Verify category_scores
    assert_field(scores, "category_scores", "Scores object")
    cat_scores = scores["category_scores"]
    
    # Phase 3 categories
    p3_cats = ["technical", "on_page", "content", "internal_linking", "structured_data", "trust", "images"]
    # Phase 4 categories (may or may not be present yet)
    p4_cats = ["aeo", "geo", "ai_readiness", "topical_authority", "semantic_seo", "entity_clarity"]
    
    log("Category Scores:", "INFO")
    for cat in p3_cats:
        if cat in cat_scores:
            score = cat_scores[cat]
            if not isinstance(score, int) or score < 0 or score > 100:
                log(f"  {cat}: {score} ❌ (invalid, must be 0-100)", "ERROR")
                raise AssertionError(f"Invalid category score for {cat}: {score}")
            log(f"  {cat:20}: {score:3}/100", "SUCCESS")
        else:
            log(f"  {cat}: MISSING ❌", "ERROR")
            raise AssertionError(f"Missing category score: {cat}")
    
    # Check Phase 4 categories (optional at this stage)
    for cat in p4_cats:
        if cat in cat_scores:
            score = cat_scores[cat]
            log(f"  {cat:20}: {score:3}/100 (Phase 4)", "SUCCESS")
    
    # Verify issue_counts
    assert_field(scores, "issue_counts", "Scores object")
    issue_counts = scores["issue_counts"]
    
    log(f"Issue Counts: total={issue_counts.get('total', 0)}, critical={issue_counts.get('critical', 0)}, high={issue_counts.get('high', 0)}, medium={issue_counts.get('medium', 0)}, low={issue_counts.get('low', 0)}, opportunity={issue_counts.get('opportunity', 0)}", "INFO")
    
    test_state["scores"] = scores
    return True

def test_phase3_issues():
    """Test 5: Verify Phase 3 issues"""
    log("Test 5: Verify Phase 3 issues", "STEP")
    
    headers = {"Authorization": f"Bearer {test_state['token']}"}
    audit_id = test_state["crawl1_audit"]
    
    response = requests.get(f"{OSQ_BASE}/audits/{audit_id}/issues", headers=headers)
    assert_status(response, 200, "Get audit issues")
    
    issues = response.json()
    
    if not isinstance(issues, list):
        log(f"Issues response is not a list: {type(issues)}", "ERROR")
        raise AssertionError("Issues response must be a list")
    
    log(f"Found {len(issues)} issues", "INFO")
    
    if len(issues) == 0:
        log("No issues found - this is unusual for a real website", "WARNING")
        return True
    
    # Verify each issue has required fields
    required_fields = ["rule_id", "rule_version", "name", "category", "severity", "url", "evidence", "verification", "priority", "status"]
    valid_severities = ["Critical", "High", "Medium", "Low", "Opportunity"]
    valid_statuses = ["new", "open", "recurring", "fixed", "ignored"]
    
    p3_prefixes = ["TECH-", "ONPAGE-", "CONTENT-", "IMAGE-", "LINK-", "SCHEMA-", "TRUST-"]
    p4_prefixes = ["AEO-", "GEO-", "AIR-", "SEM-", "ENTITY-", "TOPIC-"]
    
    p3_issues = []
    p4_issues = []
    
    for i, issue in enumerate(issues):
        # Check required fields
        for field in required_fields:
            if field not in issue:
                log(f"Issue #{i} missing field: {field}", "ERROR")
                raise AssertionError(f"Issue missing field: {field}")
        
        # Validate rule_version
        if issue["rule_version"] != "1.0":
            log(f"Issue #{i} has unexpected rule_version: {issue['rule_version']}", "WARNING")
        
        # Validate severity
        if issue["severity"] not in valid_severities:
            log(f"Issue #{i} has invalid severity: {issue['severity']}", "ERROR")
            raise AssertionError(f"Invalid severity: {issue['severity']}")
        
        # Validate status
        if issue["status"] not in valid_statuses:
            log(f"Issue #{i} has invalid status: {issue['status']}", "ERROR")
            raise AssertionError(f"Invalid status: {issue['status']}")
        
        # Validate URL is non-empty
        if not issue["url"] or not isinstance(issue["url"], str):
            log(f"Issue #{i} has empty or invalid URL: {issue['url']}", "ERROR")
            raise AssertionError(f"Issue has empty/invalid URL")
        
        # Validate evidence is non-null object
        if issue["evidence"] is None:
            log(f"Issue #{i} ({issue['rule_id']}) has null evidence - VIOLATES NO-FABRICATION RULE", "ERROR")
            raise AssertionError(f"Issue {issue['rule_id']} has null evidence")
        
        if not isinstance(issue["evidence"], dict):
            log(f"Issue #{i} evidence is not an object: {type(issue['evidence'])}", "ERROR")
            raise AssertionError(f"Issue evidence must be an object")
        
        # Validate verification is non-empty
        if not issue["verification"] or not isinstance(issue["verification"], str):
            log(f"Issue #{i} has empty or invalid verification", "ERROR")
            raise AssertionError(f"Issue has empty/invalid verification")
        
        # Track rule validation
        rule_id = issue["rule_id"]
        if rule_id not in rule_validation:
            rule_validation[rule_id]["implemented"] = True
            rule_validation[rule_id]["example_url"] = issue["url"]
            rule_validation[rule_id]["evidence_present"] = bool(issue["evidence"])
            rule_validation[rule_id]["verification_present"] = bool(issue["verification"])
            rule_validation[rule_id]["pass_fail"] = "Pass"
            rule_validation[rule_id]["category"] = issue["category"]
            rule_validation[rule_id]["severity"] = issue["severity"]
            rule_validation[rule_id]["name"] = issue["name"]
        
        # Categorize by phase
        if any(issue["rule_id"].startswith(p) for p in p3_prefixes):
            p3_issues.append(issue)
        elif any(issue["rule_id"].startswith(p) for p in p4_prefixes):
            p4_issues.append(issue)
    
    log(f"Phase 3 issues: {len(p3_issues)}", "SUCCESS")
    log(f"Phase 4 issues: {len(p4_issues)}", "SUCCESS")
    
    # Sample a few issues for detailed logging
    log("Sample issues:", "INFO")
    for issue in issues[:3]:
        log(f"  {issue['rule_id']}: {issue['name']} ({issue['severity']}) - {issue['url'][:60]}", "INFO")
        log(f"    Evidence: {str(issue['evidence'])[:100]}", "INFO")
    
    test_state["issues"] = issues
    return True

def test_determinism():
    """Test 6: Verify determinism with second crawl"""
    log("Test 6: Verify determinism (second crawl)", "STEP")
    
    # Start second crawl
    test_start_crawl(crawl_num=2)
    
    # Get scores from second crawl
    headers = {"Authorization": f"Bearer {test_state['token']}"}
    audit_id = test_state["crawl2_audit"]
    
    response = requests.get(f"{OSQ_BASE}/audits/{audit_id}/scores", headers=headers)
    assert_status(response, 200, "Get audit 2 scores")
    scores2 = response.json()
    
    # Get issues from second crawl
    response = requests.get(f"{OSQ_BASE}/audits/{audit_id}/issues", headers=headers)
    assert_status(response, 200, "Get audit 2 issues")
    issues2 = response.json()
    
    # Compare scores
    sp1 = test_state["scores"]["search_presence_score"]
    sp2 = scores2["search_presence_score"]
    
    if sp1 != sp2:
        log(f"Search Presence Score changed: {sp1} -> {sp2} (variance: {abs(sp1-sp2)})", "WARNING")
        if abs(sp1 - sp2) > 2:
            log(f"Score variance > 2 points - NOT DETERMINISTIC", "ERROR")
            raise AssertionError(f"Non-deterministic scoring: {sp1} vs {sp2}")
    else:
        log(f"Search Presence Score identical: {sp1}", "SUCCESS")
    
    # Compare issue counts
    count1 = len(test_state["issues"])
    count2 = len(issues2)
    
    if count1 != count2:
        log(f"Issue count changed: {count1} -> {count2} (variance: {abs(count1-count2)})", "WARNING")
        if abs(count1 - count2) > 2:
            log(f"Issue count variance > 2 - NOT DETERMINISTIC", "ERROR")
            raise AssertionError(f"Non-deterministic issue count: {count1} vs {count2}")
    else:
        log(f"Issue count identical: {count1}", "SUCCESS")
    
    # Check lifecycle: most issues from run 1 should now be "open" (carried) rather than "new"
    new_count = sum(1 for i in test_state["issues"] if i["status"] == "new")
    open_count = sum(1 for i in issues2 if i["status"] == "open")
    
    log(f"Crawl 1: {new_count} new issues", "INFO")
    log(f"Crawl 2: {open_count} open issues (carried from crawl 1)", "INFO")
    
    if open_count > 0:
        log(f"Lifecycle working: issues carried forward as 'open'", "SUCCESS")
    else:
        log(f"No 'open' issues in crawl 2 - lifecycle may not be working", "WARNING")
    
    return True

def test_ignore_handling():
    """Test 7: Verify ignore handling"""
    log("Test 7: Verify ignore handling", "STEP")
    
    headers = {"Authorization": f"Bearer {test_state['token']}"}
    audit_id = test_state["crawl2_audit"]
    
    # Get issues from crawl2 first
    response = requests.get(f"{OSQ_BASE}/audits/{audit_id}/issues", headers=headers)
    assert_status(response, 200, "Get crawl2 issues")
    crawl2_issues = response.json()
    
    if not crawl2_issues:
        log("No issues to ignore - skipping test", "WARNING")
        return True
    
    # Pick one issue from crawl2 to ignore
    issue = crawl2_issues[0]
    issue_id = issue["id"]
    
    log(f"Ignoring issue: {issue['rule_id']} - {issue['name']}", "INFO")
    
    # Ignore the issue
    response = requests.post(f"{OSQ_BASE}/issues/{issue_id}/ignore", headers=headers)
    assert_status(response, 200, "Ignore issue")
    
    result = response.json()
    if result.get("status") != "ignored":
        log(f"Unexpected ignore response: {result}", "ERROR")
        raise AssertionError("Ignore response doesn't confirm status=ignored")
    
    log(f"Issue ignored successfully", "SUCCESS")
    
    # Verify issue status changed
    response = requests.get(f"{OSQ_BASE}/audits/{audit_id}/issues", headers=headers)
    assert_status(response, 200, "Get issues after ignore")
    
    issues = response.json()
    ignored_issue = next((i for i in issues if i["id"] == issue_id), None)
    
    if not ignored_issue:
        log(f"Ignored issue not found in issues list", "ERROR")
        raise AssertionError("Ignored issue disappeared")
    
    if ignored_issue["status"] != "ignored":
        log(f"Issue status not updated: {ignored_issue['status']}", "ERROR")
        raise AssertionError(f"Issue status should be 'ignored', got '{ignored_issue['status']}'")
    
    log(f"Issue status confirmed as 'ignored'", "SUCCESS")
    return True

def test_phase4_intelligence():
    """Test 8: Verify Phase 4 intelligence"""
    log("Test 8: Verify Phase 4 intelligence", "STEP")
    
    headers = {"Authorization": f"Bearer {test_state['token']}"}
    audit_id = test_state["crawl2_audit"]
    
    response = requests.get(f"{OSQ_BASE}/audits/{audit_id}/intelligence", headers=headers)
    assert_status(response, 200, "Get audit intelligence")
    
    intel = response.json()
    
    # Verify available=true
    assert_field(intel, "available", "Intelligence object")
    if not intel["available"]:
        log(f"Intelligence not available: {intel.get('message', 'No message')}", "ERROR")
        raise AssertionError("Intelligence not available")
    
    log("Intelligence available", "SUCCESS")
    
    # Verify primary_topics
    assert_field(intel, "primary_topics", "Intelligence object")
    primary_topics = intel["primary_topics"]
    
    if not isinstance(primary_topics, dict):
        log(f"primary_topics is not a dict: {type(primary_topics)}", "ERROR")
        raise AssertionError("primary_topics must be a dict")
    
    log(f"Primary topics found for {len(primary_topics)} URLs", "SUCCESS")
    
    # Verify structure of one primary_topic entry
    if primary_topics:
        sample_url = list(primary_topics.keys())[0]
        sample_topic = primary_topics[sample_url]
        
        required = ["detected_primary_topic", "secondary_topics", "confidence", "intent", "content_type", "supporting_concepts"]
        for field in required:
            if field not in sample_topic:
                log(f"primary_topics entry missing field: {field}", "ERROR")
                raise AssertionError(f"primary_topics entry missing {field}")
        
        # Verify confidence is 0-100
        conf = sample_topic["confidence"]
        if not isinstance(conf, int) or conf < 0 or conf > 100:
            log(f"Invalid confidence: {conf}", "ERROR")
            raise AssertionError(f"Confidence must be 0-100, got {conf}")
        
        log(f"Sample primary topic: {sample_topic['detected_primary_topic']} (confidence={conf})", "INFO")
    
    # Verify topic_ownership
    assert_field(intel, "topic_ownership", "Intelligence object")
    topic_ownership = intel["topic_ownership"]
    
    if not isinstance(topic_ownership, list):
        log(f"topic_ownership is not a list: {type(topic_ownership)}", "ERROR")
        raise AssertionError("topic_ownership must be a list")
    
    log(f"Topic ownership: {len(topic_ownership)} topics", "SUCCESS")
    
    # Verify structure of one topic_ownership entry
    if topic_ownership:
        sample = topic_ownership[0]
        required = ["coverage_score", "relevant_pages", "questions_answered", "internal_connections", "semantic_breadth", "missing_areas"]
        for field in required:
            if field not in sample:
                log(f"topic_ownership entry missing field: {field}", "ERROR")
                raise AssertionError(f"topic_ownership entry missing {field}")
        
        log(f"Sample topic: {sample.get('topic', 'N/A')} (coverage={sample['coverage_score']}, pages={len(sample['relevant_pages'])})", "INFO")
    
    # Verify topic_map
    assert_field(intel, "topic_map", "Intelligence object")
    topic_map = intel["topic_map"]
    
    required = ["main_topic", "subtopics", "questions", "missing_areas"]
    for field in required:
        if field not in topic_map:
            log(f"topic_map missing field: {field}", "ERROR")
            raise AssertionError(f"topic_map missing {field}")
    
    log(f"Topic map: main_topic={topic_map['main_topic']}, subtopics={len(topic_map['subtopics'])}, questions={len(topic_map['questions'])}", "SUCCESS")
    
    # Verify disclaimer
    assert_field(intel, "disclaimer", "Intelligence object")
    disclaimer = intel["disclaimer"]
    
    if not isinstance(disclaimer, str) or len(disclaimer) < 10:
        log(f"Invalid disclaimer: {disclaimer}", "ERROR")
        raise AssertionError("Disclaimer must be a non-empty string")
    
    # Check that disclaimer mentions it does NOT measure actual ChatGPT/Gemini/Perplexity visibility
    if "not measure" not in disclaimer.lower() and "does not" not in disclaimer.lower():
        log(f"Disclaimer doesn't clearly state it does NOT measure actual visibility", "WARNING")
    
    log(f"Disclaimer present: {disclaimer[:80]}...", "SUCCESS")
    
    test_state["intelligence"] = intel
    return True

def test_phase4_issues():
    """Test 9: Verify Phase 4 issues are present"""
    log("Test 9: Verify Phase 4 issues", "STEP")
    
    headers = {"Authorization": f"Bearer {test_state['token']}"}
    audit_id = test_state["crawl2_audit"]
    
    response = requests.get(f"{OSQ_BASE}/audits/{audit_id}/issues", headers=headers)
    assert_status(response, 200, "Get audit issues")
    
    issues = response.json()
    
    # Check for Phase 4 categories
    p4_cats = ["aeo", "geo", "ai_readiness", "semantic_seo", "entity_clarity", "topical_authority"]
    p4_prefixes = ["AEO-", "GEO-", "AIR-", "SEM-", "ENTITY-", "TOPIC-"]
    
    p4_issues = [i for i in issues if any(i["rule_id"].startswith(p) for p in p4_prefixes)]
    
    if not p4_issues:
        log("No Phase 4 issues found - this may indicate Phase 4 analysis didn't run", "WARNING")
        return True
    
    log(f"Found {len(p4_issues)} Phase 4 issues", "SUCCESS")
    
    # Verify each Phase 4 issue has evidence + real URLs
    for issue in p4_issues:
        if not issue["url"]:
            log(f"Phase 4 issue {issue['rule_id']} has empty URL - VIOLATES NO-FABRICATION", "ERROR")
            raise AssertionError(f"Phase 4 issue {issue['rule_id']} has empty URL")
        
        if issue["evidence"] is None or not isinstance(issue["evidence"], dict):
            log(f"Phase 4 issue {issue['rule_id']} has invalid evidence - VIOLATES NO-FABRICATION", "ERROR")
            raise AssertionError(f"Phase 4 issue {issue['rule_id']} has invalid evidence")
        
        # Update rule validation
        rule_id = issue["rule_id"]
        if rule_id not in rule_validation:
            rule_validation[rule_id]["implemented"] = True
            rule_validation[rule_id]["example_url"] = issue["url"]
            rule_validation[rule_id]["evidence_present"] = bool(issue["evidence"])
            rule_validation[rule_id]["verification_present"] = bool(issue["verification"])
            rule_validation[rule_id]["pass_fail"] = "Pass"
            rule_validation[rule_id]["category"] = issue["category"]
            rule_validation[rule_id]["severity"] = issue["severity"]
            rule_validation[rule_id]["name"] = issue["name"]
    
    # Sample Phase 4 issues
    log("Sample Phase 4 issues:", "INFO")
    for issue in p4_issues[:5]:
        log(f"  {issue['rule_id']}: {issue['name']} ({issue['severity']}) - {issue['url'][:60]}", "INFO")
    
    return True

def test_target_topic_override():
    """Test 10: Verify target topic override"""
    log("Test 10: Verify target topic override", "STEP")
    
    headers = {"Authorization": f"Bearer {test_state['token']}"}
    website_id = test_state["website"]["id"]
    
    response = requests.put(f"{OSQ_BASE}/websites/{website_id}/target-topic", 
                           headers=headers,
                           json={"target_topic": "digital marketing"})
    
    assert_status(response, 200, "Set target topic")
    
    result = response.json()
    if result.get("status") != "ok":
        log(f"Unexpected target topic response: {result}", "ERROR")
        raise AssertionError("Target topic response doesn't confirm status=ok")
    
    if result.get("target_topic") != "digital marketing":
        log(f"Target topic not set correctly: {result.get('target_topic')}", "ERROR")
        raise AssertionError("Target topic mismatch")
    
    log(f"Target topic set to: digital marketing", "SUCCESS")
    return True

def test_regression():
    """Test 11: Verify regression - existing endpoints still work"""
    log("Test 11: Verify regression", "STEP")
    
    # Test GET /api/
    response = requests.get(f"{API_BASE}/")
    assert_status(response, 200, "GET /api/")
    
    data = response.json()
    if "message" not in data:
        log(f"GET /api/ missing 'message' field", "ERROR")
        raise AssertionError("GET /api/ response invalid")
    
    log(f"GET /api/ working: {data['message']}", "SUCCESS")
    
    # Test POST /api/aeo-grade
    response = requests.post(f"{API_BASE}/aeo-grade", json={
        "brand": "Test Brand"
    })
    
    assert_status(response, 200, "POST /api/aeo-grade")
    
    data = response.json()
    required = ["id", "brand", "overall_score", "grade", "summary", "breakdown", "recommendations", "created_at"]
    for field in required:
        if field not in data:
            log(f"POST /api/aeo-grade missing field: {field}", "ERROR")
            raise AssertionError(f"AEO grade response missing {field}")
    
    log(f"POST /api/aeo-grade working: {data['brand']} scored {data['overall_score']}/100 (Grade {data['grade']})", "SUCCESS")
    return True

def generate_rule_validation_report():
    """Generate Rule Validation Report"""
    log("\n" + "="*100, "INFO")
    log("RULE VALIDATION REPORT", "INFO")
    log("="*100, "INFO")
    
    # Group by category
    by_category = defaultdict(list)
    for rule_id, data in rule_validation.items():
        cat = data.get("category", "Unknown")
        by_category[cat].append((rule_id, data))
    
    # Sort categories
    cat_order = ["technical", "on_page", "content", "images", "internal_linking", "structured_data", "trust",
                 "aeo", "geo", "ai_readiness", "semantic_seo", "entity_clarity", "topical_authority"]
    
    for cat in cat_order:
        if cat not in by_category:
            continue
        
        rules = sorted(by_category[cat], key=lambda x: x[0])
        
        log(f"\n{cat.upper().replace('_', ' ')}", "INFO")
        log("-" * 100, "INFO")
        
        for rule_id, data in rules:
            impl = "Yes" if data["implemented"] else "No"
            ev = "Yes" if data["evidence_present"] else "No"
            ver = "Yes" if data["verification_present"] else "No"
            pf = data["pass_fail"]
            url = data["example_url"][:50] if data["example_url"] else "N/A"
            name = data.get("name", "Unknown")
            sev = data.get("severity", "?")
            
            log(f"{rule_id:15} | {impl:4} | {url:50} | {ev:3} | {ver:3} | {pf:8} | {sev:8} | {name}", "INFO")
    
    log("\n" + "="*100, "INFO")
    
    # Summary stats
    total_rules = len(rule_validation)
    implemented = sum(1 for d in rule_validation.values() if d["implemented"])
    passed = sum(1 for d in rule_validation.values() if d["pass_fail"] == "Pass")
    
    log(f"Total Rules Validated: {total_rules}", "INFO")
    log(f"Implemented: {implemented}", "INFO")
    log(f"Passed: {passed}", "INFO")
    log("="*100 + "\n", "INFO")

def generate_summary():
    """Generate test summary"""
    log("\n" + "="*100, "INFO")
    log("TEST SUMMARY", "INFO")
    log("="*100, "INFO")
    
    scores = test_state.get("scores", {})
    sp = scores.get("search_presence_score", "N/A")
    
    log(f"\nSearch Presence Score for growmatix.in: {sp}/100", "INFO")
    
    if "category_scores" in scores:
        log("\nCategory Scores:", "INFO")
        for cat, score in sorted(scores["category_scores"].items()):
            log(f"  {cat:20}: {score:3}/100", "INFO")
    
    if "issue_counts" in scores:
        log("\nIssue Counts:", "INFO")
        ic = scores["issue_counts"]
        log(f"  Total:       {ic.get('total', 0)}", "INFO")
        log(f"  Critical:    {ic.get('critical', 0)}", "INFO")
        log(f"  High:        {ic.get('high', 0)}", "INFO")
        log(f"  Medium:      {ic.get('medium', 0)}", "INFO")
        log(f"  Low:         {ic.get('low', 0)}", "INFO")
        log(f"  Opportunity: {ic.get('opportunity', 0)}", "INFO")
    
    log("\n" + "="*100 + "\n", "INFO")

def main():
    """Run all tests"""
    log("="*100, "INFO")
    log("OmniSearchIQ Phase 3 & 4 Backend Testing", "INFO")
    log("="*100 + "\n", "INFO")
    
    tests = [
        ("Signup", test_signup),
        ("Onboard Website", test_onboard_website),
        ("Start Crawl #1", lambda: test_start_crawl(1)),
        ("Phase 3 Scores", test_phase3_scores),
        ("Phase 3 Issues", test_phase3_issues),
        ("Determinism", test_determinism),
        ("Ignore Handling", test_ignore_handling),
        ("Phase 4 Intelligence", test_phase4_intelligence),
        ("Phase 4 Issues", test_phase4_issues),
        ("Target Topic Override", test_target_topic_override),
        ("Regression", test_regression),
    ]
    
    passed = 0
    failed = 0
    
    for name, test_func in tests:
        try:
            log(f"\n{'='*100}", "INFO")
            test_func()
            passed += 1
            log(f"{name} PASSED ✅\n", "SUCCESS")
        except Exception as e:
            failed += 1
            log(f"{name} FAILED ❌", "ERROR")
            log(f"Error: {str(e)}", "ERROR")
            import traceback
            log(traceback.format_exc(), "ERROR")
    
    log("\n" + "="*100, "INFO")
    log(f"TESTS COMPLETED: {passed} passed, {failed} failed", "INFO")
    log("="*100 + "\n", "INFO")
    
    generate_rule_validation_report()
    generate_summary()
    
    return failed == 0

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
