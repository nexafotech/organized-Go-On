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

        # -------------------------------------------------------------
        # Desktop Test (1280 x 850)
        # -------------------------------------------------------------
        print("\n--- 1. DESKTOP TEST (1280x850) ---")
        context = browser.new_context(viewport={"width": 1280, "height": 850})
        page = context.new_page()
        setup_page(page, "mathu", "12345678")

        print("Clicking HOD Avatar at x=1255, y=30...")
        page.click("body", position={"x": 1255, "y": 30})
        time.sleep(1.5)

        print("Clicking 'My Profile' at x=1150, y=110...")
        page.click("body", position={"x": 1150, "y": 110})
        time.sleep(3)

        profile_shot = os.path.join(ARTIFACT_DIR, "test_hod_profile_desktop.png")
        page.screenshot(path=profile_shot)
        print(f"Captured HOD Profile (Desktop): {profile_shot}")

        print("Scrolling down to center Departmental Scope & Assignment card...")
        page.mouse.wheel(0, 320)
        time.sleep(1.5)
        profile_shot_scrolled = os.path.join(ARTIFACT_DIR, "test_hod_profile_administrative_role.png")
        page.screenshot(path=profile_shot_scrolled)
        print(f"Captured Scrolled Profile: {profile_shot_scrolled}")

        # -------------------------------------------------------------
        # 2. Persistence Across Page Reload
        # -------------------------------------------------------------
        print("\n--- 2. VERIFYING PERSISTENCE ACROSS REFRESH ---")
        page.reload(wait_until="domcontentloaded", timeout=15000)
        time.sleep(5)

        print("Clicking HOD Avatar after reload at x=1255, y=30...")
        page.click("body", position={"x": 1255, "y": 30})
        time.sleep(1.5)

        print("Clicking 'My Profile' at x=1150, y=110...")
        page.click("body", position={"x": 1150, "y": 110})
        time.sleep(3)

        page.mouse.wheel(0, 320)
        time.sleep(1.5)
        persist_shot = os.path.join(ARTIFACT_DIR, "test_hod_profile_persisted.png")
        page.screenshot(path=persist_shot)
        print(f"Captured Persisted Profile: {persist_shot}")

        context.close()

        # -------------------------------------------------------------
        # 3. Mobile Test (412 x 915)
        # -------------------------------------------------------------
        print("\n--- 3. MOBILE TEST (412x915) ---")
        context_mobile = browser.new_context(viewport={"width": 412, "height": 915})
        page_mobile = context_mobile.new_page()
        setup_page(page_mobile, "mathu", "12345678")

        print("Clicking HOD Avatar in Mobile at x=385, y=30...")
        page_mobile.click("body", position={"x": 385, "y": 30})
        time.sleep(1.5)

        mob_menu = os.path.join(ARTIFACT_DIR, "debug_hod_mobile_menu.png")
        page_mobile.screenshot(path=mob_menu)
        print(f"Captured mobile menu: {mob_menu}")

        # In mobile menu, let's see its coordinate layout or click 'My Profile'
        # With Export above My Profile:
        # Header ~0..70, Export ~75..125, My Profile ~130..180
        print("Clicking 'My Profile' in mobile menu at x=300, y=155...")
        page_mobile.click("body", position={"x": 300, "y": 155})
        time.sleep(3)

        # Scroll to Departmental Scope
        page_mobile.mouse.wheel(0, 350)
        time.sleep(1.5)
        mob_profile = os.path.join(ARTIFACT_DIR, "test_hod_profile_mobile.png")
        page_mobile.screenshot(path=mob_profile)
        print(f"Captured Mobile Profile: {mob_profile}")

        context_mobile.close()
        browser.close()
        print("\nAll tests completed successfully!")

if __name__ == "__main__":
    run()
