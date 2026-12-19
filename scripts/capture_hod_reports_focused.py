import os
import time
import json
import requests
from playwright.sync_api import sync_playwright

API_URL = "http://127.0.0.1:8000"
WEB_URL = "http://127.0.0.1:3000"
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"

def capture_focused():
    login_resp = requests.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "mathu", "password": "12345678"})
    token = login_resp.json()["access_token"]
    user_data = requests.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).json()

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox", "--disable-gpu"])
        # Standard desktop view
        context = browser.new_context(viewport={"width": 1340, "height": 900})
        page = context.new_page()

        page.goto(WEB_URL, wait_until="domcontentloaded", timeout=20000)
        time.sleep(2)
        page.evaluate(f"""() => {{
            localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
            localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(json.dumps(user_data))}));
            localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
            localStorage.setItem('auth_access_token', {json.dumps(token)});
            localStorage.setItem('token', {json.dumps(token)});
            localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('light'));
        }}""")

        page.reload(wait_until="domcontentloaded", timeout=20000)
        time.sleep(8)

        # Scroll down in increments to find and capture the Department Reports & Exports cards
        # In Flutter Web, scrolling can be done by mouse wheel or page.mouse.wheel
        print("Capturing Top Overview...")
        page.screenshot(path=os.path.join(ARTIFACT_DIR, "hod_overview_viewport_top.png"))

        print("Scrolling down to Reports section...")
        page.mouse.move(670, 450)
        page.mouse.wheel(0, 700)
        time.sleep(3)
        page.screenshot(path=os.path.join(ARTIFACT_DIR, "hod_reports_attendance_filters_visible.png"))

        print("Scrolling further down to Attendance Preview tables...")
        page.mouse.wheel(0, 600)
        time.sleep(3)
        page.screenshot(path=os.path.join(ARTIFACT_DIR, "hod_reports_attendance_tables_visible.png"))

        print("Scrolling further down to Faculty Substitution Card...")
        page.mouse.wheel(0, 800)
        time.sleep(3)
        page.screenshot(path=os.path.join(ARTIFACT_DIR, "hod_reports_substitutions_card_visible.png"))

        browser.close()
        print("Focused screenshots captured!")

if __name__ == "__main__":
    capture_focused()
