import os
import sys
import time
import json

sys.path.insert(0, os.path.abspath("."))

from playwright.sync_api import sync_playwright
import httpx

from app.core.database import SessionLocal
from app.models.user import User
from app.core.security import create_access_token

API_URL = "http://127.0.0.1:8000"
WEB_URL = "http://127.0.0.1:3000"
CHROME_EXEC = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
OUTPUT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d\substitution_audit"
ROOT_ARTIFACT_DIR = r"C:\Users\rethi\.gemini\antigravity\brain\fbed05d6-f141-46d9-97ce-3aace19c6b2d"

os.makedirs(OUTPUT_DIR, exist_ok=True)

def save_and_copy(page, filename):
    path1 = os.path.join(OUTPUT_DIR, filename)
    path2 = os.path.join(ROOT_ARTIFACT_DIR, filename)
    page.screenshot(path=path1)
    page.screenshot(path=path2)
    print(f"Captured screenshot: {filename} -> {path1}")


def main():
    print("=== STARTING FULL CROSS-PORTAL FACULTY SUBSTITUTION VISUAL VERIFICATION ===")

    db = SessionLocal()
    try:
        # Prepare tokens
        admin_u = db.query(User).filter(User.username == "admin").first()
        admin_token = create_access_token(str(admin_u.id), admin_u.role.value)

        sub_u = db.query(User).filter(User.username == "fac05").first()
        sub_token = create_access_token(str(sub_u.id), sub_u.role.value)
        sub_user_data = httpx.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {sub_token}"}).json()

        abs_u = db.query(User).filter(User.username == "fac07").first()
        abs_token = create_access_token(str(abs_u.id), abs_u.role.value)
        abs_user_data = httpx.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {abs_token}"}).json()

        stu_u = db.query(User).filter(User.username == "721025149001").first()
        stu_token = create_access_token(str(stu_u.id), stu_u.role.value)
        stu_user_data = httpx.get(f"{API_URL}/api/v1/auth/me", headers={"Authorization": f"Bearer {stu_token}"}).json()
    finally:
        db.close()

    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=CHROME_EXEC if os.path.exists(CHROME_EXEC) else None,
            headless=True,
            args=["--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage"]
        )

        # -------------------------------------------------------------
        # 1. SUPER ADMIN: Faculty Accountability Register
        # -------------------------------------------------------------
        print("\n--- 1. Super Admin: Faculty Accountability Register ---")
        context_admin = browser.new_context(viewport={"width": 1440, "height": 900})
        page_admin = context_admin.new_page()

        page_admin.goto(f"{API_URL}/admin", wait_until="networkidle")
        page_admin.wait_for_timeout(1000)

        # In case admin login modal is shown
        page_admin.evaluate(f"""() => {{
            localStorage.setItem('access_token', '{admin_token}');
            localStorage.setItem('token', '{admin_token}');
            document.cookie = "am_token={admin_token}; path=/;";
            const m = document.getElementById('adminLoginModal');
            if (m) m.classList.add('hidden');
        }}""")

        # Switch to accountability tab
        page_admin.evaluate("""() => {
            switchTab('faculty-accountability');
            const dFrom = document.getElementById('accountabilityDateFrom');
            const dTo = document.getElementById('accountabilityDateTo');
            if (dFrom) dFrom.value = '2026-10-24';
            if (dTo) dTo.value = '2026-10-24';
            const cls = document.getElementById('accFilterClass');
            if (cls) cls.value = '4';
            loadAccountabilityRegister(1);
        }""")
        page_admin.wait_for_timeout(2500)
        page_admin.evaluate("""() => {
            const rows = Array.from(document.querySelectorAll('#accountabilityTableBody tr'));
            const dmc = rows.find(r => r.innerText.includes('DMC'));
            if (dmc) dmc.scrollIntoView({ behavior: 'instant', block: 'center' });
        }""")
        page_admin.wait_for_timeout(500)

        save_and_copy(page_admin, "01_super_admin_accountability_register.png")

        # -------------------------------------------------------------
        # 2. SUPER ADMIN: Detail Modal with 3-Way Attribution Grid
        # -------------------------------------------------------------
        print("\n--- 2. Super Admin: Session Detail Modal (3-Way Attribution) ---")
        # Click the detail button specifically for the DMC slot
        page_admin.evaluate("""() => {
            const rows = Array.from(document.querySelectorAll('#accountabilityTableBody tr'));
            const dmcRow = rows.find(r => r.innerText.includes('DMC'));
            if (dmcRow) {
                const btn = dmcRow.querySelector('button');
                if (btn) btn.click();
            } else {
                openAccountabilityDetail('sess_245');
            }
        }""")
        page_admin.wait_for_timeout(2000)

        save_and_copy(page_admin, "02_super_admin_accountability_detail_modal.png")

        # Switch to Audit Trail tab in modal
        page_admin.evaluate("""() => {
            switchAccModalTab('audit');
        }""")
        page_admin.wait_for_timeout(1000)
        save_and_copy(page_admin, "03_super_admin_accountability_audit_tab.png")

        # Close modal
        page_admin.evaluate("closeAccountabilityDetailModal()")
        page_admin.wait_for_timeout(500)
        context_admin.close()

        # -------------------------------------------------------------
        # 3. SUBSTITUTE FACULTY (Santhiya, fac05): Dashboard & Attendance
        # -------------------------------------------------------------
        print("\n--- 3. Substitute Faculty: Dashboard & Attendance (Santhiya / fac05) ---")
        context_sub = browser.new_context(viewport={"width": 430, "height": 932})
        page_sub = context_sub.new_page()

        page_sub.goto(f"{WEB_URL}/", wait_until="networkidle")
        page_sub.wait_for_timeout(2000)

        sub_json_str = json.dumps(sub_user_data)
        page_sub.evaluate(f"""() => {{
            localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(sub_token)}));
            localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(sub_json_str)}));
            localStorage.setItem('flutter.pref_backup_user_profile', JSON.stringify({json.dumps(sub_json_str)}));
            localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
            localStorage.setItem('am_token', {json.dumps(sub_token)});
            localStorage.setItem('token', {json.dumps(sub_token)});
        }}""")
        page_sub.reload(wait_until="networkidle")
        page_sub.wait_for_timeout(5000)

        save_and_copy(page_sub, "04_substitute_faculty_dashboard.png")

        # Navigate to Timetable tab (index 3 for advisor faculty: ~301px)
        page_sub.mouse.click(301, 890)
        page_sub.wait_for_timeout(3000)
        save_and_copy(page_sub, "05_substitute_faculty_timetable_tab.png")
        context_sub.close()

        # -------------------------------------------------------------
        # 4. ABSENT FACULTY (Princy, fac07): Substituted Out State
        # -------------------------------------------------------------
        print("\n--- 4. Absent Faculty: Substituted Out State (Princy / fac07) ---")
        context_abs = browser.new_context(viewport={"width": 430, "height": 932})
        page_abs = context_abs.new_page()

        page_abs.goto(f"{WEB_URL}/", wait_until="networkidle")
        page_abs.wait_for_timeout(2000)

        abs_json_str = json.dumps(abs_user_data)
        page_abs.evaluate(f"""() => {{
            localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(abs_token)}));
            localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(abs_json_str)}));
            localStorage.setItem('flutter.pref_backup_user_profile', JSON.stringify({json.dumps(abs_json_str)}));
            localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
            localStorage.setItem('am_token', {json.dumps(abs_token)});
            localStorage.setItem('token', {json.dumps(abs_token)});
        }}""")
        page_abs.reload(wait_until="networkidle")
        page_abs.wait_for_timeout(5000)

        save_and_copy(page_abs, "06_absent_faculty_dashboard.png")
        context_abs.close()

        # -------------------------------------------------------------
        # 5. STUDENT PORTAL: Timetable with Substitute Attribution
        # -------------------------------------------------------------
        print("\n--- 5. Student Portal: Timetable with Substitute Attribution ---")
        context_stu = browser.new_context(viewport={"width": 430, "height": 932})
        page_stu = context_stu.new_page()

        page_stu.goto(f"{WEB_URL}/", wait_until="networkidle")
        page_stu.wait_for_timeout(2000)

        stu_json_str = json.dumps(stu_user_data)
        page_stu.evaluate(f"""() => {{
            localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(stu_token)}));
            localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(stu_json_str)}));
            localStorage.setItem('flutter.pref_backup_user_profile', JSON.stringify({json.dumps(stu_json_str)}));
            localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
            localStorage.setItem('am_token', {json.dumps(stu_token)});
            localStorage.setItem('token', {json.dumps(stu_token)});
        }}""")
        page_stu.reload(wait_until="domcontentloaded")
        page_stu.wait_for_timeout(5000)

        # Switch to Timetable tab (index 2 for student: ~268px)
        page_stu.mouse.click(268, 890)
        page_stu.wait_for_timeout(3000)

        save_and_copy(page_stu, "07_student_timetable_substitution.png")
        context_stu.close()

        # -------------------------------------------------------------
        # 6. MOBILE RESPONSIVE VIEWPORT (375x812)
        # -------------------------------------------------------------
        print("\n--- 6. Mobile Responsive Viewport (375x812) ---")
        context_mobile = browser.new_context(viewport={"width": 375, "height": 812})
        page_mobile = context_mobile.new_page()

        page_mobile.goto(f"{WEB_URL}/", wait_until="domcontentloaded")
        page_mobile.wait_for_timeout(1500)

        page_mobile.evaluate(f"""() => {{
            localStorage.setItem('flutter.pref_backup_auth_token', JSON.stringify({json.dumps(sub_token)}));
            localStorage.setItem('flutter.pref_cached_user', JSON.stringify({json.dumps(sub_json_str)}));
            localStorage.setItem('flutter.pref_backup_user_profile', JSON.stringify({json.dumps(sub_json_str)}));
            localStorage.setItem('flutter.pref_keep_me_signed_in', 'true');
            localStorage.setItem('am_token', {json.dumps(sub_token)});
            localStorage.setItem('token', {json.dumps(sub_token)});
        }}""")
        page_mobile.reload(wait_until="domcontentloaded")
        page_mobile.wait_for_timeout(5000)

        save_and_copy(page_mobile, "08_mobile_viewport_375x812_substitute.png")
        context_mobile.close()

        browser.close()
        print("\n=== ALL VISUAL VERIFICATIONS CAPTURED AND STORED SUCCESSFULLY! ===")

if __name__ == "__main__":
    main()
