import os
import sys
import time
import json
import requests
from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.abspath("."))
from app.core.security import create_access_token

CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE_URL = "http://127.0.0.1:8000"
SCREENSHOTS_DIR = os.path.abspath("report/screenshots")
os.makedirs(SCREENSHOTS_DIR, exist_ok=True)

# Generate token for Student 2 (User 13)
token = create_access_token(13, role="STUDENT")

res_user = requests.get(f"{BASE_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
user_json = res_user.json()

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
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(json.dumps(user_json))}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('am_token', {json.dumps(token)});
    }}""")

    page.reload(wait_until="networkidle", timeout=30000)
    time.sleep(4)

    # Click Attendance tab (Tab 1 at x=157, y=810)
    page.mouse.click(157, 810)
    time.sleep(3)

    # 1. Capture Top view (Daily attendance card)
    shot1 = os.path.join(SCREENSHOTS_DIR, "student_attendance_report_repaired_top.png")
    page.screenshot(path=shot1)
    print(f"Captured: {shot1}")

    # 2. Switch to Overall Attendance (click at x=300, y=194)
    print("Switching to Overall Attendance tab...")
    page.mouse.click(300, 194)
    time.sleep(2)
    shot_overall = os.path.join(SCREENSHOTS_DIR, "student_attendance_report_repaired_overall.png")
    page.screenshot(path=shot_overall)
    print(f"Captured: {shot_overall}")

    # Switch back to Daily Attendance (click at x=110, y=194)
    print("Switching back to Daily Attendance tab...")
    page.mouse.click(110, 194)
    time.sleep(2)

    # 3. Click "Prev" date button (at x=148, y=332)
    print("Clicking Prev date button...")
    page.mouse.click(148, 332)
    time.sleep(2)
    shot_prev = os.path.join(SCREENSHOTS_DIR, "student_attendance_report_repaired_prev_date.png")
    page.screenshot(path=shot_prev)
    print(f"Captured: {shot_prev}")

    # 4. Click "Next" date button (at x=350, y=332) to return to today
    print("Clicking Next date button...")
    page.mouse.click(350, 332)
    time.sleep(2)
    shot_return = os.path.join(SCREENSHOTS_DIR, "student_attendance_report_repaired_return_today.png")
    page.screenshot(path=shot_return)
    print(f"Captured: {shot_return}")

    # 5. Scroll 300px to see headline and circular periods
    page.mouse.move(210, 400)
    page.mouse.wheel(0, 300)
    time.sleep(2)
    shot2 = os.path.join(SCREENSHOTS_DIR, "student_attendance_report_repaired_day.png")
    page.screenshot(path=shot2)
    print(f"Captured: {shot2}")

    # 6. Scroll another 400px to see the 2-column period grid
    page.mouse.wheel(0, 400)
    time.sleep(2)
    shot3 = os.path.join(SCREENSHOTS_DIR, "student_attendance_report_repaired_grid.png")
    page.screenshot(path=shot3)
    print(f"Captured: {shot3}")

    browser.close()
    print("All visual verification screenshots captured!")
