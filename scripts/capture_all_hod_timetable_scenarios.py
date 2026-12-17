import os
import sys
import time
import json
import httpx
from playwright.sync_api import sync_playwright

CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
BASE_URL = "http://127.0.0.1:3000"
API_URL = "http://127.0.0.1:8000"
ARTIFACTS_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"
os.makedirs(ARTIFACTS_DIR, exist_ok=True)

print("Authenticating mathu...", flush=True)
resp = httpx.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "mathu", "password": "password123"})
assert resp.status_code == 200, f"Login failed: {resp.text}"
token = resp.json()["access_token"]

resp_me = httpx.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
user_data = resp_me.json()
user_json_str = json.dumps(user_data)

with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
        headless=True,
        args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
    )
    # Exact mobile viewport: 360 x 780
    context = browser.new_context(
        viewport={"width": 360, "height": 780},
        device_scale_factor=2,
        is_mobile=True,
        has_touch=True,
    )
    page = context.new_page()

    print("Navigating to web app...", flush=True)
    page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
    time.sleep(2)

    page.evaluate(f"""() => {{
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(user_json_str)}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('am_token', {json.dumps(token)});
        localStorage.setItem('token', {json.dumps(token)});
    }}""")

    page.reload(wait_until="networkidle", timeout=30000)
    time.sleep(6)

    # 1. Switch to Timetable tab in bottom navigation
    print("Switching to Timetable tab...", flush=True)
    page.mouse.click(180, 745)
    time.sleep(3)

    # 2. Click 'MON' (Monday) weekday chip
    # In Department Timetable view:
    # Selector bar is at y ≈ 95
    # Weekday bar is at y ≈ 138: MON is around x = 40, TUE is around x = 95, etc.
    print("Clicking MON chip...", flush=True)
    page.mouse.click(42, 138)
    time.sleep(3)

    shot_mon = os.path.join(ARTIFACTS_DIR, "hod_timetable_monday_dept_p1_p2.png")
    page.screenshot(path=shot_mon)
    print(f"Captured: {shot_mon}", flush=True)

    # Scroll down to show Period 3, Period 4
    page.mouse.wheel(0, 320)
    time.sleep(2)
    shot_mon_scroll = os.path.join(ARTIFACTS_DIR, "hod_timetable_monday_dept_p3_p4.png")
    page.screenshot(path=shot_mon_scroll)
    print(f"Captured: {shot_mon_scroll}", flush=True)

    # 3. Tap on a class card (e.g. Period 3 Class 1) to open Detail Sheet
    print("Tapping on Class 1 card in Period 3 to open Detail Sheet...", flush=True)
    page.mouse.click(180, 350)
    time.sleep(2.5)

    shot_detail = os.path.join(ARTIFACTS_DIR, "hod_timetable_entry_detail_modal_full.png")
    page.screenshot(path=shot_detail)
    print(f"Captured: {shot_detail}", flush=True)

    # Close modal (tap Close button around x=300, y=700 or top area)
    page.mouse.click(180, 80)
    time.sleep(1.5)

    # 4. Click 'SAT' (Saturday) weekday chip to verify simultaneous conflict badges!
    # Weekday bar: SAT is towards the right, around x = 320, y = 138
    # Scroll weekday bar or click
    print("Clicking SAT chip to check conflict badges...", flush=True)
    # Drag weekday bar left
    page.mouse.move(300, 138)
    page.mouse.down()
    page.mouse.move(50, 138, steps=10)
    page.mouse.up()
    time.sleep(1)
    # Click SAT
    page.mouse.click(270, 138)
    time.sleep(3)

    shot_sat_conflict = os.path.join(ARTIFACTS_DIR, "hod_timetable_saturday_conflict_detected.png")
    page.screenshot(path=shot_sat_conflict)
    print(f"Captured: {shot_sat_conflict}", flush=True)

    # 5. Switch to 'Individual Class Timetable'
    print("Switching to Individual Class Timetable...", flush=True)
    page.mouse.click(260, 95)
    time.sleep(3)

    shot_indiv_c1 = os.path.join(ARTIFACTS_DIR, "hod_timetable_individual_class1_schedule.png")
    page.screenshot(path=shot_indiv_c1)
    print(f"Captured: {shot_indiv_c1}", flush=True)

    # Switch to Class 2
    # In Individual Class Timetable, class chips are at y ≈ 165: Class 1 at x ≈ 90, Class 2 at x ≈ 250
    print("Selecting Class 2 in Individual Class Timetable...", flush=True)
    page.mouse.click(250, 165)
    time.sleep(3)

    shot_indiv_c2 = os.path.join(ARTIFACTS_DIR, "hod_timetable_individual_class2_schedule.png")
    page.screenshot(path=shot_indiv_c2)
    print(f"Captured: {shot_indiv_c2}", flush=True)

    # 6. Dark Theme Verification
    print("Toggling dark theme...", flush=True)
    page.mouse.click(280, 40)
    time.sleep(2)

    shot_dark_dept = os.path.join(ARTIFACTS_DIR, "hod_timetable_dark_theme_verified.png")
    page.screenshot(path=shot_dark_dept)
    print(f"Captured: {shot_dark_dept}", flush=True)

    # Switch back to Overview
    page.mouse.click(36, 745)
    time.sleep(2)
    page.mouse.wheel(0, 300)
    time.sleep(1.5)
    shot_dark_overview = os.path.join(ARTIFACTS_DIR, "hod_overview_dark_theme_verified.png")
    page.screenshot(path=shot_dark_overview)
    print(f"Captured: {shot_dark_overview}", flush=True)

    browser.close()
    print("All scenarios captured successfully!", flush=True)
