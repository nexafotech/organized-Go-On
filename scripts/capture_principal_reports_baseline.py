import os
import sys
import time
import json
import requests
from playwright.sync_api import sync_playwright

API_URL = "http://127.0.0.1:8000"
WEB_URL = "http://127.0.0.1:3000"
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"

print("1. Authenticating as Principal...")
resp = requests.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "principal", "password": "12345678"})
assert resp.status_code == 200, f"Login failed: {resp.text}"
token = resp.json()["access_token"]
user_data = requests.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).json()
print(f"Authenticated as: {user_data.get('full_name')} ({user_data.get('role')})")

with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox", "--disable-gpu"])
    context = browser.new_context(viewport={"width": 1280, "height": 800})
    page = context.new_page()

    print("Navigating to Web URL...")
    page.goto(WEB_URL, wait_until="domcontentloaded", timeout=15000)
    time.sleep(2)

    page.evaluate(f"""() => {{
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(json.dumps(user_data))}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('auth_access_token', {json.dumps(token)});
        localStorage.setItem('token', {json.dumps(token)});
        localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('light'));
    }}""")

    print("Reloading to land on Principal Dashboard...")
    page.reload(wait_until="domcontentloaded", timeout=15000)
    time.sleep(8)

    # In Flutter Web, the tabs are: 0: Overview, 1: Departments, 2: Attendance, 3: Reports, 4: Announcements, 5: Support
    # Let's click Reports tab: in Desktop 1280 width, the tab bar has "Reports"
    print("Clicking Reports tab...")
    # The tab has text "Reports" or icon
    # In Flutter Web, we can find text "Reports"
    reports_tab = page.get_by_text("Reports", exact=True)
    if reports_tab.count() > 0:
        reports_tab.first.click()
    else:
        # Click near the tab coordinates or evaluate
        print("Finding tab coordinates...")
        page.mouse.click(360, 95)
    time.sleep(5)

    shot = os.path.join(ARTIFACT_DIR, "principal_reports_original_baseline.png")
    page.screenshot(path=shot)
    print(f"Captured baseline screenshot: {shot}")

    browser.close()
