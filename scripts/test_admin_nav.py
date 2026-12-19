import os
import sys
import time
import json
import requests
from playwright.sync_api import sync_playwright

CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE_URL = "http://127.0.0.1:3000"
API_URL = "http://127.0.0.1:8000"
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"

def get_auth_session(username, password):
    res = requests.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": username, "password": password})
    if res.status_code != 200:
        raise Exception(f"Login failed for {username}: {res.status_code} {res.text}")
    data = res.json()
    token = data["access_token"]
    me_res = requests.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    user = me_res.json()
    return token, user

def test_admin_holidays():
    print("Obtaining Admin session...")
    token, user = get_auth_session("admin", "AdminPass123!")
    user_json = json.dumps(user)

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
        )
        context = browser.new_context(viewport={"width": 1280, "height": 850})
        page = context.new_page()

        page.goto(BASE_URL, wait_until="domcontentloaded", timeout=15000)
        time.sleep(3)

        page.evaluate(f"""() => {{
            localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
            localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(user_json)}));
            localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
            localStorage.setItem('flutter.pref_custom_backend_url', JSON.stringify("{API_URL}"));
            localStorage.setItem('am_token', {json.dumps(token)});
        }}""")

        print("Reloading into Admin Dashboard...", flush=True)
        page.reload(wait_until="domcontentloaded", timeout=15000)
        time.sleep(6)

        shot1 = os.path.join(ARTIFACT_DIR, "debug_admin_dashboard_loaded.png")
        page.screenshot(path=shot1)
        print("Captured admin dashboard:", shot1)

        browser.close()

if __name__ == "__main__":
    test_admin_holidays()
