import os
import time
import json
import requests
from playwright.sync_api import sync_playwright

API_URL = "http://127.0.0.1:8000"
WEB_URL = "http://127.0.0.1:3000"
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"

def test_clicking_all_dept_classes():
    login_resp = requests.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "mathu", "password": "12345678"})
    token = login_resp.json()["access_token"]
    user_data = requests.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).json()

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox", "--disable-gpu"])
        context = browser.new_context(viewport={"width": 1340, "height": 900})
        page = context.new_page()

        api_logs = []
        page.on("request", lambda r: api_logs.append(f"--> {r.method} {r.url}") if "/api/v1/hod/students" in r.url else None)
        page.on("response", lambda r: api_logs.append(f"<-- {r.status} {r.url}") if "/api/v1/hod/students" in r.url else None)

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
        time.sleep(6)

        # 1. Click Students tab
        page.mouse.click(402, 860)
        time.sleep(4)

        # 2. Click Shortage chip
        print("Clicking Shortage chip...")
        page.mouse.click(1220, 140)
        time.sleep(3)

        # 3. Open dropdown
        print("Opening Class dropdown...")
        page.mouse.click(400, 140)
        time.sleep(2)

        # 4. Click Item 1: "All Department Classes" (x=400, y=143)
        print("Clicking 'All Department Classes' (Item 1)...")
        page.mouse.click(400, 143)
        time.sleep(3)

        shot = os.path.join(ARTIFACT_DIR, "repro_click_all_dept_classes.png")
        page.screenshot(path=shot)
        print(f"Captured: {shot}")

        print("\nAPI Calls:")
        for l in api_logs:
            print(l)

        browser.close()

if __name__ == "__main__":
    test_clicking_all_dept_classes()
