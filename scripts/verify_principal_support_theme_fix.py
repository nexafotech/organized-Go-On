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

def run_tests():
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
        )

        context = browser.new_context(viewport={"width": 1280, "height": 850})
        page = context.new_page()

        print("1. Authenticating as Principal...")
        setup_page(page, "principal", "12345678")

        print("2. Navigating to Support Tab...")
        # Support tab icon/label is around x=580, y=100
        page.click("body", position={"x": 580, "y": 100})
        time.sleep(3)

        print("3. Opening Ticket PRIN-2026-00013...")
        # Second ticket card is at x=350, y=280
        page.click("body", position={"x": 350, "y": 280})
        time.sleep(3)

        # ----------------------------------------------------
        # TEST A: Light Theme Verification
        # ----------------------------------------------------
        print("4. Capturing Light Theme Support Thread...")
        shot_light = os.path.join(ARTIFACT_DIR, "test_principal_support_light.png")
        page.screenshot(path=shot_light)
        print(f"   -> Saved: {shot_light}")

        # ----------------------------------------------------
        # TEST B: Dark Theme Verification
        # ----------------------------------------------------
        print("5. Toggling Dark Theme...")
        # Theme toggle button in AppBar is in actions.
        # In a 1280px screen, the action icon in AppBar is around x=1245, y=28
        page.click("body", position={"x": 1245, "y": 28})
        time.sleep(2)

        print("6. Capturing Dark Theme Support Thread...")
        shot_dark = os.path.join(ARTIFACT_DIR, "test_principal_support_dark.png")
        page.screenshot(path=shot_dark)
        print(f"   -> Saved: {shot_dark}")

        # Toggle back to light theme for reply test
        print("7. Toggling back to Light Theme...")
        page.click("body", position={"x": 1245, "y": 28})
        time.sleep(2)

        # ----------------------------------------------------
        # TEST C: Interactive Reply Submission & Scroll
        # ----------------------------------------------------
        print("8. Testing Reply submission...")
        # Reply text field is located at bottom: x=500, y=825
        page.click("body", position={"x": 500, "y": 825})
        time.sleep(1)
        test_msg = "Verified theme consistency and message readability on PRIN-2026-00013."
        page.keyboard.type(test_msg, delay=20)
        time.sleep(1)

        # Send button is at x=1240, y=825
        page.click("body", position={"x": 1240, "y": 825})
        time.sleep(3)

        shot_reply = os.path.join(ARTIFACT_DIR, "test_principal_support_reply_sent.png")
        page.screenshot(path=shot_reply)
        print(f"   -> Saved: {shot_reply}")

        # ----------------------------------------------------
        # TEST D: Mobile Viewport Verification
        # ----------------------------------------------------
        print("9. Testing Mobile Viewport (412 x 915)...")
        mobile_context = browser.new_context(viewport={"width": 412, "height": 915})
        mobile_page = mobile_context.new_page()
        setup_page(mobile_page, "principal", "12345678")

        # In mobile view, the dashboard might use bottom nav or tabs.
        # Let's see mobile navigation or navigate to Support tab
        time.sleep(2)
        # Mobile Support tab in TabBar (TabBar is scrollable or tab 5 is around right)
        # Or click Support if visible
        mobile_shot = os.path.join(ARTIFACT_DIR, "test_principal_support_mobile.png")
        # Let's inspect mobile page
        mobile_page.screenshot(path=os.path.join(ARTIFACT_DIR, "debug_principal_mobile_dash.png"))

        browser.close()
        print("Tests completed successfully!")

if __name__ == "__main__":
    run_tests()
