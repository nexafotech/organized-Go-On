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
    context = browser.new_context(
        viewport={"width": 360, "height": 780},
        device_scale_factor=2,
        is_mobile=True,
        has_touch=True,
    )
    page = context.new_page()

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

    # 1. Overview Tab Top
    shot1 = os.path.join(ARTIFACTS_DIR, "final_01_hod_overview_top.png")
    page.screenshot(path=shot1)
    print(f"Captured: {shot1}", flush=True)

    # Overview Tab Scroll to Today's Classes & Metrics
    page.mouse.wheel(0, 320)
    time.sleep(1.5)
    shot2 = os.path.join(ARTIFACTS_DIR, "final_02_hod_overview_summary_and_today.png")
    page.screenshot(path=shot2)
    print(f"Captured: {shot2}", flush=True)

    # 2. Switch to Timetable Tab (bottom nav item 2)
    print("Switching to Timetable tab...", flush=True)
    page.mouse.click(180, 745)
    time.sleep(3)

    # Department Timetable view (default)
    shot3 = os.path.join(ARTIFACTS_DIR, "final_03_hod_dept_timetable_sunday.png")
    page.screenshot(path=shot3)
    print(f"Captured: {shot3}", flush=True)

    # Click 'MON' chip (x=45, y=140)
    print("Clicking MON chip...", flush=True)
    page.mouse.click(45, 140)
    time.sleep(3)

    shot4 = os.path.join(ARTIFACTS_DIR, "final_04_hod_dept_timetable_monday_p1_p2.png")
    page.screenshot(path=shot4)
    print(f"Captured: {shot4}", flush=True)

    # Scroll down to Period 3 & 4
    page.mouse.wheel(0, 300)
    time.sleep(1.5)
    shot5 = os.path.join(ARTIFACTS_DIR, "final_05_hod_dept_timetable_monday_p3_p4.png")
    page.screenshot(path=shot5)
    print(f"Captured: {shot5}", flush=True)

    # Tap on a class card in Period 3 to open Detail Sheet
    print("Tapping on Class 1 card in Period 3...", flush=True)
    page.mouse.click(180, 350)
    time.sleep(2)
    shot6 = os.path.join(ARTIFACTS_DIR, "final_06_hod_entry_detail_sheet.png")
    page.screenshot(path=shot6)
    print(f"Captured: {shot6}", flush=True)

    # Dismiss sheet
    page.mouse.click(180, 80)
    time.sleep(1.5)

    # Scroll back to top
    page.mouse.wheel(0, -600)
    time.sleep(1)

    # 3. Check SATURDAY for simultaneous assignment conflict alerts!
    print("Selecting Saturday...", flush=True)
    # Drag weekday bar left
    page.mouse.move(300, 140)
    page.mouse.down()
    page.mouse.move(30, 140, steps=10)
    page.mouse.up()
    time.sleep(1)
    # Click SAT (around x=280)
    page.mouse.click(280, 140)
    time.sleep(3)

    shot7 = os.path.join(ARTIFACTS_DIR, "final_07_hod_dept_timetable_saturday_conflicts.png")
    page.screenshot(path=shot7)
    print(f"Captured: {shot7}", flush=True)

    # 4. Switch to 'Individual Class' view using top selector
    # Now that the selector is a symmetric Row with Expanded:
    # [ Department (2) ] is at x = 10 to 175
    # [ Individual Class ] is at x = 185 to 350!
    print("Clicking 'Individual Class' at x=260, y=95...", flush=True)
    page.mouse.click(260, 95)
    time.sleep(3)

    shot8 = os.path.join(ARTIFACTS_DIR, "final_08_hod_individual_class_view.png")
    page.screenshot(path=shot8)
    print(f"Captured: {shot8}", flush=True)

    # Select Monday for Class 1
    page.mouse.click(45, 200) # weekday bar in individual class view
    time.sleep(2.5)
    shot9 = os.path.join(ARTIFACTS_DIR, "final_09_hod_indiv_class1_monday.png")
    page.screenshot(path=shot9)
    print(f"Captured: {shot9}", flush=True)

    # Select Class 2
    # In individual class view, class chips are at y ≈ 135: Class 1 at x ≈ 90, Class 2 at x ≈ 250
    print("Selecting Class 2...", flush=True)
    page.mouse.click(250, 135)
    time.sleep(2.5)
    shot10 = os.path.join(ARTIFACTS_DIR, "final_10_hod_indiv_class2_monday.png")
    page.screenshot(path=shot10)
    print(f"Captured: {shot10}", flush=True)

    # 5. Dark theme verification
    print("Toggling dark theme...", flush=True)
    page.mouse.click(280, 40)
    time.sleep(2)
    shot11 = os.path.join(ARTIFACTS_DIR, "final_11_hod_dark_theme_indiv_class.png")
    page.screenshot(path=shot11)
    print(f"Captured: {shot11}", flush=True)

    # Switch back to Department view in Dark Theme
    print("Switching back to Department view in Dark Theme...", flush=True)
    page.mouse.click(90, 95)
    time.sleep(2.5)
    shot12 = os.path.join(ARTIFACTS_DIR, "final_12_hod_dark_theme_dept_timetable.png")
    page.screenshot(path=shot12)
    print(f"Captured: {shot12}", flush=True)

    browser.close()
    print("All 12 final verification screenshots captured successfully!", flush=True)
