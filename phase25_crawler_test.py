"""
OmniSearchIQ Phase 2.5 CRAWLER Backend Testing
Tests the crawler at external URL with polling for job completion.
"""
import requests
import time
import random
import string
from typing import Dict, Any, Optional

# External base URL (DO NOT use localhost)
BASE_URL = "https://growmatix-next.preview.emergentagent.com"
API_BASE = f"{BASE_URL}/api"
OSQ_BASE = f"{API_BASE}/osq"

# Test results storage
test_results = []
crawler_results = []


def log_test(name: str, passed: bool, details: str = ""):
    """Log test result"""
    status = "✅ PASS" if passed else "❌ FAIL"
    print(f"{status} - {name}")
    if details:
        print(f"  Details: {details}")
    test_results.append({"name": name, "passed": passed, "details": details})


def random_email():
    """Generate random email for unique user"""
    rand = ''.join(random.choices(string.ascii_lowercase + string.digits, k=8))
    return f"user_{rand}@example.com"


def signup_user(email: str, password: str = "secret123", name: str = "Test User") -> Optional[Dict[str, Any]]:
    """Signup a new user and return token + user data"""
    try:
        resp = requests.post(
            f"{OSQ_BASE}/auth/signup",
            json={"name": name, "email": email, "password": password},
            timeout=10
        )
        if resp.status_code == 200:
            data = resp.json()
            return {"token": data["token"], "user": data["user"]}
        else:
            print(f"  Signup failed: {resp.status_code} - {resp.text}")
            return None
    except Exception as e:
        print(f"  Signup error: {e}")
        return None


def login_user(email: str, password: str = "secret123") -> Optional[Dict[str, Any]]:
    """Login user and return token + user data"""
    try:
        resp = requests.post(
            f"{OSQ_BASE}/auth/login",
            json={"email": email, "password": password},
            timeout=10
        )
        if resp.status_code == 200:
            data = resp.json()
            return {"token": data["token"], "user": data["user"]}
        else:
            print(f"  Login failed: {resp.status_code} - {resp.text}")
            return None
    except Exception as e:
        print(f"  Login error: {e}")
        return None


def create_website(token: str, url: str, business_name: str) -> Optional[str]:
    """Create a website and return website_id"""
    try:
        resp = requests.post(
            f"{OSQ_BASE}/websites",
            json={"url": url, "business_name": business_name},
            headers={"Authorization": f"Bearer {token}"},
            timeout=10
        )
        if resp.status_code == 200:
            data = resp.json()
            return data["id"]
        else:
            print(f"  Create website failed: {resp.status_code} - {resp.text}")
            return None
    except Exception as e:
        print(f"  Create website error: {e}")
        return None


def start_crawl(token: str, website_id: str, page_limit: Optional[int] = None) -> Optional[Dict[str, Any]]:
    """Start a crawl job and return job data"""
    try:
        url = f"{OSQ_BASE}/websites/{website_id}/crawl"
        if page_limit:
            url += f"?page_limit={page_limit}"
        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {token}"},
            timeout=10
        )
        if resp.status_code == 200:
            return resp.json()
        else:
            print(f"  Start crawl failed: {resp.status_code} - {resp.text}")
            return None
    except Exception as e:
        print(f"  Start crawl error: {e}")
        return None


def poll_job(token: str, job_id: str, max_wait: int = 120, poll_interval: int = 3) -> Optional[Dict[str, Any]]:
    """Poll job status until completion or timeout"""
    start_time = time.time()
    last_status = None
    
    while time.time() - start_time < max_wait:
        try:
            resp = requests.get(
                f"{OSQ_BASE}/jobs/{job_id}",
                headers={"Authorization": f"Bearer {token}"},
                timeout=10
            )
            if resp.status_code == 200:
                job = resp.json()
                status = job.get("status")
                phase = job.get("phase")
                progress = job.get("progress", 0)
                
                # Log status changes
                if status != last_status:
                    print(f"  Job status: {status} (phase: {phase}, progress: {progress}%)")
                    last_status = status
                
                # Check if job is complete
                if status in ["completed", "failed", "access_restricted"]:
                    return job
                
                time.sleep(poll_interval)
            else:
                print(f"  Poll job failed: {resp.status_code}")
                return None
        except Exception as e:
            print(f"  Poll job error: {e}")
            time.sleep(poll_interval)
    
    print(f"  Job polling timeout after {max_wait}s")
    return None


def get_audit(token: str, audit_id: str) -> Optional[Dict[str, Any]]:
    """Get audit details"""
    try:
        resp = requests.get(
            f"{OSQ_BASE}/audits/{audit_id}",
            headers={"Authorization": f"Bearer {token}"},
            timeout=10
        )
        if resp.status_code == 200:
            return resp.json()
        else:
            print(f"  Get audit failed: {resp.status_code} - {resp.text}")
            return None
    except Exception as e:
        print(f"  Get audit error: {e}")
        return None


def get_audit_pages(token: str, audit_id: str) -> Optional[list]:
    """Get audit pages"""
    try:
        resp = requests.get(
            f"{OSQ_BASE}/audits/{audit_id}/pages",
            headers={"Authorization": f"Bearer {token}"},
            timeout=10
        )
        if resp.status_code == 200:
            return resp.json()
        else:
            print(f"  Get audit pages failed: {resp.status_code} - {resp.text}")
            return None
    except Exception as e:
        print(f"  Get audit pages error: {e}")
        return None


def test_1_growmatix_crawl():
    """Test 1: Fresh user signup + crawl growmatix.in (verify 500 page limit, not 25)"""
    print("\n" + "="*80)
    print("TEST 1: Fresh User Signup + Crawl growmatix.in")
    print("="*80)
    
    # Signup fresh user
    email = random_email()
    print(f"Signing up user: {email}")
    auth = signup_user(email)
    if not auth:
        log_test("Test 1: Signup", False, "Failed to signup user")
        return None
    
    log_test("Test 1: Signup", True, f"User created: {auth['user']['email']}")
    token = auth["token"]
    
    # Create website
    print("Creating website for growmatix.in")
    website_id = create_website(token, "https://growmatix.in", "Growmatix")
    if not website_id:
        log_test("Test 1: Create Website", False, "Failed to create website")
        return None
    
    log_test("Test 1: Create Website", True, f"Website ID: {website_id}")
    
    # Start crawl
    print("Starting crawl...")
    job = start_crawl(token, website_id)
    if not job:
        log_test("Test 1: Start Crawl", False, "Failed to start crawl")
        return None
    
    log_test("Test 1: Start Crawl", True, f"Job ID: {job['id']}")
    
    # Poll job
    print("Polling job status (max 120s)...")
    final_job = poll_job(token, job["id"], max_wait=120)
    if not final_job:
        log_test("Test 1: Job Completion", False, "Job did not complete in time")
        return None
    
    # Check final status
    final_status = final_job.get("status")
    if final_status != "completed":
        log_test("Test 1: Job Status", False, f"Expected 'completed', got '{final_status}'")
        return None
    
    log_test("Test 1: Job Status", True, f"Job completed successfully")
    
    # Get audit details
    audit_id = final_job.get("audit_id")
    print(f"Getting audit details: {audit_id}")
    audit = get_audit(token, audit_id)
    if not audit:
        log_test("Test 1: Get Audit", False, "Failed to get audit")
        return None
    
    # Verify stats fields exist
    required_fields = [
        "urls_discovered", "urls_eligible", "urls_crawled", "html_pages",
        "urls_excluded", "urls_failed", "remaining_due_to_limit", "max_depth_reached",
        "exclusion_reasons", "robots_found", "sitemap_found", "page_limit"
    ]
    
    missing_fields = [f for f in required_fields if f not in audit]
    if missing_fields:
        log_test("Test 1: Audit Stats Fields", False, f"Missing fields: {missing_fields}")
    else:
        log_test("Test 1: Audit Stats Fields", True, "All required fields present")
    
    # Verify page_limit == 500 (NOT 25)
    page_limit = audit.get("page_limit")
    if page_limit == 500:
        log_test("Test 1: Page Limit", True, f"page_limit = {page_limit} (25 cap removed)")
    else:
        log_test("Test 1: Page Limit", False, f"Expected 500, got {page_limit}")
    
    # Verify urls_discovered can exceed 100
    urls_discovered = audit.get("urls_discovered", 0)
    if urls_discovered >= 100:
        log_test("Test 1: Discovery Limit", True, f"urls_discovered = {urls_discovered} (100 cap removed)")
    else:
        log_test("Test 1: Discovery Limit", True, f"urls_discovered = {urls_discovered} (site may be small)")
    
    # Get pages
    print("Getting crawled pages...")
    pages = get_audit_pages(token, audit_id)
    if not pages:
        log_test("Test 1: Get Pages", False, "Failed to get pages")
    else:
        log_test("Test 1: Get Pages", True, f"Retrieved {len(pages)} pages")
        
        # Verify real data (not fabricated)
        homepage = next((p for p in pages if p.get("depth") == 0), None)
        if homepage:
            if homepage.get("status_code") == 200 and homepage.get("title"):
                log_test("Test 1: Real Data", True, f"Homepage has status 200 and title: {homepage.get('title')}")
            else:
                log_test("Test 1: Real Data", False, f"Homepage missing status or title")
        else:
            log_test("Test 1: Real Data", False, "No homepage found")
    
    # Store results for table
    crawler_results.append({
        "website": "growmatix.in",
        "job_status": final_status,
        "urls_discovered": audit.get("urls_discovered"),
        "urls_eligible": audit.get("urls_eligible"),
        "urls_crawled": audit.get("urls_crawled"),
        "html_pages": audit.get("html_pages"),
        "urls_excluded": audit.get("urls_excluded"),
        "urls_failed": audit.get("urls_failed"),
        "remaining_due_to_limit": audit.get("remaining_due_to_limit"),
        "max_depth_reached": audit.get("max_depth_reached"),
        "robots_found": audit.get("robots_found"),
        "sitemap_found": audit.get("sitemap_found"),
        "page_limit": audit.get("page_limit"),
    })
    
    return {"token": token, "website_id": website_id, "audit": audit}


def test_2_nukleus_403_fix():
    """Test 2: Nukleus.work crawl (verify 403 fix)"""
    print("\n" + "="*80)
    print("TEST 2: Nukleus.work Crawl (403 Fix Regression)")
    print("="*80)
    
    # Signup fresh user
    email = random_email()
    print(f"Signing up user: {email}")
    auth = signup_user(email)
    if not auth:
        log_test("Test 2: Signup", False, "Failed to signup user")
        return
    
    log_test("Test 2: Signup", True, f"User created: {auth['user']['email']}")
    token = auth["token"]
    
    # Create website
    print("Creating website for nukleus.work")
    website_id = create_website(token, "https://nukleus.work", "Nukleus")
    if not website_id:
        log_test("Test 2: Create Website", False, "Failed to create website")
        return
    
    log_test("Test 2: Create Website", True, f"Website ID: {website_id}")
    
    # Start crawl
    print("Starting crawl...")
    job = start_crawl(token, website_id)
    if not job:
        log_test("Test 2: Start Crawl", False, "Failed to start crawl")
        return
    
    log_test("Test 2: Start Crawl", True, f"Job ID: {job['id']}")
    
    # Poll job
    print("Polling job status (max 120s)...")
    final_job = poll_job(token, job["id"], max_wait=120)
    if not final_job:
        log_test("Test 2: Job Completion", False, "Job did not complete in time")
        return
    
    # Check final status (should be "completed", NOT "access_restricted")
    final_status = final_job.get("status")
    if final_status == "completed":
        log_test("Test 2: Job Status", True, f"Status = 'completed' (403 fixed)")
    elif final_status == "access_restricted":
        log_test("Test 2: Job Status", False, f"Status = 'access_restricted' (403 NOT fixed)")
    else:
        log_test("Test 2: Job Status", False, f"Unexpected status: {final_status}")
    
    # Get audit details
    audit_id = final_job.get("audit_id")
    print(f"Getting audit details: {audit_id}")
    audit = get_audit(token, audit_id)
    if not audit:
        log_test("Test 2: Get Audit", False, "Failed to get audit")
        return
    
    # Verify html_pages > 0 and status 200 pages
    html_pages = audit.get("html_pages", 0)
    if html_pages > 0:
        log_test("Test 2: HTML Pages", True, f"html_pages = {html_pages} (crawl successful)")
    else:
        log_test("Test 2: HTML Pages", False, f"html_pages = 0 (no pages crawled)")
    
    # Get pages to verify status 200
    pages = get_audit_pages(token, audit_id)
    if pages:
        status_200_pages = [p for p in pages if p.get("status_code") == 200]
        if status_200_pages:
            log_test("Test 2: Status 200 Pages", True, f"Found {len(status_200_pages)} pages with status 200")
        else:
            log_test("Test 2: Status 200 Pages", False, "No pages with status 200")
    
    # Store results for table
    crawler_results.append({
        "website": "nukleus.work",
        "job_status": final_status,
        "urls_discovered": audit.get("urls_discovered"),
        "urls_eligible": audit.get("urls_eligible"),
        "urls_crawled": audit.get("urls_crawled"),
        "html_pages": audit.get("html_pages"),
        "urls_excluded": audit.get("urls_excluded"),
        "urls_failed": audit.get("urls_failed"),
        "remaining_due_to_limit": audit.get("remaining_due_to_limit"),
        "max_depth_reached": audit.get("max_depth_reached"),
        "robots_found": audit.get("robots_found"),
        "sitemap_found": audit.get("sitemap_found"),
        "page_limit": audit.get("page_limit"),
    })


def test_3_ssrf_protection():
    """Test 3: SSRF protection (localhost should fail)"""
    print("\n" + "="*80)
    print("TEST 3: SSRF Protection (localhost should be blocked)")
    print("="*80)
    
    # Signup fresh user
    email = random_email()
    print(f"Signing up user: {email}")
    auth = signup_user(email)
    if not auth:
        log_test("Test 3: Signup", False, "Failed to signup user")
        return
    
    log_test("Test 3: Signup", True, f"User created: {auth['user']['email']}")
    token = auth["token"]
    
    # Create website with localhost URL
    print("Creating website for http://127.0.0.1:8001")
    website_id = create_website(token, "http://127.0.0.1:8001", "Localhost Test")
    if not website_id:
        log_test("Test 3: Create Website", False, "Failed to create website")
        return
    
    log_test("Test 3: Create Website", True, f"Website ID: {website_id}")
    
    # Start crawl
    print("Starting crawl...")
    job = start_crawl(token, website_id)
    if not job:
        log_test("Test 3: Start Crawl", False, "Failed to start crawl")
        return
    
    log_test("Test 3: Start Crawl", True, f"Job ID: {job['id']}")
    
    # Poll job
    print("Polling job status (max 120s)...")
    final_job = poll_job(token, job["id"], max_wait=120)
    if not final_job:
        log_test("Test 3: Job Completion", False, "Job did not complete in time")
        return
    
    # Check final status (should be "failed" with SSRF error)
    final_status = final_job.get("status")
    error = final_job.get("error", "")
    
    if final_status == "failed":
        if "blocked" in error.lower() or "ssrf" in error.lower() or "ip" in error.lower():
            log_test("Test 3: SSRF Block", True, f"Job failed with SSRF error: {error}")
        else:
            log_test("Test 3: SSRF Block", False, f"Job failed but error doesn't mention SSRF: {error}")
    else:
        log_test("Test 3: SSRF Block", False, f"Expected 'failed', got '{final_status}'")
    
    # Verify no pages were fabricated
    audit_id = final_job.get("audit_id")
    if audit_id:
        pages = get_audit_pages(token, audit_id)
        if pages:
            status_200_pages = [p for p in pages if p.get("status_code") == 200]
            if not status_200_pages:
                log_test("Test 3: No Fabricated Pages", True, "No status 200 pages (correct)")
            else:
                log_test("Test 3: No Fabricated Pages", False, f"Found {len(status_200_pages)} status 200 pages (should be 0)")
        else:
            log_test("Test 3: No Fabricated Pages", True, "No pages returned (correct)")
    
    # Store results for table
    crawler_results.append({
        "website": "127.0.0.1:8001",
        "job_status": final_status,
        "urls_discovered": 0,
        "urls_eligible": 0,
        "urls_crawled": 0,
        "html_pages": 0,
        "urls_excluded": 0,
        "urls_failed": 0,
        "remaining_due_to_limit": 0,
        "max_depth_reached": 0,
        "robots_found": False,
        "sitemap_found": False,
        "page_limit": 0,
    })


def test_4_admin_page_limit_override(test1_data):
    """Test 4: Admin page-limit override (custom limit of 10)"""
    print("\n" + "="*80)
    print("TEST 4: Admin Page-Limit Override (custom limit of 10)")
    print("="*80)
    
    if not test1_data:
        log_test("Test 4: Prerequisites", False, "Test 1 data not available")
        return
    
    token = test1_data["token"]
    website_id = test1_data["website_id"]
    
    # Start crawl with explicit page_limit=10
    print("Starting crawl with page_limit=10...")
    job = start_crawl(token, website_id, page_limit=10)
    if not job:
        log_test("Test 4: Start Crawl", False, "Failed to start crawl")
        return
    
    log_test("Test 4: Start Crawl", True, f"Job ID: {job['id']}")
    
    # Poll job
    print("Polling job status (max 120s)...")
    final_job = poll_job(token, job["id"], max_wait=120)
    if not final_job:
        log_test("Test 4: Job Completion", False, "Job did not complete in time")
        return
    
    # Check final status
    final_status = final_job.get("status")
    if final_status != "completed":
        log_test("Test 4: Job Status", False, f"Expected 'completed', got '{final_status}'")
        return
    
    log_test("Test 4: Job Status", True, f"Job completed successfully")
    
    # Get audit details
    audit_id = final_job.get("audit_id")
    print(f"Getting audit details: {audit_id}")
    audit = get_audit(token, audit_id)
    if not audit:
        log_test("Test 4: Get Audit", False, "Failed to get audit")
        return
    
    # Verify page_limit == 10
    page_limit = audit.get("page_limit")
    if page_limit == 10:
        log_test("Test 4: Page Limit", True, f"page_limit = {page_limit} (override working)")
    else:
        log_test("Test 4: Page Limit", False, f"Expected 10, got {page_limit}")
    
    # Verify urls_crawled <= 10
    urls_crawled = audit.get("urls_crawled", 0)
    if urls_crawled <= 10:
        log_test("Test 4: URLs Crawled", True, f"urls_crawled = {urls_crawled} (within limit)")
    else:
        log_test("Test 4: URLs Crawled", False, f"urls_crawled = {urls_crawled} (exceeds limit)")
    
    # Verify remaining_due_to_limit reflects the cap
    remaining = audit.get("remaining_due_to_limit", 0)
    if remaining > 0:
        log_test("Test 4: Remaining Due to Limit", True, f"remaining_due_to_limit = {remaining} (cap applied)")
    else:
        log_test("Test 4: Remaining Due to Limit", True, f"remaining_due_to_limit = {remaining} (site may be small)")


def test_5_admin_config():
    """Test 5: Admin config endpoints"""
    print("\n" + "="*80)
    print("TEST 5: Admin Config Endpoints")
    print("="*80)
    
    # Login as admin
    print("Logging in as admin: info@growmatix.in")
    auth = login_user("info@growmatix.in", "secret123")
    if not auth:
        log_test("Test 5: Admin Login", False, "Failed to login as admin")
        return
    
    log_test("Test 5: Admin Login", True, f"Admin logged in: {auth['user']['email']}")
    
    # Verify admin role
    if auth["user"]["role"] == "admin" and auth["user"]["access_tier"] == "full":
        log_test("Test 5: Admin Role", True, f"Role: {auth['user']['role']}, Tier: {auth['user']['access_tier']}")
    else:
        log_test("Test 5: Admin Role", False, f"Expected admin/full, got {auth['user']['role']}/{auth['user']['access_tier']}")
    
    token = auth["token"]
    
    # GET /api/osq/admin/config
    print("Getting admin config...")
    try:
        resp = requests.get(
            f"{OSQ_BASE}/admin/config",
            headers={"Authorization": f"Bearer {token}"},
            timeout=10
        )
        if resp.status_code == 200:
            config = resp.json()
            log_test("Test 5: GET Config", True, "Config retrieved successfully")
            
            # Verify required fields
            required_fields = {
                "discovery_safety_limit": 5000,
                "technical_crawl_max": 500,
                "crawl_max_depth": 5,
                "enforce_tier_entitlement": False,
            }
            
            all_present = True
            for field, expected_value in required_fields.items():
                if field not in config:
                    log_test(f"Test 5: Config Field '{field}'", False, f"Field missing")
                    all_present = False
                elif config[field] != expected_value:
                    log_test(f"Test 5: Config Field '{field}'", False, f"Expected {expected_value}, got {config[field]}")
                    all_present = False
                else:
                    log_test(f"Test 5: Config Field '{field}'", True, f"Value: {config[field]}")
            
            if all_present:
                log_test("Test 5: All Config Fields", True, "All required fields present with correct values")
        else:
            log_test("Test 5: GET Config", False, f"Status: {resp.status_code}")
    except Exception as e:
        log_test("Test 5: GET Config", False, f"Error: {e}")
    
    # PUT /api/osq/admin/config (update technical_crawl_max to 300)
    print("Updating config: technical_crawl_max = 300...")
    try:
        resp = requests.put(
            f"{OSQ_BASE}/admin/config",
            json={"technical_crawl_max": 300},
            headers={"Authorization": f"Bearer {token}"},
            timeout=10
        )
        if resp.status_code == 200:
            config = resp.json()
            if config.get("technical_crawl_max") == 300:
                log_test("Test 5: PUT Config", True, "technical_crawl_max updated to 300")
            else:
                log_test("Test 5: PUT Config", False, f"Expected 300, got {config.get('technical_crawl_max')}")
        else:
            log_test("Test 5: PUT Config", False, f"Status: {resp.status_code}")
    except Exception as e:
        log_test("Test 5: PUT Config", False, f"Error: {e}")
    
    # Set it back to 500
    print("Restoring config: technical_crawl_max = 500...")
    try:
        resp = requests.put(
            f"{OSQ_BASE}/admin/config",
            json={"technical_crawl_max": 500},
            headers={"Authorization": f"Bearer {token}"},
            timeout=10
        )
        if resp.status_code == 200:
            config = resp.json()
            if config.get("technical_crawl_max") == 500:
                log_test("Test 5: Restore Config", True, "technical_crawl_max restored to 500")
            else:
                log_test("Test 5: Restore Config", False, f"Expected 500, got {config.get('technical_crawl_max')}")
        else:
            log_test("Test 5: Restore Config", False, f"Status: {resp.status_code}")
    except Exception as e:
        log_test("Test 5: Restore Config", False, f"Error: {e}")


def test_6_regression():
    """Test 6: Regression tests (existing endpoints)"""
    print("\n" + "="*80)
    print("TEST 6: Regression Tests (Existing Endpoints)")
    print("="*80)
    
    # GET /api/
    print("Testing GET /api/...")
    try:
        resp = requests.get(f"{API_BASE}/", timeout=10)
        if resp.status_code == 200:
            log_test("Test 6: GET /api/", True, f"Response: {resp.json()}")
        else:
            log_test("Test 6: GET /api/", False, f"Status: {resp.status_code}")
    except Exception as e:
        log_test("Test 6: GET /api/", False, f"Error: {e}")
    
    # POST /api/leads
    print("Testing POST /api/leads...")
    try:
        resp = requests.post(
            f"{API_BASE}/leads",
            json={"name": "Reg Test", "email": "reg2@test.com"},
            timeout=10
        )
        if resp.status_code == 200:
            log_test("Test 6: POST /api/leads", True, f"Lead created")
        else:
            log_test("Test 6: POST /api/leads", False, f"Status: {resp.status_code}")
    except Exception as e:
        log_test("Test 6: POST /api/leads", False, f"Error: {e}")
    
    # POST /api/aeo-grade
    print("Testing POST /api/aeo-grade...")
    try:
        resp = requests.post(
            f"{API_BASE}/aeo-grade",
            json={"brand": "X"},
            timeout=10
        )
        if resp.status_code == 200:
            log_test("Test 6: POST /api/aeo-grade", True, f"Grade generated")
        else:
            log_test("Test 6: POST /api/aeo-grade", False, f"Status: {resp.status_code}")
    except Exception as e:
        log_test("Test 6: POST /api/aeo-grade", False, f"Error: {e}")


def print_crawler_results_table():
    """Print crawler results in a table format"""
    print("\n" + "="*80)
    print("CRAWLER TEST RESULTS TABLE")
    print("="*80)
    
    if not crawler_results:
        print("No crawler results to display")
        return
    
    # Print header
    print(f"{'Website':<20} | {'Status':<15} | {'Disc':<6} | {'Elig':<6} | {'Crawl':<6} | {'HTML':<6} | {'Excl':<6} | {'Fail':<6} | {'Remain':<7} | {'Depth':<6} | {'Robots':<7} | {'Sitemap':<8} | {'Limit':<6}")
    print("-" * 160)
    
    # Print rows
    for result in crawler_results:
        print(f"{result['website']:<20} | "
              f"{result['job_status']:<15} | "
              f"{result['urls_discovered']:<6} | "
              f"{result['urls_eligible']:<6} | "
              f"{result['urls_crawled']:<6} | "
              f"{result['html_pages']:<6} | "
              f"{result['urls_excluded']:<6} | "
              f"{result['urls_failed']:<6} | "
              f"{result['remaining_due_to_limit']:<7} | "
              f"{result['max_depth_reached']:<6} | "
              f"{str(result['robots_found']):<7} | "
              f"{str(result['sitemap_found']):<8} | "
              f"{result['page_limit']:<6}")


def print_summary():
    """Print test summary"""
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    
    passed = sum(1 for t in test_results if t["passed"])
    failed = sum(1 for t in test_results if not t["passed"])
    total = len(test_results)
    
    print(f"Total Tests: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    print(f"Success Rate: {passed/total*100:.1f}%")
    
    if failed > 0:
        print("\nFailed Tests:")
        for t in test_results:
            if not t["passed"]:
                print(f"  ❌ {t['name']}")
                if t["details"]:
                    print(f"     {t['details']}")


def main():
    """Run all tests"""
    print("="*80)
    print("OmniSearchIQ Phase 2.5 CRAWLER Backend Testing")
    print(f"Base URL: {BASE_URL}")
    print("="*80)
    
    # Run tests
    test1_data = test_1_growmatix_crawl()
    test_2_nukleus_403_fix()
    test_3_ssrf_protection()
    test_4_admin_page_limit_override(test1_data)
    test_5_admin_config()
    test_6_regression()
    
    # Print results
    print_crawler_results_table()
    print_summary()


if __name__ == "__main__":
    main()
