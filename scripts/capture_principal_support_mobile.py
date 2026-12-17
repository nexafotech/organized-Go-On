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

    page.goto(BASE_URL, wait_until="domcontentloaded", timeout=20000)
    time.sleep(2)

    page.evaluate(f"""() => {{
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(user_json)}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('flutter.pref_custom_backend_url', JSON.stringify("{API_URL}"));
        localStorage.setItem('am_token', {json.dumps(token)});
    }}""")

    page.reload(wait_until="domcontentloaded", timeout=20000)
    time.sleep(5)
    return user

def run():
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
        )

        context = browser.new_context(viewport={"width": 412, "height": 915})
        page = context.new_page()

        print("1. Authenticating as Principal in mobile viewport...")
        setup_page(page, "principal", "12345678")

        # Scroll the tab bar left by dragging horizontally across y=100
        print("2. Scrolling TabBar to reveal Support tab...")
        page.mouse.move(380, 100)
        page.mouse.down()
        page.mouse.move(50, 100, steps=10)
        page.mouse.up()
        time.sleep(1)

        # Let's drag once more to make sure Support tab is fully in view
        page.mouse.move(380, 100)
        page.mouse.down()
        page.mouse.move(50, 100, steps=10)
        page.mouse.up()
        time.sleep(1)

        # Support tab should now be visible on the right of the tab bar
        page.mouse.click(360, 100)
        time.sleep(3)

        # Check if tickets list is loaded
        page.screenshot(path=os.path.join(ARTIFACT_DIR, "debug_mobile_tab_switched.png"))

        # Click the ticket PRIN-2026-00013 card (second card in list)
        print("3. Clicking ticket card...")
        # On mobile, cards are full width, card 2 is around y=300
        page.mouse.click(206, 290)
        time.sleep(3)

        # Capture mobile support thread
        shot_mobile = os.path.join(ARTIFACT_DIR, "test_principal_support_mobile.png")
        page.screenshot(path=shot_mobile)
        print(f"4. Captured mobile support thread: {shot_mobile}")

        browser.close()

if __name__ == "__main__":
    run()
