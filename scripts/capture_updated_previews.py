import os
import sys
import time
import json
import requests
from playwright.sync_api import sync_playwright

API_URL = "http://127.0.0.1:8000"
WEB_URL = "http://127.0.0.1:3000"
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"

def capture_updated_previews():
    print("=" * 70, flush=True)
    print("CAPTURING UPDATED RESPONSIVE PREVIEWS", flush=True)
    print("=" * 70, flush=True)

    login_resp = requests.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "principal", "password": "12345678"})
    token = login_resp.json()["access_token"]
    user_data = requests.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).json()

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox", "--disable-gpu"])
        
        # ── 1. Desktop Full Custom Preview ──────────────────────────────────
        context = browser.new_context(viewport={"width": 1340, "height": 2200})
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

        # Switch to Reports
        page.mouse.click(360, 95)
        time.sleep(4)

        # Click Generate Preview
        page.mouse.click(108, 985)
        time.sleep(5)

        shot_dt = os.path.join(ARTIFACT_DIR, "principal_reports_02_custom_preview.png")
        page.screenshot(path=shot_dt)
        print(f"Captured updated desktop preview: {shot_dt}", flush=True)

        # ── 2. Mobile Responsive Preview ─────────────────────────────────────
        mob_ctx = browser.new_context(
            viewport={"width": 412, "height": 1800},
            user_agent="Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.0.0 Mobile Safari/537.36"
        )
        mob_page = mob_ctx.new_page()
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

        mob_page.mouse.click(320, 60)
        time.sleep(4)

        # On mobile, Custom Attendance Report card starts below the first 2 cards.
        # Let's find "Generate Preview" button on mobile (it's at x ~ 100, y ~ 850 in mobile layout)
        mob_page.mouse.click(105, 845)
        time.sleep(5)

        shot_mob = os.path.join(ARTIFACT_DIR, "principal_reports_04_mobile_preview.png")
        mob_page.screenshot(path=shot_mob)
        print(f"Captured updated mobile preview: {shot_mob}", flush=True)

        browser.close()
    print("Done updated captures!", flush=True)

if __name__ == "__main__":
    capture_updated_previews()
