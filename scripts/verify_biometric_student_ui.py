import os
import sys
sys.path.insert(0, os.path.abspath("."))
import time
import json
import sqlite3
import requests
from playwright.sync_api import sync_playwright

CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE_URL = "http://127.0.0.1:8000"
SCREENSHOTS_DIR = os.path.abspath("report/screenshots")
os.makedirs(SCREENSHOTS_DIR, exist_ok=True)

from app.core.security import create_access_token

def test_student(user_id, student_label):
    print(f"\n==========================================")
    print(f"Testing {student_label} (User ID: {user_id})")
    print(f"==========================================")

    # 1. Fetch fresh user & student profile
    token = create_access_token(user_id, role="STUDENT")
    headers = {"Authorization": f"Bearer {token}", "Cache-Control": "no-cache"}
    
    me_res = requests.get(f"{BASE_URL}/api/v1/auth/me", headers=headers)
    assert me_res.status_code == 200, f"auth/me failed: {me_res.text}"
    user_json = me_res.json()
    user_json_str = json.dumps(user_json)

    stu_res = requests.get(f"{BASE_URL}/api/v1/student/me", headers=headers)
    assert stu_res.status_code == 200, f"student/me failed: {stu_res.text}"
    stu_json = stu_res.json()
    print(f"API student/me response: is_face_enrolled={stu_json.get('is_face_enrolled')}, "
          f"face_templates_count={stu_json.get('face_templates_count')}, "
          f"biometric_status={stu_json.get('biometric_status')}")

    status_res = requests.get(f"{BASE_URL}/api/v1/student/enrollment-status", headers=headers)
    print(f"API enrollment-status response: {status_res.json()}")

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
        )
        context = browser.new_context(viewport={"width": 420, "height": 840})
        page = context.new_page()

        page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
        page.evaluate(f"""() => {{
            localStorage.clear();
            sessionStorage.clear();
            localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
            localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(user_json_str)}));
            localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
            localStorage.setItem('am_token', {json.dumps(token)});
        }}""")

        page.reload(wait_until="networkidle", timeout=30000)
        time.sleep(5)

        # 1. Click Profile tab in bottom navigation (approx x=367, y=810)
        page.mouse.click(367, 810)
        time.sleep(3)

        # Capture top of profile
        shot_top = os.path.join(SCREENSHOTS_DIR, f"{student_label}_profile_top.png")
        page.screenshot(path=shot_top)
        print(f"Saved: {shot_top}")

        # 2. Scroll down to show Biometric Face Enrollment card & button
        page.mouse.move(210, 400)
        page.mouse.wheel(0, 350)
        time.sleep(2)

        shot_card = os.path.join(SCREENSHOTS_DIR, f"{student_label}_profile_scrolled.png")
        page.screenshot(path=shot_card)
        print(f"Saved: {shot_card}")

        # 3. Tap Biometric Face Enrollment button (exact center is x=210, y=445)
        print("Clicking Biometric Face Enrollment button at (210, 445)...")
        page.mouse.click(210, 445)
        time.sleep(4)

        shot_screen = os.path.join(SCREENSHOTS_DIR, f"{student_label}_biometric_screen_step.png")
        page.screenshot(path=shot_screen)
        print(f"Saved: {shot_screen}")

        browser.close()

if __name__ == "__main__":
    # Test Student 1 (Reset / 0 templates)
    test_student(12, "student1_reset")

    # Test Student 2 (Enrolled / 3 templates)
    test_student(13, "student2_enrolled")
