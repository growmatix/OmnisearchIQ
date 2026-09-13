"""Backend tests for OmniSearchIQ Content Strategy - SERP opportunities & briefs."""
import os
import pytest
import requests

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://growmatix-next.preview.emergentagent.com').rstrip('/')

CREDS = {
    "nukleus": {"email": "algo.kundan@gmail.com", "password": "TestPass123"},
    "growmatix": {"email": "user_92156@example.com", "password": "TestPass123"},
}


@pytest.fixture(scope="module")
def sessions():
    out = {}
    for name, c in CREDS.items():
        r = requests.post(f"{BASE_URL}/api/osq/auth/login", json=c, timeout=30)
        assert r.status_code == 200, f"login failed for {name}: {r.status_code} {r.text}"
        token = r.json().get("token")
        assert token, f"no token for {name}"
        s = requests.Session()
        s.headers.update({"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
        out[name] = s
    return out


def _latest_audit(sess):
    r = sess.get(f"{BASE_URL}/api/osq/websites", timeout=30)
    assert r.status_code == 200, r.text
    websites = r.json()
    assert websites, "no websites"
    wid = websites[0].get("id")
    r = sess.get(f"{BASE_URL}/api/osq/websites/{wid}/audits", timeout=30)
    assert r.status_code == 200, r.text
    audits = r.json()
    if isinstance(audits, dict):
        audits = audits.get("audits") or audits.get("items") or []
    assert audits, "no audits"
    return audits[0]


@pytest.mark.parametrize("who", ["nukleus", "growmatix"])
def test_content_strategy_has_serp_and_briefs(sessions, who):
    sess = sessions[who]
    audit = _latest_audit(sess)
    aid = audit.get("id") or audit.get("_id") or audit.get("audit_id")
    assert aid, f"no id in audit: {audit}"

    r = sess.post(f"{BASE_URL}/api/osq/audits/{aid}/content-strategy", json={}, timeout=180)
    assert r.status_code == 200, f"regen failed: {r.status_code} {r.text[:400]}"
    strat = r.json()
    # Response might be {content_strategy: {...}} or the strategy itself
    if "serp_opportunities" not in strat and isinstance(strat.get("content_strategy"), dict):
        strat = strat["content_strategy"]

    assert isinstance(strat.get("serp_opportunities"), list), f"serp_opportunities missing/not list: keys={list(strat.keys())}"
    assert len(strat["serp_opportunities"]) > 0, f"serp_opportunities empty for {who}"

    # verify shape of one opp
    opp = strat["serp_opportunities"][0]
    for k in ("url", "page_type", "primary_topic"):
        assert k in opp, f"missing {k} in opp: {opp}"
    # format hints (list of {format, action})
    hints = opp.get("hints") or opp.get("format_hints") or opp.get("formats")
    assert hints and isinstance(hints, list) and len(hints) > 0, f"no format hints: {opp}"

    # serp_note
    assert strat.get("serp_note"), "serp_note missing"

    # briefs live under pages_to_create[].brief
    pages = strat.get("pages_to_create") or []
    briefs = [p.get("brief") for p in pages if isinstance(p, dict) and p.get("brief")]
    assert len(briefs) > 0, f"no briefs found for {who} (pages_to_create len={len(pages)})"

    b = briefs[0]
    expected_any = {"recommended_h1", "recommended_h2s", "questions_to_answer", "entities_to_explain",
                    "audience_intent", "internal_links_in", "schema_opportunity", "cta_objective"}
    keys_present = set(b.keys()) if isinstance(b, dict) else set()
    missing = expected_any - keys_present
    assert not missing, f"brief missing keys {missing}; got {keys_present}"
