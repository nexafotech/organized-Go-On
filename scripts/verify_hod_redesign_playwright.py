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

print("1. Authenticating as HOD mathu...", flush=True)
resp = httpx.post(f"{API_URL}/api/v1/auth/login", json={"username_or_email": "mathu", "password": "password123"})
assert resp.status_code == 200, f"Login failed: {resp.text}"
login_data = resp.json()
token = login_data["access_token"]
print("Auth token obtained successfully.", flush=True)

resp_me = httpx.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
assert resp_me.status_code == 200, f"auth/me failed: {resp_me.text}"
user_data = resp_me.json()
user_json_str = json.dumps(user_data)
print(f"Logged in user: {user_data.get('full_name')} ({user_data.get('role')}), Dept: {user_data.get('department')}", flush=True)

with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
        headless=True,
        args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
    )
    # Set exact mobile viewport: 360 x 780
    context = browser.new_context(
        viewport={"width": 360, "height": 780},
        device_scale_factor=2,
        is_mobile=True,
        has_touch=True,
    )
    page = context.new_page()

    print("Opening web app at 360x780 mobile viewport...", flush=True)
    page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
    time.sleep(2)

    page.evaluate(f"""() => {{
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(user_json_str)}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('am_token', {json.dumps(token)});
        localStorage.setItem('token', {json.dumps(token)});
    }}""")

    print("Reloading with HOD session...", flush=True)
    page.reload(wait_until="networkidle", timeout=30000)
    time.sleep(6)

    # 1. Capture Overview Tab (Dashboard)
    shot_overview = os.path.join(ARTIFACTS_DIR, "hod_overview_360x780.png")
    page.screenshot(path=shot_overview)
    print(f"Captured: {shot_overview}", flush=True)

    # Scroll down on overview to view Today's Classes and metrics in full
    page.mouse.wheel(0, 300)
    time.sleep(1.5)
    shot_overview_classes = os.path.join(ARTIFACTS_DIR, "hod_overview_todays_classes_360x780.png")
    page.screenshot(path=shot_overview_classes)
    print(f"Captured: {shot_overview_classes}", flush=True)

    # 2. Navigate to Timetable Tab (Bottom Navigation index 2)
    # The bottom nav has 5 items: Overview (0), Students (1), Timetable (2), Substitutions (3), Support (4)
    # On 360px width, Timetable icon is around x = 360 * 2.5 / 5 = 180, y = 745
    print("Clicking Timetable tab in bottom navigation...", flush=True)
    page.mouse.click(180, 745)
    time.sleep(3)

    shot_tt_dept = os.path.join(ARTIFACTS_DIR, "hod_timetable_department_view.png")
    page.screenshot(path=shot_tt_dept)
    print(f"Captured: {shot_tt_dept}", flush=True)

    # Scroll down to show Period 1, Period 2, Period 3 with both Class 1 and Class 2
    page.mouse.wheel(0, 250)
    time.sleep(1.5)
    shot_tt_dept_scroll = os.path.join(ARTIFACTS_DIR, "hod_timetable_department_scroll.png")
    page.screenshot(path=shot_tt_dept_scroll)
    print(f"Captured: {shot_tt_dept_scroll}", flush=True)

    # Tap on a class card to open the Entry Detail Sheet
    print("Tapping on Class 1 card to open Detail Sheet...", flush=True)
    page.mouse.click(180, 420)
    time.sleep(2)
    shot_detail_sheet = os.path.join(ARTIFACTS_DIR, "hod_timetable_entry_detail_sheet.png")
    page.screenshot(path=shot_detail_sheet)
    print(f"Captured: {shot_detail_sheet}", flush=True)

    # Dismiss detail sheet by clicking outside/top or Close button
    page.mouse.click(180, 100)
    time.sleep(1.5)

    # 3. Switch to Individual Class Timetable
    print("Clicking 'Individual Class Timetable' pill selector...", flush=True)
    # The top selector bar has [Department Timetable] around x=90, and [Individual Class Timetable] around x=260
    page.mouse.click(260, 95)
    time.sleep(2.5)

    shot_tt_class = os.path.join(ARTIFACTS_DIR, "hod_timetable_individual_class_view.png")
    page.screenshot(path=shot_tt_class)
    print(f"Captured: {shot_tt_class}", flush=True)

    # 4. Toggle Dark Theme
    print("Toggling Dark Theme...", flush=True)
    # The theme toggle icon is in the AppBar around x = 280, y = 40
    page.mouse.click(280, 40)
    time.sleep(2)

    shot_dark_tt = os.path.join(ARTIFACTS_DIR, "hod_timetable_dark_theme.png")
    page.screenshot(path=shot_dark_tt)
    print(f"Captured: {shot_dark_tt}", flush=True)

    # Switch back to Overview in Dark Theme
    print("Switching to Overview in Dark Theme...", flush=True)
    page.mouse.click(36, 745)
    time.sleep(2)
    shot_dark_overview = os.path.join(ARTIFACTS_DIR, "hod_overview_dark_theme.png")
    page.screenshot(path=shot_dark_overview)
    print(f"Captured: {shot_dark_overview}", flush=True)

    browser.close()
    print("Playwright UI verification completed successfully!", flush=True)
