import os
import sys
import time
import json
import requests
from playwright.sync_api import sync_playwright

API_URL = "http://127.0.0.1:8000"
WEB_URL = "http://127.0.0.1:3000"
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"

def run_mobile_and_dialog():
    print("=" * 70, flush=True)
    print("CAPTURING MOBILE REPORTS & DIALOGS", flush=True)
    print("=" * 70, flush=True)

    login_resp = requests.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "principal", "password": "12345678"})
    token = login_resp.json()["access_token"]
    user_data = requests.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).json()

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox", "--disable-gpu"])
        
        # ── 1. Mobile Reports Screen ─────────────────────────────────────────
        mobile_ctx = browser.new_context(
            viewport={"width": 412, "height": 1800},
            user_agent="Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.0.0 Mobile Safari/537.36"
        )
        mob_page = mobile_ctx.new_page()
        mob_page.goto(WEB_URL, wait_until="domcontentloaded")
        mob_page.evaluate(f"""() => {{
            localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
            localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(json.dumps(user_data))}));
            localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
            localStorage.setItem('auth_access_token', {json.dumps(token)});
            localStorage.setItem('token', {json.dumps(token)});
            localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('light'));
        }}""")
        mob_page.reload(wait_until="domcontentloaded")
        time.sleep(8)

        print("Clicking Reports tab at (320, 60)...", flush=True)
        mob_page.mouse.click(320, 60)
        time.sleep(4)

        shot_mob1 = os.path.join(ARTIFACT_DIR, "principal_reports_04_mobile_overview.png")
        mob_page.screenshot(path=shot_mob1)
        print(f"Captured Mobile Reports: {shot_mob1}", flush=True)

        # On mobile, click Generate Preview (let's find coordinates or click around x=100)
        # In mobile view, Custom Attendance Report is after the 2 cards
        # Let's see what is on screen
        time.sleep(1)

        # ── 2. Desktop Date Picker Dialog ─────────────────────────────────────
        dt_ctx = browser.new_context(viewport={"width": 1280, "height": 1200})
        dt_page = dt_ctx.new_page()
        dt_page.goto(WEB_URL, wait_until="domcontentloaded")
        dt_page.evaluate(f"""() => {{
            localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
            localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(json.dumps(user_data))}));
            localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
            localStorage.setItem('auth_access_token', {json.dumps(token)});
            localStorage.setItem('token', {json.dumps(token)});
            localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('light'));
        }}""")
        dt_page.reload(wait_until="domcontentloaded")
        time.sleep(8)

        # Click Reports tab
        dt_page.mouse.click(360, 95)
        time.sleep(4)

        # Click "From Date" picker button at (85, 920)
        print("Clicking 'From Date' picker button at (85, 920)...", flush=True)
        dt_page.mouse.click(85, 920)
        time.sleep(2)

        shot_picker = os.path.join(ARTIFACT_DIR, "principal_reports_05_datepicker_dialog.png")
        dt_page.screenshot(path=shot_picker)
        print(f"Captured Date Picker Dialog: {shot_picker}", flush=True)

        browser.close()
    print("Done mobile and dialog captures!", flush=True)

if __name__ == "__main__":
    run_mobile_and_dialog()
