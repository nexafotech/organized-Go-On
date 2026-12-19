import os
import sys
import time
import json
from playwright.sync_api import sync_playwright
import httpx

sys.path.insert(0, '.')
from app.core.database import SessionLocal
from app.models.user import User
from app.core.security import create_access_token

BASE_URL = "http://127.0.0.1:3000"
API_URL = "http://127.0.0.1:8000"
CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
OUTPUT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"

def get_auth_context(username: str):
    db = SessionLocal()
    user = db.query(User).filter_by(username=username).first()
    token = create_access_token(str(user.id), user.role.value if hasattr(user.role, 'value') else str(user.role))
    db.close()

    resp = httpx.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200, f"auth/me failed for {username}: {resp.text}"
    user_data = resp.json()
    return token, user_data

def set_flutter_auth(page, token, user_data):
    user_json_str = json.dumps(user_data)
    page.goto(BASE_URL, wait_until="networkidle", timeout=30000)
    time.sleep(1)
    page.evaluate(f"""() => {{
        localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(token)}));
        localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(user_json_str)}));
        localStorage.setItem('flutter.pref_backup_user_profile', JSON.stringify({json.dumps(user_json_str)}));
        localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
        localStorage.setItem('am_token', {json.dumps(token)});
        localStorage.setItem('token', {json.dumps(token)});
    }}""")
    page.reload(wait_until="networkidle")
    time.sleep(5)

def main():
    print("Starting visual capture with correct Flutter keys...")
    mathu_token, mathu_data = get_auth_context("mathu")
    hod_cse_token, hod_cse_data = get_auth_context("hod_cse")

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
        )

        # 1. Desktop 1440x900 - Mathu HOD Dashboard (My Teaching section)
        ctx_desktop = browser.new_context(viewport={"width": 1440, "height": 900})
        page_desktop = ctx_desktop.new_page()
        set_flutter_auth(page_desktop, mathu_token, mathu_data)

        # Scroll down slightly to show My Teaching section prominently
        page_desktop.mouse.wheel(0, 150)
        time.sleep(1)
        p1 = os.path.join(OUTPUT_DIR, "01_hod_my_teaching_overview_desktop.png")
        page_desktop.screenshot(path=p1)
        print(f"Captured: {p1}")

        # 2. Mobile 375x812 - Mathu HOD Dashboard
        ctx_mobile = browser.new_context(viewport={"width": 375, "height": 812})
        page_mobile = ctx_mobile.new_page()
        set_flutter_auth(page_mobile, mathu_token, mathu_data)

        page_mobile.mouse.wheel(0, 150)
        time.sleep(1)
        p2 = os.path.join(OUTPUT_DIR, "02_hod_my_teaching_overview_mobile.png")
        page_mobile.screenshot(path=p2)
        print(f"Captured: {p2}")

        # 3. Timetable Tab - My Classes Mode (Desktop)
        # Click Timetable tab in bottom nav: on desktop 1440x900, 5 items centered or bottom nav
        # Bottom nav height is around 80px (y = 860). Index 2 (Timetable) is center: x = 1440 / 2 = 720
        page_desktop.mouse.click(720, 860)
        time.sleep(3)
        p3 = os.path.join(OUTPUT_DIR, "03_hod_my_classes_timetable_view.png")
        page_desktop.screenshot(path=p3)
        print(f"Captured: {p3}")

        # 4. Open Roster / Attendance Entry
        # Return to Overview tab (Index 0: x = 1440 * 0.1 = 144, y = 860)
        page_desktop.mouse.click(144, 860)
        time.sleep(3)

        # In Overview tab, click "View/Edit" or "Mark" button in My Teaching section
        # On 1440x900, after scrolling 150, the Mark/View button is near right side of the card (e.g. x = 1350, y = 300)
        # Let's find button or tap
        page_desktop.evaluate("""() => {
            const buttons = Array.from(document.querySelectorAll('flt-semantics, [role="button"]'));
            const btn = buttons.find(b => b.textContent && (b.textContent.includes('Mark') || b.textContent.includes('View/Edit')));
            if (btn) btn.click();
        }""")
        time.sleep(4)

        p4 = os.path.join(OUTPUT_DIR, "04_hod_attendance_entry_roster.png")
        page_desktop.screenshot(path=p4)
        print(f"Captured: {p4}")

        # 5. Empty State for HOD without Teaching Assignments (hod_cse)
        ctx_empty = browser.new_context(viewport={"width": 1440, "height": 900})
        page_empty = ctx_empty.new_page()
        set_flutter_auth(page_empty, hod_cse_token, hod_cse_data)

        page_empty.mouse.wheel(0, 150)
        time.sleep(1)
        p6 = os.path.join(OUTPUT_DIR, "06_hod_no_teaching_assignments_empty_state.png")
        page_empty.screenshot(path=p6)
        print(f"Captured: {p6}")

        # 6. Administrative Features Verified (Students Tab)
        # Click Students tab (Index 1: x = 1440 * 0.3 = 432, y = 860)
        page_desktop.mouse.click(432, 860)
        time.sleep(3)
        p7 = os.path.join(OUTPUT_DIR, "07_hod_administrative_features_verified.png")
        page_desktop.screenshot(path=p7)
        print(f"Captured: {p7}")

        browser.close()
    print("Capture script completed successfully!")

if __name__ == "__main__":
    main()
