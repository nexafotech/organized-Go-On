import os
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

with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
        headless=True,
        args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
    )
    context = browser.new_context(viewport={"width": 412, "height": 915})
    page = context.new_page()

    token, user = get_auth_session("721025149001", "StudentPass123!")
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

    print("Clicking Day-wise pill at x=225, y=528...")
    page.click("body", position={"x": 225, "y": 528})
    time.sleep(2)

    # Scroll down 350px so calendar grid is in view
    print("Scrolling to calendar grid...")
    page.mouse.move(200, 500)
    page.mouse.wheel(0, 350)
    time.sleep(2)

    # 1. Capture Full Calendar View (Days 28, 29, 30, 31 visible with star badges)
    shot_cal = os.path.join(ARTIFACT_DIR, "test_student_calendar_holidays_view.png")
    page.screenshot(path=shot_cal)
    print("Saved test_student_calendar_holidays_view.png")

    # 2. Click Day 28 (Founders Day Celebration - Full Day Institution Holiday) at (157, 695)
    print("Clicking Day 28 at x=157, y=695...")
    page.click("body", position={"x": 157, "y": 695})
    time.sleep(2)

    # Scroll down to reveal FullDayBreakdownCard holiday banner
    print("Scrolling down to reveal breakdown card for Day 28...")
    page.mouse.move(200, 500)
    page.mouse.wheel(0, 420)
    time.sleep(2)
    shot_day28 = os.path.join(ARTIFACT_DIR, "test_student_calendar_full_day_holiday_tapped.png")
    page.screenshot(path=shot_day28)
    print("Saved test_student_calendar_full_day_holiday_tapped.png")

    # Scroll back up to click Day 30
    page.mouse.wheel(0, -420)
    time.sleep(2)

    # 3. Click Day 30 (Campus Deep Cleaning - Half Day Morning) at (254, 695)
    print("Clicking Day 30 at x=254, y=695...")
    page.click("body", position={"x": 254, "y": 695})
    time.sleep(2)

    # Scroll down to reveal FullDayBreakdownCard half-day holiday banner
    print("Scrolling down to reveal breakdown card for Day 30...")
    page.mouse.wheel(0, 420)
    time.sleep(2)
    shot_day30 = os.path.join(ARTIFACT_DIR, "test_student_calendar_half_day_holiday_tapped.png")
    page.screenshot(path=shot_day30)
    print("Saved test_student_calendar_half_day_holiday_tapped.png")

    # Scroll back up to click Day 21
    page.mouse.wheel(0, -420)
    time.sleep(2)

    # 4. Click Day 21 (Ordinary Class Day) at (158, 648)
    print("Clicking Day 21 at x=158, y=648...")
    page.click("body", position={"x": 158, "y": 648})
    time.sleep(2)

    # Scroll down
    print("Scrolling down to reveal breakdown card for Day 21...")
    page.mouse.wheel(0, 420)
    time.sleep(2)
    shot_day21 = os.path.join(ARTIFACT_DIR, "test_student_calendar_ordinary_date_tapped.png")
    page.screenshot(path=shot_day21)
    print("Saved test_student_calendar_ordinary_date_tapped.png")

    browser.close()
