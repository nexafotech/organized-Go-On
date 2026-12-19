import os
import sys
import time
import json
import requests
from playwright.sync_api import sync_playwright

API_URL = "http://127.0.0.1:8000"
WEB_URL = "http://127.0.0.1:3000"
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"
os.makedirs(ARTIFACT_DIR, exist_ok=True)

print("=" * 60)
print("AUDIT: Verifying Complete Removal of Approvals Feature")
print("=" * 60)

# ── 1. Backend Endpoint Audits ────────────────────────────────────────────────
print("\n[Audit 1/4] Authenticating as Principal...")
resp_p = requests.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "principal", "password": "PrincipalPass123!"})
assert resp_p.status_code == 200, f"Principal login failed: {resp_p.text}"
p_token = resp_p.json()["access_token"]

resp_me = requests.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {p_token}"})
assert resp_me.status_code == 200
p_user = resp_me.json()
p_user_json_str = json.dumps(p_user)

print("[Audit 1/4] Authenticating as HOD...")
resp_h = requests.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "hod_cse", "password": "HodPass123!"})
assert resp_h.status_code == 200, f"HOD login failed: {resp_h.text}"
h_token = resp_h.json()["access_token"]

resp_hme = requests.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {h_token}"})
assert resp_hme.status_code == 200
h_user = resp_hme.json()
h_user_json_str = json.dumps(h_user)

print("\n[Audit 2/4] Testing backend endpoint removals...")
# Principal approvals GET
res_app = requests.get(f"{API_URL}/api/v1/principal/approvals", headers={"Authorization": f"Bearer {p_token}"})
print(f"  GET /api/v1/principal/approvals -> Status {res_app.status_code} (Expected: 404)")
assert res_app.status_code == 404, f"Expected 404, got {res_app.status_code}"

# Principal approvals action POST
res_act = requests.post(f"{API_URL}/api/v1/principal/approvals/1/action", json={"action": "APPROVE"}, headers={"Authorization": f"Bearer {p_token}"})
print(f"  POST /api/v1/principal/approvals/1/action -> Status {res_act.status_code} (Expected: 404/405)")
assert res_act.status_code in (404, 405), f"Expected 404/405, got {res_act.status_code}"

# HOD approval requests GET
res_hget = requests.get(f"{API_URL}/api/v1/hod/approval-requests", headers={"Authorization": f"Bearer {h_token}"})
print(f"  GET /api/v1/hod/approval-requests -> Status {res_hget.status_code} (Expected: 404)")
assert res_hget.status_code == 404, f"Expected 404, got {res_hget.status_code}"

# HOD approval requests POST
res_hpost = requests.post(f"{API_URL}/api/v1/hod/approval-requests", json={"title": "Test", "description": "Test"}, headers={"Authorization": f"Bearer {h_token}"})
print(f"  POST /api/v1/hod/approval-requests -> Status {res_hpost.status_code} (Expected: 404/405)")
assert res_hpost.status_code in (404, 405), f"Expected 404/405, got {res_hpost.status_code}"

# Principal dashboard metrics audit
res_dash = requests.get(f"{API_URL}/api/v1/principal/dashboard", headers={"Authorization": f"Bearer {p_token}"})
assert res_dash.status_code == 200
dash_data = res_dash.json()
assert dash_data["metrics"]["pending_approvals_count"] == 0, "pending_approvals_count must be 0"
print(f"  GET /api/v1/principal/dashboard -> pending_approvals_count = {dash_data['metrics']['pending_approvals_count']}")

# ── 2. Playwright Visual Audit ────────────────────────────────────────────────
print("\n[Audit 3/4] Launching Playwright browser for Principal visual inspection...")
with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox", "--disable-gpu"])

    # Desktop Viewport (1280x900)
    context = browser.new_context(viewport={"width": 1280, "height": 900})
    page = context.new_page()

    page.goto(WEB_URL, wait_until="networkidle", timeout=30000)
    time.sleep(2)

    # Inject Principal session (Light theme)
    page.evaluate(f"""() => {{
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(p_token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(p_user_json_str)}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('am_token', {json.dumps(p_token)});
        localStorage.setItem('token', {json.dumps(p_token)});
        localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('light'));
    }}""")

    page.reload(wait_until="networkidle", timeout=30000)
    time.sleep(6)

    # 1. Desktop Light Overview
    shot1 = os.path.join(ARTIFACT_DIR, "approvals_removed_01_desktop_light.png")
    page.screenshot(path=shot1)
    print(f"  [Screenshot] Desktop Light Overview: {shot1}")

    # 2. Desktop Dark Overview
    page.evaluate("""() => {
        localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('dark'));
    }""")
    page.reload(wait_until="networkidle", timeout=30000)
    time.sleep(6)

    shot2 = os.path.join(ARTIFACT_DIR, "approvals_removed_02_desktop_dark.png")
    page.screenshot(path=shot2)
    print(f"  [Screenshot] Desktop Dark Overview: {shot2}")

    # Return to Light theme
    page.evaluate("""() => {
        localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('light'));
    }""")
    page.reload(wait_until="networkidle", timeout=30000)
    time.sleep(6)

    # Remaining 5 tabs: Departments, Attendance, Reports, Announcements, Support
    # Tab coordinates roughly spaced across top tab bar (y=95)
    # Overview: ~100
    # Departments: ~210
    # Attendance: ~330
    # Reports: ~440
    # Announcements: ~560
    # Support: ~680

    print("  Clicking Departments tab...")
    page.mouse.click(210, 95)
    time.sleep(3)
    shot3 = os.path.join(ARTIFACT_DIR, "approvals_removed_03_departments.png")
    page.screenshot(path=shot3)
    print(f"  [Screenshot] Departments Tab: {shot3}")

    print("  Clicking Attendance tab...")
    page.mouse.click(330, 95)
    time.sleep(3)
    shot4 = os.path.join(ARTIFACT_DIR, "approvals_removed_04_attendance.png")
    page.screenshot(path=shot4)
    print(f"  [Screenshot] Attendance Tab: {shot4}")

    print("  Clicking Reports tab...")
    page.mouse.click(440, 95)
    time.sleep(3)
    shot5 = os.path.join(ARTIFACT_DIR, "approvals_removed_05_reports.png")
    page.screenshot(path=shot5)
    print(f"  [Screenshot] Reports Tab: {shot5}")

    print("  Clicking Announcements tab...")
    page.mouse.click(560, 95)
    time.sleep(3)
    shot6 = os.path.join(ARTIFACT_DIR, "approvals_removed_06_announcements.png")
    page.screenshot(path=shot6)
    print(f"  [Screenshot] Announcements Tab: {shot6}")

    print("  Clicking Support tab...")
    page.mouse.click(680, 95)
    time.sleep(3)
    shot7 = os.path.join(ARTIFACT_DIR, "approvals_removed_07_support.png")
    page.screenshot(path=shot7)
    print(f"  [Screenshot] Support Tab: {shot7}")

    context.close()

    # Mobile Viewport (375x812)
    print("\n[Audit 4/4] Testing Mobile Viewport (375x812)...")
    m_context = browser.new_context(viewport={"width": 375, "height": 812})
    m_page = m_context.new_page()

    m_page.goto(WEB_URL, wait_until="networkidle", timeout=30000)
    time.sleep(2)
    m_page.evaluate(f"""() => {{
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(p_token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(p_user_json_str)}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('am_token', {json.dumps(p_token)});
        localStorage.setItem('token', {json.dumps(p_token)});
        localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('light'));
    }}""")
    m_page.reload(wait_until="networkidle", timeout=30000)
    time.sleep(6)

    shot8 = os.path.join(ARTIFACT_DIR, "approvals_removed_08_mobile_light.png")
    m_page.screenshot(path=shot8)
    print(f"  [Screenshot] Mobile Light: {shot8}")

    m_page.evaluate("""() => {
        localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('dark'));
    }""")
    m_page.reload(wait_until="networkidle", timeout=30000)
    time.sleep(6)

    shot9 = os.path.join(ARTIFACT_DIR, "approvals_removed_09_mobile_dark.png")
    m_page.screenshot(path=shot9)
    print(f"  [Screenshot] Mobile Dark: {shot9}")
    m_context.close()

    # HOD Portal Verification
    print("\nVerifying HOD Portal intactness...")
    h_context = browser.new_context(viewport={"width": 375, "height": 812})
    h_page = h_context.new_page()
    h_page.goto(WEB_URL, wait_until="networkidle", timeout=30000)
    time.sleep(2)
    h_page.evaluate(f"""() => {{
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(h_token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(h_user_json_str)}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('am_token', {json.dumps(h_token)});
        localStorage.setItem('token', {json.dumps(h_token)});
        localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('light'));
    }}""")
    h_page.reload(wait_until="networkidle", timeout=30000)
    time.sleep(6)

    shot10 = os.path.join(ARTIFACT_DIR, "approvals_removed_10_hod_dashboard.png")
    h_page.screenshot(path=shot10)
    print(f"  [Screenshot] HOD Portal: {shot10}")
    h_context.close()

    browser.close()

print("\n" + "=" * 60)
print("AUDIT COMPLETE: All tests passed & screenshots saved!")
print("=" * 60)
