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

def capture_suite():
    print("=" * 70, flush=True)
    print("CAPTURING COMPREHENSIVE PRINCIPAL REPORTS UI SUITE", flush=True)
    print("=" * 70, flush=True)

    login_resp = requests.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "principal", "password": "12345678"})
    token = login_resp.json()["access_token"]
    user_data = requests.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).json()
    print(f"Authenticated as: {user_data['full_name']} ({user_data['role']})", flush=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox", "--disable-gpu"])
        
        # ── Desktop Tall Viewport 1280x2400 to show full page without cutoffs ──
        context = browser.new_context(viewport={"width": 1280, "height": 2200})
        page = context.new_page()

        print("Navigating to Web app...", flush=True)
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

        print("Reloading Principal Dashboard...", flush=True)
        page.reload(wait_until="domcontentloaded", timeout=15000)
        time.sleep(8)

        # Click Reports tab
        print("Clicking Reports Tab...", flush=True)
        reports_btn = page.get_by_text("Reports", exact=True)
        if reports_btn.count() > 0:
            reports_btn.first.click()
        else:
            page.mouse.click(272, 60)
        time.sleep(5)

        # 1. Full Desktop Overview Screenshot (Height 2200)
        shot_full = os.path.join(ARTIFACT_DIR, "principal_reports_full_desktop.png")
        page.screenshot(path=shot_full)
        print(f"Captured Full Desktop: {shot_full}", flush=True)

        # 2. Standard Viewport 1280x900 screenshots (with scrolling)
        context_std = browser.new_context(viewport={"width": 1280, "height": 900})
        page_std = context_std.new_page()
        page_std.goto(WEB_URL, wait_until="domcontentloaded")
        page_std.evaluate(f"""() => {{
            localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
            localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(json.dumps(user_data))}));
            localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
            localStorage.setItem('auth_access_token', {json.dumps(token)});
            localStorage.setItem('token', {json.dumps(token)});
            localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('light'));
        }}""")
        page_std.reload(wait_until="domcontentloaded")
        time.sleep(8)
        reports_btn_std = page_std.get_by_text("Reports", exact=True)
        if reports_btn_std.count() > 0:
            reports_btn_std.first.click()
        else:
            page_std.mouse.click(272, 60)
        time.sleep(5)

        shot1 = os.path.join(ARTIFACT_DIR, "principal_reports_01_loaded.png")
        page_std.screenshot(path=shot1)
        print(f"Captured standard viewport 1: {shot1}", flush=True)

        browser.close()
    print("Suite completed successfully!", flush=True)

if __name__ == "__main__":
    capture_suite()
