import os
import sys
import time
import json
import requests
from playwright.sync_api import sync_playwright

API_URL = "http://127.0.0.1:8000"
WEB_URL = "http://127.0.0.1:3000"
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"

def test_picker():
    login_resp = requests.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "principal", "password": "12345678"})
    token = login_resp.json()["access_token"]
    user_data = requests.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).json()

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox", "--disable-gpu"])
        context = browser.new_context(viewport={"width": 1340, "height": 1200})
        page = context.new_page()
        page.goto(WEB_URL, wait_until="domcontentloaded")
        page.evaluate(f"""() => {{
            localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
            localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(json.dumps(user_data))}));
            localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
            localStorage.setItem('auth_access_token', {json.dumps(token)});
            localStorage.setItem('token', {json.dumps(token)});
            localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('light'));
        }}""")
        page.reload(wait_until="domcontentloaded")
        time.sleep(8)

        page.mouse.click(360, 95)
        time.sleep(4)

        # Click From Date button at (88, 705)
        print("Clicking From Date at (88, 705)...", flush=True)
        page.mouse.click(88, 705)
        time.sleep(2)

        shot = os.path.join(ARTIFACT_DIR, "principal_reports_datepicker_modal.png")
        page.screenshot(path=shot)
        print("Saved:", shot)
        browser.close()

if __name__ == "__main__":
    test_picker()
