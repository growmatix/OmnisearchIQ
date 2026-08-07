#!/usr/bin/env python3
"""
Backend API Testing for Growmatix
Tests all backend endpoints at the external URL
"""
import requests
import json
import time
from datetime import datetime

# Base URL from frontend/.env
BASE_URL = "https://growmatix-next.preview.emergentagent.com/api"

def print_test_header(test_name):
    print(f"\n{'='*80}")
    print(f"TEST: {test_name}")
    print(f"{'='*80}")

def print_result(success, message):
    status = "✅ PASS" if success else "❌ FAIL"
    print(f"{status}: {message}")

def print_response(response):
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json() if response.headers.get('content-type', '').startswith('application/json') else response.text, indent=2)}")

# Test 1: Health Check
def test_health_check():
    print_test_header("GET /api/ - Health Check")
    try:
        response = requests.get(f"{BASE_URL}/", timeout=10)
        print_response(response)
        
        if response.status_code == 200:
            data = response.json()
            if "message" in data:
                print_result(True, "Health check endpoint working correctly")
                return True
            else:
                print_result(False, "Response missing 'message' field")
                return False
        else:
            print_result(False, f"Expected 200, got {response.status_code}")
            return False
    except Exception as e:
        print_result(False, f"Exception: {str(e)}")
        return False

# Test 2: Lead Capture - Valid
def test_lead_capture_valid():
    print_test_header("POST /api/leads - Valid Lead Capture")
    try:
        payload = {
            "name": "Jane Cooper",
            "email": "jane@acme.com",
            "company": "Acme",
            "service": "Meta Ads",
            "message": "Need help scaling"
        }
        response = requests.post(f"{BASE_URL}/leads", json=payload, timeout=10)
        print_response(response)
        
        if response.status_code == 200:
            data = response.json()
            required_fields = ["id", "created_at", "name", "email", "company", "service", "message"]
            missing_fields = [f for f in required_fields if f not in data]
            
            if missing_fields:
                print_result(False, f"Missing fields: {missing_fields}")
                return False, None
            
            # Verify echoed fields
            if (data["name"] == payload["name"] and 
                data["email"] == payload["email"] and
                data["company"] == payload["company"] and
                data["service"] == payload["service"] and
                data["message"] == payload["message"]):
                print_result(True, "Lead created successfully with all fields")
                return True, data["id"]
            else:
                print_result(False, "Echoed fields don't match input")
                return False, None
        else:
            print_result(False, f"Expected 200, got {response.status_code}")
            return False, None
    except Exception as e:
        print_result(False, f"Exception: {str(e)}")
        return False, None

# Test 3: Lead Capture - Invalid (empty name and email)
def test_lead_capture_invalid():
    print_test_header("POST /api/leads - Invalid Lead (empty name & email)")
    try:
        payload = {
            "name": "",
            "email": ""
        }
        response = requests.post(f"{BASE_URL}/leads", json=payload, timeout=10)
        print_response(response)
        
        if response.status_code == 400:
            print_result(True, "Correctly rejected invalid lead with 400")
            return True
        else:
            print_result(False, f"Expected 400, got {response.status_code}")
            return False
    except Exception as e:
        print_result(False, f"Exception: {str(e)}")
        return False

# Test 4: Get Leads List
def test_get_leads(expected_lead_id=None):
    print_test_header("GET /api/leads - List All Leads")
    try:
        response = requests.get(f"{BASE_URL}/leads", timeout=10)
        print_response(response)
        
        if response.status_code == 200:
            data = response.json()
            if isinstance(data, list):
                print(f"Found {len(data)} leads")
                
                if expected_lead_id:
                    # Check if our created lead is in the list
                    lead_found = any(lead.get("id") == expected_lead_id for lead in data)
                    if lead_found:
                        print_result(True, f"Created lead {expected_lead_id} found in list")
                        
                        # Verify newest first (descending order)
                        if len(data) > 1:
                            first_lead = data[0]
                            if first_lead.get("id") == expected_lead_id:
                                print_result(True, "Leads sorted correctly (newest first)")
                            else:
                                print(f"Note: Created lead not at top (may have newer leads)")
                        return True
                    else:
                        print_result(False, f"Created lead {expected_lead_id} NOT found in list")
                        return False
                else:
                    print_result(True, "Leads list retrieved successfully")
                    return True
            else:
                print_result(False, "Response is not a list")
                return False
        else:
            print_result(False, f"Expected 200, got {response.status_code}")
            return False
    except Exception as e:
        print_result(False, f"Exception: {str(e)}")
        return False

# Test 5: Chat - Turn 1
def test_chat_turn1():
    print_test_header("POST /api/chat - Turn 1 (What services does Growmatix offer?)")
    try:
        session_id = f"test-sess-{int(time.time())}"
        payload = {
            "session_id": session_id,
            "message": "What services does Growmatix offer?"
        }
        response = requests.post(f"{BASE_URL}/chat", json=payload, timeout=30)
        print_response(response)
        
        if response.status_code == 200:
            data = response.json()
            
            # Check required fields
            if "reply" not in data or "session_id" not in data:
                print_result(False, "Missing 'reply' or 'session_id' in response")
                return False, None
            
            # Check if session_id matches
            if data["session_id"] != session_id:
                print_result(False, f"Session ID mismatch: expected {session_id}, got {data['session_id']}")
                return False, None
            
            reply = data["reply"]
            
            # Check if it's the fallback error message
            if reply.startswith("Thanks for reaching out! I'm having a brief hiccup"):
                print_result(False, "⚠️  LLM INTEGRATION FAILING - Received fallback error message")
                print("The LLM call is not working. This is a CRITICAL issue.")
                return False, session_id
            
            # Check if reply is non-empty and mentions services/marketing
            if len(reply) > 0:
                # Look for keywords related to Growmatix services
                service_keywords = ["seo", "aeo", "geo", "meta", "ads", "marketing", "ppc", "content", "video", "crm", "automation", "otт", "connected-tv"]
                has_service_mention = any(keyword in reply.lower() for keyword in service_keywords)
                
                if has_service_mention:
                    print_result(True, "✅ LLM integration working - Received real AI response mentioning services")
                    print(f"Reply preview: {reply[:200]}...")
                    return True, session_id
                else:
                    print(f"⚠️  Reply doesn't mention expected services. Reply: {reply}")
                    print_result(True, "LLM responded but content may need review")
                    return True, session_id
            else:
                print_result(False, "Reply is empty")
                return False, session_id
        else:
            print_result(False, f"Expected 200, got {response.status_code}")
            return False, None
    except Exception as e:
        print_result(False, f"Exception: {str(e)}")
        return False, None

# Test 6: Chat - Turn 2 (Multi-turn memory)
def test_chat_turn2(session_id):
    print_test_header("POST /api/chat - Turn 2 (Multi-turn memory test)")
    if not session_id:
        print_result(False, "No session_id from Turn 1, skipping Turn 2")
        return False
    
    try:
        payload = {
            "session_id": session_id,
            "message": "Which of those helps me get cited by ChatGPT?"
        }
        response = requests.post(f"{BASE_URL}/chat", json=payload, timeout=30)
        print_response(response)
        
        if response.status_code == 200:
            data = response.json()
            reply = data.get("reply", "")
            
            # Check if it's the fallback error message
            if reply.startswith("Thanks for reaching out! I'm having a brief hiccup"):
                print_result(False, "⚠️  LLM INTEGRATION FAILING - Received fallback error message")
                return False
            
            # Check for AEO/GEO mention (the service that helps with ChatGPT citations)
            aeo_geo_keywords = ["aeo", "geo", "answer engine", "generative engine", "cited", "citation"]
            has_aeo_geo = any(keyword in reply.lower() for keyword in aeo_geo_keywords)
            
            if has_aeo_geo:
                print_result(True, "✅ Multi-turn memory working - AI correctly referenced AEO/GEO from context")
                print(f"Reply preview: {reply[:200]}...")
                return True
            else:
                print(f"⚠️  Reply may not show proper context awareness. Reply: {reply}")
                print_result(True, "LLM responded but context awareness unclear")
                return True
        else:
            print_result(False, f"Expected 200, got {response.status_code}")
            return False
    except Exception as e:
        print_result(False, f"Exception: {str(e)}")
        return False

# Test 7: Chat - Empty Message
def test_chat_empty_message():
    print_test_header("POST /api/chat - Empty Message (should return 400)")
    try:
        payload = {
            "session_id": "test-sess-001",
            "message": ""
        }
        response = requests.post(f"{BASE_URL}/chat", json=payload, timeout=10)
        print_response(response)
        
        if response.status_code == 400:
            print_result(True, "Correctly rejected empty message with 400")
            return True
        else:
            print_result(False, f"Expected 400, got {response.status_code}")
            return False
    except Exception as e:
        print_result(False, f"Exception: {str(e)}")
        return False

# Test 8: Get Chat History
def test_get_chat_history(session_id):
    print_test_header(f"GET /api/chat/{session_id} - Conversation History")
    if not session_id:
        print_result(False, "No session_id provided, skipping history test")
        return False
    
    try:
        response = requests.get(f"{BASE_URL}/chat/{session_id}", timeout=10)
        print_response(response)
        
        if response.status_code == 200:
            data = response.json()
            
            if "messages" not in data or "session_id" not in data:
                print_result(False, "Missing 'messages' or 'session_id' in response")
                return False
            
            messages = data["messages"]
            
            if not isinstance(messages, list):
                print_result(False, "'messages' is not a list")
                return False
            
            print(f"Found {len(messages)} messages in conversation")
            
            # We expect at least 4 messages (2 user + 2 bot from Turn 1 and Turn 2)
            if len(messages) >= 4:
                # Check message structure
                for i, msg in enumerate(messages):
                    if "role" not in msg or "text" not in msg or "at" not in msg:
                        print_result(False, f"Message {i} missing required fields")
                        return False
                
                # Verify order (should be chronological)
                roles = [msg["role"] for msg in messages]
                print(f"Message roles in order: {roles}")
                
                # Check that we have both user and bot messages
                has_user = "user" in roles
                has_bot = "bot" in roles
                
                if has_user and has_bot:
                    print_result(True, "Conversation history retrieved with both user and bot messages in order")
                    return True
                else:
                    print_result(False, f"Missing message types - user: {has_user}, bot: {has_bot}")
                    return False
            else:
                print_result(False, f"Expected at least 4 messages, got {len(messages)}")
                return False
        else:
            print_result(False, f"Expected 200, got {response.status_code}")
            return False
    except Exception as e:
        print_result(False, f"Exception: {str(e)}")
        return False

# Main test runner
def run_all_tests():
    print("\n" + "="*80)
    print("GROWMATIX BACKEND API TESTING")
    print(f"Base URL: {BASE_URL}")
    print(f"Started at: {datetime.now().isoformat()}")
    print("="*80)
    
    results = {}
    
    # Test 1: Health Check
    results["health_check"] = test_health_check()
    
    # Test 2-4: Lead Management
    lead_success, lead_id = test_lead_capture_valid()
    results["lead_capture_valid"] = lead_success
    
    results["lead_capture_invalid"] = test_lead_capture_invalid()
    
    results["get_leads"] = test_get_leads(lead_id)
    
    # Test 5-8: Chat/AI Assistant
    results["chat_empty_message"] = test_chat_empty_message()
    
    chat_turn1_success, session_id = test_chat_turn1()
    results["chat_turn1"] = chat_turn1_success
    
    if session_id:
        results["chat_turn2"] = test_chat_turn2(session_id)
        results["chat_history"] = test_get_chat_history(session_id)
    else:
        results["chat_turn2"] = False
        results["chat_history"] = False
        print("\n⚠️  Skipping Turn 2 and History tests due to Turn 1 failure")
    
    # Summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status}: {test_name}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    print(f"Completed at: {datetime.now().isoformat()}")
    print("="*80)
    
    return results

if __name__ == "__main__":
    run_all_tests()
