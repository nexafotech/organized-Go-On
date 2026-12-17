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

def setup_page(page, username, password, width=1280, height=850):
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

def run_tests():
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
        )

        # =========================================================================
        # 1. ADMIN PORTAL: Holiday Management & Real-Time Conflict Detection
        # =========================================================================
        print("\n--- TEST 1: ADMIN HOLIDAY MANAGEMENT & CONFLICT DETECTION ---")
        context = browser.new_context(viewport={"width": 1280, "height": 850})
        page = context.new_page()
        setup_page(page, "admin", "AdminPass123!")

        print("Opening Holiday Management sheet as Admin...")
        page.click("body", position={"x": 1012, "y": 30})
        time.sleep(3)

        shot1 = os.path.join(ARTIFACT_DIR, "test_admin_holiday_management.png")
        page.screenshot(path=shot1)
        print(f"Captured: {shot1}")

        print("Opening Declare Holiday dialog...")
        page.click("body", position={"x": 790, "y": 145})
        time.sleep(3)

        shot2 = os.path.join(ARTIFACT_DIR, "test_admin_conflict_detection.png")
        page.screenshot(path=shot2)
        print(f"Captured: {shot2}")

        # Close dialog by clicking Cancel at x=560, y=790
        page.click("body", position={"x": 560, "y": 790})
        time.sleep(1)
        # Close sheet
        page.keyboard.press("Escape")
        time.sleep(1)
        context.close()

        # =========================================================================
        # 2. PRINCIPAL PORTAL: Shared View of All Holidays
        # =========================================================================
        print("\n--- TEST 2: PRINCIPAL SHARED HOLIDAY LIST ---")
        context = browser.new_context(viewport={"width": 1280, "height": 850})
        page = context.new_page()
        setup_page(page, "principal", "12345678")

        print("Tapping Holiday Management in Principal AppBar at x=1090, y=30...")
        page.click("body", position={"x": 1090, "y": 30})
        time.sleep(3)

        shot3 = os.path.join(ARTIFACT_DIR, "test_principal_holiday_shared_list.png")
        page.screenshot(path=shot3)
        print(f"Captured: {shot3}")
        context.close()

        # =========================================================================
        # 3. HOD PORTAL: Department Scoping & Isolation
        # =========================================================================
        print("\n--- TEST 3: HOD SCOPING & DEPARTMENT ISOLATION ---")
        context = browser.new_context(viewport={"width": 1280, "height": 850})
        page = context.new_page()
        setup_page(page, "mathu", "12345678")

        print("Tapping Holiday Management in HOD AppBar at x=1090, y=30...")
        page.click("body", position={"x": 1090, "y": 30})
        time.sleep(3)

        shot4 = os.path.join(ARTIFACT_DIR, "test_hod_holiday_declare_and_isolation.png")
        page.screenshot(path=shot4)
        print(f"Captured: {shot4}")

        # =========================================================================
        # 4. CANCELLATION WORKFLOW: Cancel October 31 Holiday
        # =========================================================================
        print("\n--- TEST 4: HOLIDAY CANCELLATION WORKFLOW ---")
        print("Cancelling holiday 8 (CSE Department Hackathon) via backend...")
        token_h, _ = get_auth_session("mathu", "12345678")
        cancel_res = requests.post(
            f"{API_URL}/api/v1/holidays/8/cancel",
            json={"cancellation_reason": "Event postponed to spring semester due to campus schedule"},
            headers={"Authorization": f"Bearer {token_h}"}
        )
        print(f"Cancel API result: {cancel_res.status_code} {cancel_res.text}")

        # Close and reopen sheet to verify cancelled status card
        page.keyboard.press("Escape")
        time.sleep(1)
        # Reopen sheet
        print("Reopening HOD Holiday sheet to view cancellation...")
        page.click("body", position={"x": 1090, "y": 30})
        time.sleep(3)

        shot5 = os.path.join(ARTIFACT_DIR, "test_holiday_cancellation_verified.png")
        page.screenshot(path=shot5)
        print(f"Captured: {shot5}")

        context.close()
        browser.close()

if __name__ == "__main__":
    run_tests()
