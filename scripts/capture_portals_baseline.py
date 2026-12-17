import os
import sys
import time
import json
import requests
from playwright.sync_api import sync_playwright

API_URL = "http://127.0.0.1:8000"
WEB_URL = "http://127.0.0.1:8000"
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\a6e80ca8-ffe5-4ef6-8d58-9a47b86643b8\portal_baseline"
os.makedirs(ARTIFACT_DIR, exist_ok=True)

def capture_portal_screenshots(username, password, prefix):
    print(f"\n=======================================================")
    print(f"AUTHENTICATING AS {username.upper()} ({prefix})")
    print(f"=======================================================")
    resp = requests.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": username, "password": password})
    assert resp.status_code == 200, f"Login failed for {username}: {resp.text}"
    token = resp.json()["access_token"]

    resp_me = requests.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp_me.status_code == 200
    user_data = resp_me.json()
    user_json_str = json.dumps(user_data)
    print(f"[+] Authenticated: {user_data.get('username')} ({user_data.get('role')})")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-gpu"])
        
        # Desktop Viewport
        ctx = browser.new_context(viewport={"width": 1280, "height": 800})
        page = ctx.new_page()

        print(f"[{prefix}] Navigating to Flutter Web at {WEB_URL}...")
        page.goto(WEB_URL, wait_until="domcontentloaded", timeout=25000)
        page.wait_for_timeout(2500)

        # Inject session state in light mode
        page.evaluate(f"""() => {{
            localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
            localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(user_json_str)}));
            localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
            localStorage.setItem('am_token', {json.dumps(token)});
            localStorage.setItem('token', {json.dumps(token)});
            localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('light'));
        }}""")

        print(f"[{prefix}] Reloading in Light mode...")
        page.reload(wait_until="domcontentloaded", timeout=25000)
        page.wait_for_timeout(5000) # Give Flutter engine time to render

        shot_light = os.path.join(ARTIFACT_DIR, f"{prefix}_DASHBOARD_LIGHT.png")
        page.screenshot(path=shot_light)
        print(f"  [SAVED] {shot_light}")

        # Inject Dark mode
        print(f"[{prefix}] Switching to Dark mode...")
        page.evaluate("""() => {
            localStorage.setItem('flutter.pref_theme_mode', JSON.stringify('dark'));
        }""")
        page.reload(wait_until="domcontentloaded", timeout=25000)
        page.wait_for_timeout(5000)

        shot_dark = os.path.join(ARTIFACT_DIR, f"{prefix}_DASHBOARD_DARK.png")
        page.screenshot(path=shot_dark)
        print(f"  [SAVED] {shot_dark}")

        browser.close()

if __name__ == "__main__":
    capture_portal_screenshots("principal", "PrincipalPass123!", "BASELINE_PRINCIPAL")
    capture_portal_screenshots("hod_cse", "HodPass123!", "BASELINE_HOD")
    print("\nAll baseline portal captures completed!")
