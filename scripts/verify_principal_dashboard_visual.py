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

print("[Principal Audit] 1. Authenticating as Principal...")
resp = requests.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "principal", "password": "PrincipalPass123!"})
assert resp.status_code == 200, f"Login failed: {resp.text}"
token = resp.json()["access_token"]

resp_me = requests.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
assert resp_me.status_code == 200
user_data = resp_me.json()
user_json_str = json.dumps(user_data)
print(f"[Principal Audit] Authenticated user: {user_data['username']} ({user_data['role']})")

with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox", "--disable-gpu"])
    
    # ── Test Desktop Viewport (1280x900) ──────────────────────────────────────
    context = browser.new_context(viewport={"width": 1280, "height": 900})
    page = context.new_page()

    print("[Principal Audit] Loading Flutter Web application...")
    page.goto(WEB_URL, wait_until="networkidle", timeout=30000)
    time.sleep(2)

    # Inject authenticated state
    page.evaluate(f"""() => {{
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(user_json_str)}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('am_token', {json.dumps(token)});
        localStorage.setItem('token', {json.dumps(token)});
        localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('light'));
    }}""")

    print("[Principal Audit] Reloading with credentials in Light theme...")
    page.reload(wait_until="networkidle", timeout=30000)
    time.sleep(6)

    shot1 = os.path.join(ARTIFACT_DIR, "principal_01_overview_light.png")
    page.screenshot(path=shot1)
    print(f"[Principal Audit] Captured: {shot1}")

    # ── Toggle Dark Theme ───────────────────────────────────────────────────────
    print("[Principal Audit] Toggling Dark theme...")
    page.evaluate("""() => {
        localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('dark'));
    }""")
    page.reload(wait_until="networkidle", timeout=30000)
    time.sleep(6)

    shot2 = os.path.join(ARTIFACT_DIR, "principal_02_overview_dark.png")
    page.screenshot(path=shot2)
    print(f"[Principal Audit] Captured: {shot2}")

    # ── Switch to Departments Tab ──────────────────────────────────────────────
    print("[Principal Audit] Switching back to Light theme for tab verification...")
    page.evaluate("""() => {
        localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('light'));
    }""")
    page.reload(wait_until="networkidle", timeout=30000)
    time.sleep(6)

    # Click Tab 1: Departments (approx x=230, y=95)
    print("[Principal Audit] Clicking Departments tab...")
    page.mouse.click(230, 95)
    time.sleep(3)

    shot3 = os.path.join(ARTIFACT_DIR, "principal_03_departments_tab.png")
    page.screenshot(path=shot3)
    print(f"[Principal Audit] Captured: {shot3}")

    # Click Tab 2: Attendance (approx x=340, y=95)
    print("[Principal Audit] Clicking Attendance tab...")
    page.mouse.click(340, 95)
    time.sleep(3)

    shot4 = os.path.join(ARTIFACT_DIR, "principal_04_attendance_tab.png")
    page.screenshot(path=shot4)
    print(f"[Principal Audit] Captured: {shot4}")

    # Click Tab 4: Reports (approx x=580, y=95)
    print("[Principal Audit] Clicking Reports tab...")
    page.mouse.click(580, 95)
    time.sleep(3)

    shot5 = os.path.join(ARTIFACT_DIR, "principal_05_reports_tab.png")
    page.screenshot(path=shot5)
    print(f"[Principal Audit] Captured: {shot5}")

    # Return to Tab 0: Overview (approx x=110, y=95) & Refresh
    print("[Principal Audit] Returning to Overview tab...")
    page.mouse.click(110, 95)
    time.sleep(2)
    page.reload(wait_until="networkidle", timeout=30000)
    time.sleep(6)

    shot6 = os.path.join(ARTIFACT_DIR, "principal_06_return_overview_after_refresh.png")
    page.screenshot(path=shot6)
    print(f"[Principal Audit] Captured: {shot6}")
    context.close()

    # ── Mobile Viewport Test (375x812) ─────────────────────────────────────────
    print("[Principal Audit] Testing mobile viewport (375x812)...")
    m_context = browser.new_context(viewport={"width": 375, "height": 812})
    m_page = m_context.new_page()

    m_page.goto(WEB_URL, wait_until="networkidle", timeout=30000)
    time.sleep(2)
    m_page.evaluate(f"""() => {{
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(user_json_str)}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('am_token', {json.dumps(token)});
        localStorage.setItem('token', {json.dumps(token)});
        localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('light'));
    }}""")
    m_page.reload(wait_until="networkidle", timeout=30000)
    time.sleep(6)

    shot7 = os.path.join(ARTIFACT_DIR, "principal_07_mobile_viewport.png")
    m_page.screenshot(path=shot7)
    print(f"[Principal Audit] Captured: {shot7}")
    m_context.close()

    browser.close()

print("[Principal Audit] All visual screenshots captured successfully!")
