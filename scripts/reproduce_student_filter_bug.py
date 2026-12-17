import os
import time
import json
import requests
from playwright.sync_api import sync_playwright

API_URL = "http://127.0.0.1:8000"
WEB_URL = "http://127.0.0.1:3000"
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"

def reproduce():
    login_resp = requests.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "mathu", "password": "12345678"})
    token = login_resp.json()["access_token"]
    user_data = requests.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}).json()

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", headless=True, args=["--no-sandbox", "--disable-gpu"])
        context = browser.new_context(viewport={"width": 1340, "height": 900})
        page = context.new_page()

        # Intercept and log network requests
        api_calls = []
        page.on("request", lambda req: api_calls.append(f"REQ: {req.method} {req.url}") if "/api/" in req.url else None)
        page.on("response", lambda resp: api_calls.append(f"RESP: {resp.status} {resp.url}") if "/api/" in resp.url else None)

        print("Navigating to Web app...")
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

        # Click on "Students" tab in bottom navigation
        # Navigation bar has: Overview (idx 0), Students (idx 1), Timetable (idx 2), Substitute (idx 3), Support (idx 4)
        # In 1340x900, bottom navigation bar items are spaced horizontally across the bottom
        print("Clicking on Students navigation item...")
        # Bottom nav item width is 1340 / 5 = 268. Overview is ~134, Students is ~134 + 268 = 402, y=860
        page.mouse.click(402, 860)
        time.sleep(4)

        shot1 = os.path.join(ARTIFACT_DIR, "repro_01_students_tab_initial.png")
        page.screenshot(path=shot1)
        print(f"Captured initial Students tab: {shot1}")

        # Now let's see what network requests were made so far
        print("\n--- Network requests after opening Students tab ---")
        for c in api_calls[-10:]:
            print(c)

        browser.close()

if __name__ == "__main__":
    reproduce()
