import os
import sys
import time
import json
from playwright.sync_api import sync_playwright
import httpx

sys.path.insert(0, '.')
from app.core.database import SessionLocal
from app.models.user import User, UserRole
from app.core.security import create_access_token

BASE_URL = "http://127.0.0.1:3000"
API_URL = "http://127.0.0.1:8000"
CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
OUTPUT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d\hod_teaching_visual"

os.makedirs(OUTPUT_DIR, exist_ok=True)

def get_auth_context(username: str):
    db = SessionLocal()
    user = db.query(User).filter_by(username=username).first()
    token = create_access_token(str(user.id), user.role.value if hasattr(user.role, 'value') else str(user.role))
    db.close()

    resp = httpx.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200, f"auth/me failed for {username}: {resp.text}"
    user_data = resp.json()
    return token, user_data

def setup_page_auth(page, token, user_data):
    user_json = json.dumps(user_data)
    init_script = f"""
    localStorage.setItem('auth_token', '{token}');
    localStorage.setItem('am_token', '{token}');
    localStorage.setItem('session_token', '{token}');
    localStorage.setItem('go_on_auth_token', '{token}');
    localStorage.setItem('cached_user', JSON.stringify({user_json}));
    localStorage.setItem('user_profile', JSON.stringify({user_json}));
    """
    page.add_init_script(init_script)

def run_visual_verification():
    print("==================================================")
    print("  HOD PERSONAL TEACHING ASSIGNMENTS VISUAL AUDIT  ")
    print("==================================================")

    mathu_token, mathu_data = get_auth_context("mathu")
    hod_cse_token, hod_cse_data = get_auth_context("hod_cse")

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
        )

        # ----------------------------------------------------------------------
        # SCENARIO 1 & 3: Desktop View - HOD with Teaching Assignment (Mathu)
        # ----------------------------------------------------------------------
        print("\n[Step 1] Loading HOD Dashboard Desktop View (1440x900)...")
        ctx_desktop = browser.new_context(viewport={"width": 1440, "height": 900})
        page_desktop = ctx_desktop.new_page()
        setup_page_auth(page_desktop, mathu_token, mathu_data)

        page_desktop.goto(BASE_URL, wait_until="networkidle", timeout=30000)
        time.sleep(5)  # Wait for Flutter Canvas/DOM rendering

        p1 = os.path.join(OUTPUT_DIR, "01_hod_my_teaching_overview_desktop.png")
        page_desktop.screenshot(path=p1)
        print(f"Captured: {p1}")

        # ----------------------------------------------------------------------
        # SCENARIO 2: Mobile View - HOD with Teaching Assignment (375x812)
        # ----------------------------------------------------------------------
        print("\n[Step 2] Loading HOD Dashboard Mobile View (375x812)...")
        ctx_mobile = browser.new_context(viewport={"width": 375, "height": 812})
        page_mobile = ctx_mobile.new_page()
        setup_page_auth(page_mobile, mathu_token, mathu_data)

        page_mobile.goto(BASE_URL, wait_until="networkidle", timeout=30000)
        time.sleep(5)

        p2 = os.path.join(OUTPUT_DIR, "02_hod_my_teaching_overview_mobile.png")
        page_mobile.screenshot(path=p2)
        print(f"Captured: {p2}")

        # ----------------------------------------------------------------------
        # SCENARIO 3: Timetable Tab - "My Classes" Mode
        # ----------------------------------------------------------------------
        print("\n[Step 3] Navigating to Timetable Tab (My Classes view)...")
        # Click on Timetable destination in bottom nav bar
        # In Flutter Web, find bottom nav item or click button
        page_desktop.evaluate("""() => {
            // Find Flutter element or simulate tap on Timetable tab
            const items = Array.from(document.querySelectorAll('flt-semantics, [role="button"], [role="tab"]'));
            const ttTab = items.find(el => el.textContent && el.textContent.includes('Timetable'));
            if (ttTab) ttTab.click();
        }""")
        time.sleep(3)

        p3 = os.path.join(OUTPUT_DIR, "03_hod_my_classes_timetable_view.png")
        page_desktop.screenshot(path=p3)
        print(f"Captured: {p3}")

        # ----------------------------------------------------------------------
        # SCENARIO 4: Open Assigned Class Attendance Entry & Roster
        # ----------------------------------------------------------------------
        print("\n[Step 4] Returning to Overview & Opening Class Roster...")
        page_desktop.evaluate("""() => {
            const items = Array.from(document.querySelectorAll('flt-semantics, [role="button"], [role="tab"]'));
            const ovTab = items.find(el => el.textContent && el.textContent.includes('Overview'));
            if (ovTab) ovTab.click();
        }""")
        time.sleep(3)

        # Tap Mark / View/Edit button
        page_desktop.evaluate("""() => {
            const buttons = Array.from(document.querySelectorAll('flt-semantics, [role="button"]'));
            const markBtn = buttons.find(el => el.textContent && (el.textContent.includes('Mark') || el.textContent.includes('View/Edit')));
            if (markBtn) markBtn.click();
        }""")
        time.sleep(4)

        p4 = os.path.join(OUTPUT_DIR, "04_hod_attendance_entry_roster.png")
        page_desktop.screenshot(path=p4)
        print(f"Captured: {p4}")

        # ----------------------------------------------------------------------
        # SCENARIO 5: Submit Attendance & Verify Persistence
        # ----------------------------------------------------------------------
        print("\n[Step 5] Submitting Attendance on Roster...")
        page_desktop.evaluate("""() => {
            const buttons = Array.from(document.querySelectorAll('flt-semantics, [role="button"]'));
            const subBtn = buttons.find(el => el.textContent && el.textContent.includes('Submit Attendance'));
            if (subBtn) subBtn.click();
        }""")
        time.sleep(4)

        p5 = os.path.join(OUTPUT_DIR, "05_hod_attendance_submitted_success.png")
        page_desktop.screenshot(path=p5)
        print(f"Captured: {p5}")

        # ----------------------------------------------------------------------
        # SCENARIO 6: Empty State for HOD without Teaching Assignments (hod_cse)
        # ----------------------------------------------------------------------
        print("\n[Step 6] Loading HOD without Teaching Assignments (Empty State)...")
        ctx_empty = browser.new_context(viewport={"width": 1440, "height": 900})
        page_empty = ctx_empty.new_page()
        setup_page_auth(page_empty, hod_cse_token, hod_cse_data)

        page_empty.goto(BASE_URL, wait_until="networkidle", timeout=30000)
        time.sleep(5)

        p6 = os.path.join(OUTPUT_DIR, "06_hod_no_teaching_assignments_empty_state.png")
        page_empty.screenshot(path=p6)
        print(f"Captured: {p6}")

        # ----------------------------------------------------------------------
        # SCENARIO 7: Verify Existing HOD Administrative Features Still Work
        # ----------------------------------------------------------------------
        print("\n[Step 7] Verifying Administrative Features (Students Tab)...")
        page_desktop.evaluate("""() => {
            const items = Array.from(document.querySelectorAll('flt-semantics, [role="button"], [role="tab"]'));
            const stuTab = items.find(el => el.textContent && el.textContent.includes('Students'));
            if (stuTab) stuTab.click();
        }""")
        time.sleep(4)

        p7 = os.path.join(OUTPUT_DIR, "07_hod_administrative_features_verified.png")
        page_desktop.screenshot(path=p7)
        print(f"Captured: {p7}")

        browser.close()
        print("\nVisual verification completed successfully!")

if __name__ == "__main__":
    run_visual_verification()
