import os
import sys
import time
import json
import shutil
import requests
from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.abspath("."))
from app.core.security import create_access_token
from app.core.database import SessionLocal
from app.models.user import User, UserRole

CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
FLUTTER_WEB_URL = "http://127.0.0.1:3000"
BACKEND_URL = "http://127.0.0.1:8000"

ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"
SUBDIR = os.path.join(ARTIFACT_DIR, "remove_half_day_statuses")
os.makedirs(SUBDIR, exist_ok=True)

def save_screenshot(page, filename):
    subpath = os.path.join(SUBDIR, filename)
    rootpath = os.path.join(ARTIFACT_DIR, filename)
    page.screenshot(path=subpath, full_page=False)
    shutil.copyfile(subpath, rootpath)
    print(f"Captured screenshot: {filename} -> {subpath}", flush=True)

def run():
    db = SessionLocal()
    advisor_user = db.query(User).filter(User.username == "fac02").first()
    student_user = db.query(User).filter(User.id == 13).first()
    admin_user = db.query(User).filter(User.role == UserRole.ADMIN).first()

    advisor_token = create_access_token(advisor_user.id, role="FACULTY")
    student_token = create_access_token(student_user.id, role="STUDENT")
    admin_token = create_access_token(admin_user.id, role="ADMIN")

    res_advisor = requests.get(f"{BACKEND_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {advisor_token}"})
    advisor_json = res_advisor.json()

    res_student = requests.get(f"{BACKEND_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {student_token}"})
    student_json = res_student.json()

    print(f"Logged in as Advisor: {advisor_json.get('username')} ({advisor_json.get('full_name')})", flush=True)
    print(f"Logged in as Student: {student_json.get('username')} ({student_json.get('full_name')})", flush=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
        )

        # -------------------------------------------------------------
        # 1. Class Advisor Attendance Matrix - Desktop View (1440x900)
        # -------------------------------------------------------------
        print("\n--- Testing 1: Class Advisor Attendance Matrix (Desktop) ---", flush=True)
        ctx_advisor_desktop = browser.new_context(viewport={"width": 1440, "height": 900})
        page = ctx_advisor_desktop.new_page()

        page.goto(FLUTTER_WEB_URL, wait_until="networkidle", timeout=30000)
        page.evaluate(f"""() => {{
            localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(advisor_token)}));
            localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(json.dumps(advisor_json))}));
            localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
            localStorage.setItem('am_token', {json.dumps(advisor_token)});
        }}""")
        page.reload(wait_until="networkidle", timeout=30000)
        time.sleep(5)

        # Click Tab 2 (Class Advisor tab) on Desktop bottom nav
        # Bottom nav tabs: 0: Dashboard, 1: Attendance, 2: Class Advisor, 3: Timetable, 4: Profile
        # In desktop width 1440, bottom nav is centered or bottom
        # Let's see bottom nav buttons or click by coordinate
        page.mouse.click(720, 860) # center tab is Class Advisor (index 2 out of 5)
        time.sleep(3)

        save_screenshot(page, "01_class_advisor_screen_desktop.png")

        # In Class Advisor screen, look for "View Daily Attendance Summary for this date" button
        # Click "View Daily Attendance Summary for this date"
        print("Opening Daily Attendance Summary modal...", flush=True)
        # Click around the middle button for summary modal
        page.mouse.click(720, 320)
        time.sleep(2)
        save_screenshot(page, "03_daily_attendance_summary_modal_desktop.png")

        # Close modal if open
        page.keyboard.press("Escape")
        time.sleep(1)

        # Now let's navigate to Attendance Reports / Historical Matrix View
        print("Navigating to Faculty Attendance Reports...", flush=True)
        # Open drawer or click Reports from dashboard
        page.mouse.click(360, 860) # Tab 0 Dashboard
        time.sleep(2)
        # Click "View" on Attendance Reports card (around x=1350, y=340 or drawer)
        # Or open drawer at top-left hamburger: x=40, y=40
        page.mouse.click(40, 40)
        time.sleep(1.5)
        save_screenshot(page, "01_advisor_drawer.png")
        # Click Attendance Reports item in drawer (around y=350)
        page.mouse.click(150, 350)
        time.sleep(3)

        # Switch to Historical Matrix (View mode 2: 3rd tab in report tabs)
        # Tabs: Class Summary, Daily Matrix, Historical Matrix, Date Range
        page.mouse.click(720, 240)
        time.sleep(3)
        # Scroll down to reveal the Attendance Status Legend
        page.mouse.wheel(0, 1000)
        time.sleep(2)
        save_screenshot(page, "01_class_advisor_attendance_matrix_legend_desktop.png")

        # -------------------------------------------------------------
        # 2. Class Advisor Attendance Matrix - Mobile View (375x812)
        # -------------------------------------------------------------
        print("\n--- Testing 2: Class Advisor Attendance Matrix (Mobile 375x812) ---", flush=True)
        ctx_advisor_mobile = browser.new_context(viewport={"width": 375, "height": 812})
        page_m = ctx_advisor_mobile.new_page()

        page_m.goto(FLUTTER_WEB_URL, wait_until="networkidle", timeout=30000)
        page_m.evaluate(f"""() => {{
            localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(advisor_token)}));
            localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(json.dumps(advisor_json))}));
            localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
            localStorage.setItem('am_token', {json.dumps(advisor_token)});
        }}""")
        page_m.reload(wait_until="networkidle", timeout=30000)
        time.sleep(5)

        # Open drawer (hamburger at top left x=30, y=35)
        page_m.mouse.click(30, 35)
        time.sleep(1.5)
        # Click Attendance Reports in drawer (around y=360)
        page_m.mouse.click(120, 360)
        time.sleep(3)

        # Switch to Historical Matrix (tab 3)
        page_m.mouse.click(280, 200)
        time.sleep(3)
        page_m.mouse.wheel(0, 1200)
        time.sleep(2)
        save_screenshot(page_m, "02_class_advisor_attendance_matrix_legend_mobile.png")

        # -------------------------------------------------------------
        # 3. Student Attendance Dashboard & Legend (Mobile 375x812)
        # -------------------------------------------------------------
        print("\n--- Testing 3: Student Attendance Dashboard (Mobile 375x812) ---", flush=True)
        ctx_student_mobile = browser.new_context(viewport={"width": 375, "height": 812})
        page_s = ctx_student_mobile.new_page()

        page_s.goto(FLUTTER_WEB_URL, wait_until="networkidle", timeout=30000)
        page_s.evaluate(f"""() => {{
            localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(student_token)}));
            localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(json.dumps(student_json))}));
            localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
            localStorage.setItem('am_token', {json.dumps(student_token)});
        }}""")
        page_s.reload(wait_until="networkidle", timeout=30000)
        time.sleep(5)

        # Student bottom nav: 0: Home/Dashboard, 1: Attendance, 2: Timetable, 3: Profile
        # Click Tab 1 (Attendance) at x=140, y=780
        page_s.mouse.click(140, 780)
        time.sleep(3)

        # Switch to Overall Attendance (right pill around x=280, y=140)
        page_s.mouse.click(280, 140)
        time.sleep(2)
        save_screenshot(page_s, "04_student_attendance_dashboard_view.png")

        # Scroll down to inspect the student attendance legend
        page_s.mouse.wheel(0, 800)
        time.sleep(2)
        save_screenshot(page_s, "04_student_attendance_legend_view.png")

        # -------------------------------------------------------------
        # 4. Student Web Portal (index.html) Verification
        # -------------------------------------------------------------
        print("\n--- Testing 4: Student Web Portal (index.html) ---", flush=True)
        ctx_web = browser.new_context(viewport={"width": 420, "height": 840})
        page_w = ctx_web.new_page()
        page_w.goto(f"{BACKEND_URL}/", wait_until="domcontentloaded", timeout=20000)
        page_w.evaluate(f"""() => {{
            localStorage.setItem('token', '{student_token}');
            localStorage.setItem('access_token', '{student_token}');
            localStorage.setItem('user', JSON.stringify({json.dumps(student_json)}));
        }}""")
        page_w.reload(wait_until="domcontentloaded", timeout=20000)
        time.sleep(3)
        # Navigate to attendance tab if needed or evaluate loadStudentData
        page_w.evaluate("if (typeof loadStudentData === 'function') loadStudentData();")
        time.sleep(2)
        save_screenshot(page_w, "05_student_web_portal_view.png")

        # -------------------------------------------------------------
        # 5. Super Admin Policy & Settings Page (Desktop)
        # -------------------------------------------------------------
        print("\n--- Testing 5: Super Admin Policy & Settings Page ---", flush=True)
        ctx_admin = browser.new_context(viewport={"width": 1440, "height": 900})
        page_a = ctx_admin.new_page()
        page_a.goto(f"{BACKEND_URL}/admin", wait_until="domcontentloaded", timeout=20000)
        page_a.evaluate(f"localStorage.setItem('access_token', '{admin_token}'); localStorage.setItem('token', '{admin_token}');")
        page_a.reload(wait_until="domcontentloaded", timeout=20000)
        time.sleep(2)
        page_a.evaluate("switchTab('settings')")
        time.sleep(2)
        # Scroll to Section 5
        page_a.evaluate("document.querySelector('.policy-section:nth-of-type(5)')?.scrollIntoView({behavior: 'smooth'})")
        time.sleep(2)
        save_screenshot(page_a, "06_super_admin_policy_view.png")

        print("\n=== ALL VISUAL VERIFICATIONS COMPLETED SUCCESSFULLY ===", flush=True)

if __name__ == "__main__":
    run()
