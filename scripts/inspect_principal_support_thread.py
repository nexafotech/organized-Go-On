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
    data = res.json()
    token = data["access_token"]
    me_res = requests.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    user = me_res.json()
    return token, user

def setup_page(page, username, password):
    token, user = get_auth_session(username, password)
    user_json = json.dumps(user)

    page.goto(BASE_URL, wait_until="domcontentloaded", timeout=15000)
    time.sleep(2)

    page.evaluate(f"""() => {{
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(user_json)}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('flutter.pref_custom_backend_url', JSON.stringify("{API_URL}"));
        localStorage.setItem('am_token', {json.dumps(token)});
    }}""")

    page.reload(wait_until="domcontentloaded", timeout=15000)
    time.sleep(5)
    return user

def run():
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
        )

        context = browser.new_context(viewport={"width": 1280, "height": 850})
        page = context.new_page()
        setup_page(page, "principal", "12345678")

        print("Clicking Support tab at x=580, y=100...")
        page.click("body", position={"x": 580, "y": 100})
        time.sleep(3)

        shot_support_tab = os.path.join(ARTIFACT_DIR, "debug_principal_support_tab.png")
        page.screenshot(path=shot_support_tab)
        print(f"Captured Support tab list: {shot_support_tab}")

        # In the support ticket list, let's click PRIN-2026-00013
        # In the screenshot, let's see where the cards are located
        print("Clicking ticket position...")
        # Tickets are listed as cards. First ticket is around y=210, second around y=290, third around y=370
        # Let's inspect debug_principal_support_tab.png or click the card containing PRIN-2026-00013
        # Ticket 3 is PRIN-2026-00013. Let's see its position in debug_principal_support_tab.png
        # For now, let's click at x=300, y=370 or inspect after
        browser.close()

if __name__ == "__main__":
    run()
