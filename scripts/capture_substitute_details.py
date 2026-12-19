import os
import sys
import time
import json
import requests
from playwright.sync_api import sync_playwright

API_URL = "http://127.0.0.1:8000"
WEB_URL = "http://127.0.0.1:8000"
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8\portal_redesign"
os.makedirs(ARTIFACT_DIR, exist_ok=True)

resp = requests.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "hod_cse", "password": "HodPass123!"})
token = resp.json()["access_token"]
resp_me = requests.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
user_json = json.dumps(resp_me.json())

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-gpu"])
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    page = ctx.new_page()

    page.goto(WEB_URL, wait_until="domcontentloaded", timeout=30000)
    page.wait_for_timeout(2000)

    # Dark Theme
    page.evaluate(f"""() => {{
        localStorage.setItem('flutter.pref_custom_backend_url', JSON.stringify('http://127.0.0.1:8000'));
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(user_json)}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('am_token', {json.dumps(token)});
        localStorage.setItem('token', {json.dumps(token)});
        localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('dark'));
    }}""")
    page.reload(wait_until="domcontentloaded", timeout=30000)
    page.wait_for_timeout(10000)

    # Click Substitute in bottom nav (x=896, y=760)
    page.mouse.click(896, 760)
    page.wait_for_timeout(4000)

    shot_sub = os.path.join(ARTIFACT_DIR, "REDESIGNED_HOD_SUBSTITUTE_DARK.png")
    page.screenshot(path=shot_sub)
    print(f"Captured: {shot_sub}", flush=True)

    # Click "New Substitution" button in top-right of Substitute tab (x~1180, y~95)
    page.mouse.click(1180, 95)
    page.wait_for_timeout(3000)
    shot_wizard = os.path.join(ARTIFACT_DIR, "REDESIGNED_HOD_SUBSTITUTION_WIZARD_DARK.png")
    page.screenshot(path=shot_wizard)
    print(f"Captured: {shot_wizard}", flush=True)

    browser.close()
