import os
import time
import json
import requests
from playwright.sync_api import sync_playwright

API_URL = "http://127.0.0.1:8000"
WEB_URL = "http://127.0.0.1:3000"
ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"

def test_dropdown():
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

        # Go to Students tab (x=402, y=860)
        page.mouse.click(402, 860)
        time.sleep(4)
        print("At Students tab.")

        # Let's see: Where is the Class dropdown?
        # In 1340x900:
        # Search is top (around y=80).
        # Under search is Filter Class dropdown (from x=16 to ~x=1150, y=140).
        # Next to it is Shortage (<75%) chip (around x=1220, y=140).
        # Let's take screenshot of this exact state:
        page.screenshot(path=os.path.join(ARTIFACT_DIR, "step_01_all_classes.png"))

        # Click on Shortage chip (x=1220, y=140)
        print("Clicking Shortage chip...")
        page.mouse.click(1220, 140)
        time.sleep(3)
        page.screenshot(path=os.path.join(ARTIFACT_DIR, "step_02_shortage_clicked.png"))

        # Click on Class dropdown (x=400, y=140)
        print("Clicking Class dropdown...")
        page.mouse.click(400, 140)
        time.sleep(2)
        page.screenshot(path=os.path.join(ARTIFACT_DIR, "step_03_dropdown_opened.png"))

        # In dropdown menu:
        # Items are usually rendered below or above:
        # Item 1: All Department Classes
        # Item 2: II Year CSE Cyber Security - Class 1
        # Item 3: III Year CSE Cyber Security - Class 2
        # Let's click on Item 3 (Class 2, III Year):
        print("Clicking on Class 2 (III Year)...")
        # In Flutter Web desktop, popup menu appears near y=220
        page.mouse.click(400, 240)
        time.sleep(3)
        page.screenshot(path=os.path.join(ARTIFACT_DIR, "step_04_class2_selected.png"))

        # Now click on Class dropdown again:
        print("Clicking Class dropdown again...")
        page.mouse.click(400, 140)
        time.sleep(2)
        # Click on Item 1: "All Department Classes" (around y=140 or y=160)
        print("Clicking All Department Classes...")
        page.mouse.click(400, 160)
        time.sleep(3)
        page.screenshot(path=os.path.join(ARTIFACT_DIR, "step_05_back_to_all.png"))

        print("\n--- Network calls captured ---")
        for log in api_logs:
            print(log)

        browser.close()

if __name__ == "__main__":
    test_dropdown()
